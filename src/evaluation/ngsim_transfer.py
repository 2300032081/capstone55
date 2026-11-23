"""Evaluate a training-only revision that responds to incoming traffic conditions."""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
from uuid import uuid4
from xml.etree import ElementTree as ET

import numpy as np
import pandas as pd

from src.calibration.engine import study_lock
from src.calibration.ngsim_boundary import BLOCK, create_inputs
from src.calibration.ngsim_pilot import DATASET, DURATION, START_MS, _build_demand, _read_fcd, _summary, _xml, measure
from src.calibration.objectives import calibration_fit_score
from src.common.errors import SimulationError
from src.data.registry import load_dataset_config
from src.evaluation import ngsim_validation as validation
from src.experiments.matrix import file_hash, verify_prerequisites, write_json
from src.simulation.output_validation import validate_simulation_outputs
from src.simulation.runner import run_sumo

ROOT = Path("results/ngsim_i80/transfer_revision")
TRAINING_WINDOWS = (START_MS, 1113437040000)
ENTRY_LIMIT_M = 50
QUANTILES = (.50, .65, .80)
SCREEN_SEED = 42


def _log(folder, **entry):
    with (folder / "observation_access.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(json.dumps({"time": datetime.now(timezone.utc).isoformat(),
                                 "caller": "src.evaluation.ngsim_transfer", **entry}) + "\n")


