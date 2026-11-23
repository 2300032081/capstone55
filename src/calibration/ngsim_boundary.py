"""Calibrate an I-80 pilot conditioned on measured downstream speeds."""

import argparse
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
import time
from uuid import uuid4
from xml.etree import ElementTree as ET

import numpy as np
import optuna
import yaml

from src.calibration.ngsim_pilot import DATASET, DURATION, SAMPLE_END, SEED, _inputs, _read_fcd, _summary, _xml, measure
from src.calibration.objectives import ACCEPTABLE_FIT_THRESHOLD, ObjectiveWeights, calibration_fit_score, multi_metric_objective
from src.calibration.sensitivity_check import DEFAULT_BOUNDS, OBJECTIVE_WEIGHTS, load_bounds
from src.common.errors import SimulationError
from src.data.registry import load_dataset_config
from src.experiments.matrix import file_hash, verify_prerequisites, write_json
from src.simulation.output_validation import validate_simulation_outputs
from src.simulation.runner import run_sumo
from src.simulation.sumo_env import get_tool_version

ROOT = Path("results/ngsim_i80/boundary_calibration")
BLOCK = 60
LANES = {
    lane: f"approach_{6-lane} merge_zone_{7-lane} downstream_{6-lane}"
    for lane in range(1, 7)
}
CONFIRMATION_SEEDS = (43, 44)


def boundary_speeds(observed, quantile):
    """Only use samples beyond the scoring region for the boundary condition."""
    data = observed.loc[observed["position"].gt(SAMPLE_END) & observed["lane"].between(1, 6)].copy()
    data["block"] = data["tick"] // (BLOCK * 10)
    typical = data.groupby("lane")["speed"].quantile(quantile)
    if set(typical.index) != set(LANES) or not np.isfinite(typical.to_numpy()).all():
        raise SimulationError("Downstream speed evidence is missing for a mainline lane")
    table = data.groupby(["lane", "block"])["speed"].quantile(quantile)
    return {lane: [float(table.get((lane, block), typical[lane])) for block in range(math.ceil(DURATION / BLOCK))]
            for lane in LANES}


def create_inputs(folder, original, params, speeds, *, hov=False, demand_file=None, duration=DURATION):
    routes = ET.parse(demand_file or original / "i80.rou.xml").getroot()
    car = routes.find("./vType[@id='car']")
    for key, value in params.items():
        car.set(key, str(value))
    type_ids = {row.get("id"): row for row in routes.findall("vType")}
    hov_types = {}
    network = original / "i80.net.xml"
    if hov:
        tree = ET.parse(network)
        protected = set(LANES[1].split())
        for lane in tree.getroot().iter("lane"):
            if lane.get("id") in protected:
                lane.set("allow", "hov")
        network = folder / "network.net.xml"
        _xml(network, tree.getroot())
        for type_id, row in type_ids.items():
            permitted = f"hov_{type_id}"
            clone = ET.Element("vType", {**row.attrib, "id": permitted, "vClass": "hov"})
            routes.insert(0, clone)
            hov_types[type_id] = permitted
    for vehicle in routes.iter("vehicle"):
        lane = int(vehicle.get("departLane"))
        route = vehicle.get("route")
        # Keep the recorded demand schedule and enforce a feasible insertion
        # speed under the model's external speed condition.
        if route != "ramp" and not (route == "middle" and lane == 0):
            logical = (7 if route == "middle" else 6) - lane
            if hov and logical == 1:
                vehicle.set("type", hov_types[vehicle.get("type")])
            if speeds is not None:
                block = int(float(vehicle.get("depart"))) // BLOCK
                cap = speeds[logical][block]
                vehicle.set("departSpeed", f"{min(float(vehicle.get('departSpeed')), cap):.3f}")
    _xml(folder / "routes.rou.xml", routes)

    additional = ET.Element("additional")
    if speeds is not None:
        for lane, links in LANES.items():
            sign = ET.SubElement(additional, "variableSpeedSign", id=f"downstream_condition_lane_{lane}", lanes=links)
            for index, speed in enumerate(speeds[lane]):
                if not math.isfinite(speed) or speed <= 0:
                    raise SimulationError("Boundary condition requires positive finite speeds")
                ET.SubElement(sign, "step", time=str(index * BLOCK), speed=f"{speed:.6f}")
    _xml(folder / "boundary.add.xml", additional)
    config = ET.Element("configuration")
    paths = ET.SubElement(config, "input")
    ET.SubElement(paths, "net-file", value=str(network.resolve()))
    ET.SubElement(paths, "route-files", value="routes.rou.xml")
    ET.SubElement(paths, "additional-files", value="boundary.add.xml")
    timing = ET.SubElement(config, "time")
    ET.SubElement(timing, "begin", value="0")
    ET.SubElement(timing, "end", value=str(duration))
    ET.SubElement(timing, "step-length", value="0.1")
    ET.SubElement(ET.SubElement(config, "processing"), "time-to-teleport", value="-1")
    _xml(folder / "i80.sumocfg", config)
    return network