def read_window(parquet, start, duration, cutoff, folder, *, validation=False, entry_only=False):
    end = start + duration * 1000
    if validation:
        if start < cutoff or not (folder / "revision_closure.json").is_file():
            raise SimulationError("Held-out access requires the written revision closure")
    elif end > cutoff:
        raise SimulationError("Calibration request crosses the frozen cutoff")
    filters = [("Global_Time", ">=", start), ("Global_Time", "<", end)]
    if entry_only:
        filters.append(("Local_Y", "<=", ENTRY_LIMIT_M))
    record = {"partition": "validation" if validation else "calibration", "path": str(parquet),
              "start_ms": start, "end_exclusive_ms": end, "entry_only": entry_only}
    _log(folder, state="requested", **record)
    raw = pd.read_parquet(
        parquet, filters=filters,
        columns=["Vehicle_ID", "Global_Time", "Local_Y", "Lane_ID", "v_Vel", "v_Class"],
    )
    if raw.empty or raw["Global_Time"].min() < start or raw["Global_Time"].max() >= end:
        raise SimulationError("No usable observations in the permitted window")
    if not entry_only and not raw["Global_Time"].drop_duplicates().sort_values().diff().dropna().eq(100).all():
        raise SimulationError("Observation period has a gap")
    _log(folder, state="read", rows=len(raw), **record)
    tracks = raw.rename(columns={"Vehicle_ID": "id", "Local_Y": "position", "Lane_ID": "lane", "v_Vel": "speed"})
    tracks["tick"] = ((tracks["Global_Time"] - start) // 100).astype("int32")
    return tracks


def entry_conditions(observations, quantile, duration):
    """Convert contemporaneous entry-zone observations to model speed conditions."""
    entry = observations.loc[observations["position"].between(0, ENTRY_LIMIT_M)
                             & observations["lane"].between(1, 6)
                             & observations["speed"].gt(0)].copy()
    entry["block"] = entry["tick"] // (BLOCK * 10)
    counts = entry.groupby(["lane", "block"])["speed"].size()
    typical = entry.groupby("lane")["speed"].quantile(quantile)
    profile = entry.groupby(["lane", "block"])["speed"].quantile(quantile)
    if set(typical.index) != set(range(1, 7)):
        raise SimulationError("Entry data lack a required lane")
    speeds, fallback = {}, []
    for lane in range(1, 7):
        speeds[lane] = []
        for block in range((duration + BLOCK - 1) // BLOCK):
            if counts.get((lane, block), 0) >= 20:
                value = profile[lane, block]
            else:
                value = typical[lane]
                fallback.append([lane, block])
            speeds[lane].append(float(value))
    return speeds, fallback


def _simulate(folder, assets, demand, parameters, speeds, duration, seed, closed_net, *, safe_entry=False):
    folder.mkdir()
    net = create_inputs(folder, assets, parameters, speeds, hov=True,
                        demand_file=demand, duration=duration)
    if file_hash(net) != closed_net:
        raise SimulationError("I-80 network differs from the prior closed model")
    if safe_entry:
        path = folder / "routes.rou.xml"
        routes = ET.parse(path).getroot()
        for vehicle in routes.iter("vehicle"):
            vehicle.set("departSpeed", "max")
        _xml(path, routes)
    result = run_sumo(folder / "i80.sumocfg", seed=seed, end_time=duration,
                      timeout_s=180, output_dir=folder, collect_fcd=True)
    status = validate_simulation_outputs(folder, require_tripinfo=True, min_trips=1)
    if not result.success or not status.valid:
        raise SimulationError("I-80 SUMO trial did not pass output checks")
    fcd = folder / f"{result.run_id}_fcd.xml"
    manifest = {"dataset": DATASET, "seed": seed, "duration_seconds": duration, "parameters": parameters,
                "network_sha256": closed_net, "demand_sha256": file_hash(demand),
                "speed_conditions_sha256": file_hash(folder / "boundary.add.xml"), "safe_entry": safe_entry,
                "fcd": str(fcd), "log": str(result.log_file), "runtime_seconds": result.duration_seconds}
    write_json(folder / "manifest.json", manifest)
    return _read_fcd(fcd), str(folder / "manifest.json")


def screen(folder, assets, parquet, cutoff, closure, *, safe_entry=False):
    training_sets = []
    for start in TRAINING_WINDOWS:
        episode = folder / f"calibration_{start}"
        episode.mkdir()
        observed = read_window(parquet, start, DURATION, cutoff, folder)
        _build_demand(episode, observed, type_source=assets / "i80.rou.xml")
        training_sets.append((episode, observed, measure(observed)))
    rows = []
    for quantile in QUANTILES:
        results = []
        for (episode, observed, expected), start in zip(training_sets, TRAINING_WINDOWS):
            speeds, fallback = entry_conditions(observed, quantile, DURATION)
            tracks, manifest = _simulate(
                episode / f"q{round(quantile * 100)}", assets, episode / "i80.rou.xml",
                closure["parameters"], speeds, DURATION, SCREEN_SEED, closure["calibrated_network_sha256"],
                safe_entry=safe_entry,
            )
            simulated = measure(tracks)
            fit, components = calibration_fit_score(expected, simulated)
            if not np.isfinite(fit):
                raise SimulationError("Training comparison missed a required fit metric")
            results.append({"start_ms": start, "fit": fit, "fit_components": components, "fallback": fallback,
                            "manifest": manifest, "observed": _summary(expected), "simulated": _summary(simulated)})
        rows.append({"entry_speed_quantile": quantile, "mean_training_fit": mean(x["fit"] for x in results),
                     "episodes": results})
        print(f"Entry quantile {quantile:.2f}. Calibration fits {[round(x['fit'], 2) for x in results]}.", flush=True)
        write_json(folder / "calibration_screen.json", rows)
    return max(rows, key=lambda row: row["mean_training_fit"])


def recheck(folder, assets, parquet, closure, chosen, prior, *, safe_entry=False):
    cutoff = closure["start_ms"]
    duration = validation.VALIDATION_DURATION
    entry = read_window(parquet, cutoff, duration, cutoff, folder, validation=True, entry_only=True)
    # Use the exact demand supplied to the original held-out baseline.
    demand = Path(prior["groups"]["baseline"]["manifests"][0]).parent.parent / "i80.rou.xml"
    speeds, fallback = entry_conditions(entry, chosen["entry_speed_quantile"], duration)
    simulations, manifests = [], []
    for seed in closure["seeds"]:
        tracks, manifest = _simulate(
            folder / f"recheck_{seed}", assets, demand, closure["parameters"], speeds, duration,
            seed, closure["calibrated_network_sha256"], safe_entry=safe_entry,
        )
        simulations.append(validation.metric_blocks(tracks, validation.WINDOW))
        manifests.append(manifest)
        print(f"Completed held-out recheck at seed {seed}.", flush=True)
    observed = prior["observed_intervals"]
    report = {
        "dataset": DATASET, "is_synthetic": False, "scope": "previously_examined_holdout_recheck",
        "independent_empirical_acceptance": "NOT_ESTABLISHED", "safe_entry": safe_entry,
        "baseline": prior["groups"]["baseline"],
        "revised": {**validation.agreement(observed, simulations), "manifests": manifests},
        "entry_fallback_blocks": fallback,
        "limitation": "The holdout was examined before this revision. A recheck is not a fresh independent validation.",
    }
    report["kpi3_recheck"] = validation.kpi3_result({"baseline": report["baseline"], "calibrated": report["revised"]})
    write_json(folder / "recheck_report.json", report)
    return report


def run(*, safe_entry=False):
    verify_prerequisites()
    ROOT.mkdir(parents=True, exist_ok=True)
    with study_lock(ROOT / ("safe_entry.lock" if safe_entry else "run.lock")):
        folder = ROOT / uuid4().hex[:12]
        folder.mkdir()
        original_closure = validation.ROOT / "calibration_closure.json"
        closure = json.loads(original_closure.read_bytes())
        baseline = Path(json.loads((validation.ROOT / "latest.json").read_bytes())["report"])
        config = load_dataset_config(DATASET)
        processed = Path(config.processed_data_path)
        parquet = processed / "trajectories.parquet"
        if (file_hash(parquet) != closure["processed_sha256"]
                or file_hash(processed / "split_manifest.json") != closure["split_sha256"]
                or file_hash(Path(closure["calibration_report"])) != closure["calibration_report_sha256"]):
            raise SimulationError("NGSIM data, split, or archived calibration changed")
        assets = config.get_sumo_config_path().parent
        print("Budget: six calibration runs, then three fixed-parameter rechecks. No other datasets.", flush=True)
        chosen = screen(folder, assets, parquet, closure["start_ms"], closure, safe_entry=safe_entry)
        # Freeze the revision selection and scoring contract before any new
        # access to the previously examined validation partition.
        write_json(folder / "revision_closure.json", {
            "dataset": DATASET, "entry_zone_m": [0, ENTRY_LIMIT_M], "selected": chosen,
            "previous_closure_sha256": file_hash(original_closure), "prior_validation": str(baseline),
            "prior_validation_sha256": file_hash(baseline), "parameters": closure["parameters"],
            "split_sha256": closure["split_sha256"], "safe_entry": safe_entry,
        })
        prior = json.loads(baseline.read_bytes())
        result = recheck(folder, assets, parquet, closure, chosen, prior, safe_entry=safe_entry)
        pointer = "latest_safe_entry.json" if safe_entry else "latest.json"
        write_json(ROOT / pointer, {"report": str(folder / "recheck_report.json"),
                                   "status": result["kpi3_recheck"]["status"]})
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--safe-entry", action="store_true", help="Use SUMO's maximum safe insertion speed")
    args = parser.parse_args()
    raise SystemExit(0 if run(safe_entry=args.safe_entry)["kpi3_recheck"]["status"] == "PASS" else 2)