def evaluate(folder, assets, expected, observations, defaults, vector, seed, *, gui=False, hov=False):
    folder.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    speeds = boundary_speeds(observations, vector["boundary_quantile"])
    params = dict(defaults, **{name: value for name, value in vector.items() if name != "boundary_quantile"})
    network = create_inputs(folder, assets, params, speeds, hov=hov)
    options = dict(seed=seed, end_time=DURATION, timeout_s=180, output_dir=folder, collect_fcd=True)
    if gui:
        from src.visualization.inspector import Inspector

        with Inspector(folder, DATASET, "boundary_fit", "first_hv", gui=True, capture_screenshot=False) as inspector:
            sim = run_sumo(folder / "i80.sumocfg", use_gui=True, after_step=inspector.after_step,
                           gui_settings_file=assets / "gui-settings.xml", **options)
    else:
        sim = run_sumo(folder / "i80.sumocfg", **options)
    trip = folder / f"{sim.run_id}_tripinfo.xml"
    fcd = folder / f"{sim.run_id}_fcd.xml"
    output = validate_simulation_outputs(folder, require_tripinfo=True, min_trips=1)
    if not sim.success or not output.valid:
        raise SimulationError("SUMO boundary trial did not produce valid outputs")
    simulated = measure(_read_fcd(fcd))
    weights = ObjectiveWeights(**yaml.safe_load(OBJECTIVE_WEIGHTS.read_bytes()))
    objective, parts = multi_metric_objective(expected, simulated, weights, "ks")
    fit, rubric = calibration_fit_score(expected, simulated)
    if not all(math.isfinite(value) for value in (objective, fit, *parts.values(), *rubric.values())):
        raise SimulationError("Fit cannot be scored with the measured observations")
    result = {
        "dataset": DATASET, "is_synthetic": False, "scope": "boundary_conditioned_calibration", "hov": hov,
        "time": datetime.now(timezone.utc).isoformat(), "sumo_version": get_tool_version("sumo"),
        "seed": seed, "parameters": params, "vector": vector, "objective": objective, "objective_components": parts,
        "fit_score": fit, "fit_components": rubric, "simulation": _summary(simulated),
        "tripinfo": str(trip), "fcd": str(fcd), "log": str(sim.log_file),
        "output_dir": str(folder), "runtime_seconds": time.monotonic() - started,
        "asset_hashes": {path.name: file_hash(path) for path in
                         (network, folder / "routes.rou.xml", folder / "boundary.add.xml")},
    }
    write_json(folder / "manifest.json", result)
    return result


def load_inputs():
    verify_prerequisites()
    ROOT.mkdir(parents=True, exist_ok=True)
    config = load_dataset_config(DATASET)
    original = config.get_sumo_config_path().parent
    prior_path = Path(config.output_base_dir) / "pilot" / "report.json"
    prior = json.loads(prior_path.read_bytes())
    for name, digest in prior["assets"]["file_hashes"].items():
        if file_hash(original / name) != digest:
            raise SimulationError("The original I-80 pilot assets changed")
    observations, provenance = _inputs(config, ROOT)
    if any(provenance[key] != prior["observation"][key] for key in ("processed_sha256", "split_sha256")):
        raise SimulationError("The frozen pilot observation files changed")
    return original, observations, measure(observations), provenance


def run(budget, *, hov=False):
    assets, observations, expected, provenance = load_inputs()
    root = ROOT / uuid4().hex[:12]
    root.mkdir()
    path = root / "report.json"
    bounds = load_bounds(DEFAULT_BOUNDS)
    defaults = {row["name"]: row["default"]
                for row in yaml.safe_load(Path(DEFAULT_BOUNDS).read_bytes())["parameters"]}
    dimensions = ("tau", "sigma", "minGap", "lcSpeedGain", "lcCooperative")
    initial = [
        {"boundary_quantile": .75},
        {"boundary_quantile": .60, "sigma": .6, "lcSpeedGain": 1.5},
        {"boundary_quantile": .85, "tau": 1.45, "lcSpeedGain": 2.0},
    ]
    if hov:
        initial = [
            {"boundary_quantile": .75},
            {"boundary_quantile": .85, "tau": 1.45, "lcSpeedGain": 2.0},
            {"boundary_quantile": .65, "tau": 1.45, "lcSpeedGain": 0.8, "sigma": .7},
            {"boundary_quantile": .85, "tau": 1.3, "lcSpeedGain": 1.25, "minGap": 2.0},
        ]
    study = optuna.create_study(direction="minimize", sampler=optuna.samplers.TPESampler(seed=SEED, n_startup_trials=4),
                                storage=f"sqlite:///{(root / 'trials.db').resolve().as_posix()}")
    for params in initial[:budget]:
        study.enqueue_trial({**{name: defaults[name] for name in dimensions}, **params})
    report = {"dataset": DATASET, "is_synthetic": False, "status": "RUNNING", "observation": provenance,
              "hov": hov, "search_objective": "frozen_rubric_score" if hov else "multi_metric_loss",
              "hov_access": "Proxy from the observed starting lane" if hov else None,
              "boundary": {"station_range_m": [SAMPLE_END, None], "interval_seconds": BLOCK,
                           "quantity": "observed lane speed quantile extended to the upstream corridor",
                           "fallback": "lane-wide boundary quantile", "quantile_bounds": [.5, .95]},
              "fit_cutoff": ACCEPTABLE_FIT_THRESHOLD, "trials": [], "confirmations": [],
              "observed": _summary(expected), "planned_trials": budget}
    write_json(path, report)
    print(f"Run directory: {root}. Budget: {budget} search trials plus two confirmations of any qualifying fit.", flush=True)
    for _ in range(budget):
        trial = study.ask()
        vector = {name: trial.suggest_float(name, *bounds[name]) for name in dimensions}
        vector["boundary_quantile"] = trial.suggest_float("boundary_quantile", .5, .95)
        try:
            result = evaluate(root / f"trial_{trial.number:02d}", assets, expected, observations, defaults,
                              vector, SEED, hov=hov)
        except (SimulationError, OSError, ValueError) as error:
            print(f"Trial {trial.number}: {error}", flush=True)
            study.tell(trial, state=optuna.trial.TrialState.FAIL)
            report["trials"].append({"number": trial.number, "status": "FAIL", "error": str(error), "vector": vector})
        else:
            study.tell(trial, -result["fit_score"] if hov else result["objective"])
            report["trials"].append({"number": trial.number, "status": "COMPLETE", **result})
            print(f"Trial {trial.number}: {result['fit_score']:.2f}/100, loss {result['objective']:.4f}, "
                  f"mean speed {result['simulation']['mean_speed_m_s']:.2f} m/s, "
                  f"{result['runtime_seconds']:.1f}s", flush=True)
        write_json(path, report)
    complete = [row for row in report["trials"] if row["status"] == "COMPLETE"]
    if complete:
        best = max(complete, key=lambda row: row["fit_score"])
        report["best_by_fit"] = best
        if best["fit_score"] >= ACCEPTABLE_FIT_THRESHOLD:
            for seed in CONFIRMATION_SEEDS:
                try:
                    confirmation = evaluate(root / f"confirm_seed{seed}", assets, expected, observations,
                                            defaults, best["vector"], seed, hov=hov)
                except (SimulationError, OSError, ValueError) as error:
                    report["confirmations"].append({"seed": seed, "status": "FAIL", "error": str(error)})
                else:
                    report["confirmations"].append({"status": "COMPLETE", **confirmation})
                    print(f"Confirmation seed {seed}: {confirmation['fit_score']:.2f}/100", flush=True)
                write_json(path, report)
        confirmed = [row["fit_score"] for row in report["confirmations"] if row["status"] == "COMPLETE"]
        report["average_across_seeds"] = mean([best["fit_score"], *confirmed]) if len(confirmed) == 2 else None
        report["status"] = "PASS" if len(confirmed) == 2 and all(
            score >= ACCEPTABLE_FIT_THRESHOLD for score in confirmed) else "FAIL"
    else:
        report["status"] = "BLOCKED"
    write_json(path, report)
    write_json(ROOT / ("latest_hov.json" if hov else "latest.json"), {"status": report["status"], "report": str(path)})
    return report


def view(report_path, duration, *, gui=True):
    from src.visualization.inspector import Inspector

    report = json.loads(Path(report_path).read_bytes())
    chosen = report.get("best_by_fit")
    if report["dataset"] != DATASET or report["is_synthetic"] or not chosen:
        raise SimulationError("No measured NGSIM parameter set in the requested report")
    source = Path(chosen["output_dir"])
    for name in ("routes.rou.xml", "boundary.add.xml"):
        if file_hash(source / name) != chosen["asset_hashes"][name]:
            raise SimulationError(f"Saved boundary simulation input changed: {name}")
    xml = ET.parse(source / "i80.sumocfg")
    network = source / "network.net.xml"
    if file_hash(network) != chosen["asset_hashes"][network.name]:
        raise SimulationError("Saved boundary simulation network changed")
    original = load_dataset_config(DATASET).get_sumo_config_path().parent
    folder = source / f"preview_{uuid4().hex[:8]}"
    folder.mkdir()
    for tag, asset in (("net-file", network), ("route-files", source / "routes.rou.xml"),
                       ("additional-files", source / "boundary.add.xml")):
        xml.find(f"input/{tag}").set("value", str(asset.resolve()))
    replay_config = folder / "replay.sumocfg"
    xml.write(replay_config, encoding="utf-8", xml_declaration=True)
    print(f"NGSIM I-80 fit {chosen['fit_score']:.2f}/100 at seed {chosen['seed']}. "
          f"Mean confirmed fit: {report['average_across_seeds']:.2f}/100.", flush=True)
    with Inspector(folder, DATASET, "boundary_fit", "first_hv", gui=gui, capture_screenshot=False) as inspector:
        result = run_sumo(replay_config, seed=chosen["seed"], use_gui=gui, end_time=duration, collect_fcd=True,
                          gui_settings_file=original / "gui-settings.xml", timeout_s=180, output_dir=folder,
                          after_step=inspector.after_step)
    print(f"Inspector CSV: {folder / 'inspector.csv'}")
    return result.success


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget", type=int, choices=range(1, 21), default=12)
    parser.add_argument("--hov", action="store_true", help="Model documented HOV lane access using observed entry lane")
    parser.add_argument("--view", type=Path, help="Preview the saved fit from this report in SUMO-GUI")
    parser.add_argument("--headless", action="store_true", help="Replay the saved fit and record inspector readings without opening GUI windows")
    parser.add_argument("--duration", type=int, choices=range(1, DURATION + 1), metavar="SECONDS", default=90)
    args = parser.parse_args()
    if args.view:
        raise SystemExit(0 if view(args.view, args.duration, gui=not args.headless) else 2)
    raise SystemExit(0 if run(args.budget, hov=args.hov)["status"] == "PASS" else 2)
