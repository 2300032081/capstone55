"""Screen SUMO safety settings using the I-80 calibration partition."""

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from math import isfinite
from pathlib import Path
from statistics import mean
import subprocess
import sys
from xml.etree import ElementTree as ET

# The two Windows DLL bundles cannot read Parquet and run libsumo in one process.
if "--prepare-only" not in sys.argv:
    import libsumo as api
    from src.evaluation.ngsim_av_stability import SafetyMonitor

import numpy as np

from src.calibration.engine import study_lock
from src.calibration.ngsim_boundary import create_inputs
from src.calibration.ngsim_pilot import LINKS, ORIGINS
from src.calibration.ngsim_pilot import DATASET, DURATION, WARMUP, _build_demand, _read_fcd, _xml, measure
from src.calibration.objectives import ACCEPTABLE_FIT_THRESHOLD, calibration_fit_score
from src.common.errors import SimulationError
from src.data.registry import load_dataset_config
from src.evaluation.ngsim_transfer import TRAINING_WINDOWS, entry_conditions, read_window
from src.evaluation.validation import I80, audit_i80, read_json
from src.experiments.matrix import file_hash, verify_prerequisites, write_json


STUDY_ROOT = Path("results/ngsim_i80/braking_revision")
MERGE_SCREEN = "--merge-screen" in sys.argv
HEADWAY_SCREEN = "--headway-screen" in sys.argv
SUBDIRECTORY = "headway_screen" if HEADWAY_SCREEN else "merge_screen" if MERGE_SCREEN else "."
ROOT = STUDY_ROOT / SUBDIRECTORY
GEOMETRY_SCREEN = "--geometry-screen" in sys.argv
if GEOMETRY_SCREEN:
    ROOT = STUDY_ROOT / "geometry_screen"
IDM_SCREEN = "--idm-screen" in sys.argv
if IDM_SCREEN:
    ROOT = STUDY_ROOT / "idm_screen"
ENTRY_SCREEN = "--entry-screen" in sys.argv
if ENTRY_SCREEN:
    ROOT = STUDY_ROOT / "entry_screen"
SEEDS = (42, 43, 44)
MAX_RATE = 1.0  # m/s squared, below the nominal car-following deceleration.
MERGE_ASSERTIVENESS = .6
FOLLOWING_HEADWAYS = {"headway_1_55": 1.55, "headway_1_80": 1.8}


def ramp_steps(steps, max_rate=MAX_RATE):
    """Transition toward each newly available cap, with no lookahead."""
    source = dict(steps)
    if (not source or min(source) != 0 or not all(isinstance(second, int) for second in source)
            or any(not isfinite(speed) or speed <= 0 for speed in source.values())
            or not isfinite(max_rate) or max_rate <= 0):
        raise ValueError("A speed schedule requires integer seconds starting at zero and positive finite speeds and slew")
    current = target = source[0]
    output = [(0, current)]
    # Leave time for the final scheduled transition to reach its target.
    final_steps = int(max(source.values()) / max_rate) + 2
    for second in range(1, max(source) + final_steps):
        target = source.get(second, target)
        if second in source:
            # The first reduced cap takes effect one second after observation.
            continue
        updated = min(current + max_rate, max(current - max_rate, target))
        if updated != current:
            output.append((second, updated))
            current = updated
    return output


def prepare_inputs(folder, config_assets, episode, closure, speeds, variant):
    folder.mkdir(parents=True, exist_ok=True)
    network = create_inputs(folder, config_assets, closure["parameters"], speeds, hov=True,
                            demand_file=episode / "i80.rou.xml", duration=DURATION)
    if file_hash(network) != closure["calibrated_network_sha256"]:
        raise SimulationError("The screening network differs from the closed I-80 network")
    route_file = folder / "routes.rou.xml"
    routes = ET.parse(route_file).getroot()
    if variant == "idm":
        for vehicle_type in routes.iter("vType"):
            vehicle_type.set("carFollowModel", "IDM")
            vehicle_type.attrib.pop("sigma", None)
    if variant.startswith("network_geometry"):
        starts = dict(zip(LINKS, ORIGINS))
        first_edge = {route.attrib["id"]: route.attrib["edges"].split()[0] for route in routes.findall("route")}
        lanes = {lane.attrib["id"]: lane for lane in ET.parse(network).iter("lane")}
        for car in routes.iter("vehicle"):
            edge = first_edge[car.attrib["route"]]
            lane = lanes[f"{edge}_{car.attrib['departLane']}"]
            shape = lane.attrib["shape"].split()
            x0, x1 = (float(point.split(",")[0]) for point in (shape[0], shape[-1]))
            station = starts[edge] + float(car.attrib["departPos"])
            fraction = min(1.0, max(0.0, (station - x0) / (x1 - x0)))
            car.set("departPos", f"{fraction * float(lane.attrib['length']):.3f}")
        if variant == "network_geometry_braking":
            for vehicle_type in routes.iter("vType"):
                vehicle_type.set("apparentDecel", vehicle_type.get("emergencyDecel", "9"))
    for node in routes.iter("vehicle"):
        node.set("departSpeed", "max")
    if variant == "cautious_merge":
        for vehicle_type in routes.iter("vType"):
            vehicle_type.set("lcAssertive", str(MERGE_ASSERTIVENESS))
    if variant in FOLLOWING_HEADWAYS:
        for vehicle_type in routes.iter("vType"):
            vehicle_type.set("tau", str(FOLLOWING_HEADWAYS[variant]))
    _xml(route_file, routes)
    if variant == "entry_only":
        boundary = folder / "boundary.add.xml"
        signs = ET.parse(boundary).getroot()
        for sign in signs.findall("variableSpeedSign"):
            entry_lane, = (lane for lane in sign.attrib["lanes"].split() if lane.startswith("approach_"))
            sign.set("lanes", entry_lane)
        _xml(boundary, signs)
    if variant != "ramp":
        return
    boundary = folder / "boundary.add.xml"
    signs = ET.parse(boundary).getroot()
    for sign in signs.findall("variableSpeedSign"):
        steps = [(int(node.get("time")), float(node.get("speed"))) for node in sign.findall("step")]
        for node in list(sign):
            sign.remove(node)
        for time, speed in ramp_steps(steps):
            if time < DURATION:
                ET.SubElement(sign, "step", time=str(time), speed=f"{speed:.6f}")
    _xml(boundary, signs)


def screen_case(job):
    folder, config_assets, episode, closure, speeds, variant, seed = job
    prepare_inputs(folder, config_assets, episode, closure, speeds, variant)
    fcd = folder / "trajectory.xml"
    log = folder / "sumo.log"
    collision = folder / "collisions.xml"
    safety = SafetyMonitor()
    api.start(["sumo", "-c", str(folder / "i80.sumocfg"), "--seed", str(seed), "--fcd-output", str(fcd.resolve()),
               "--precision", "6", "--no-step-log", "true", "--log", str(log.resolve()),
               "--collision-output", str(collision.resolve())])
    try:
        while api.simulation.getTime() < DURATION:
            api.simulationStep()
            seconds = api.simulation.getTime()
            if WARMUP <= seconds < DURATION:
                safety.observe(api, seconds)
    finally:
        api.close()
    simulated = measure(_read_fcd(fcd, use_network_x=variant.startswith("network_geometry")))
    with np.load(episode / "training_metrics.npz") as stored:
        expected = {key: stored[key] for key in ("flow", "headway", "flow_series")}
        expected["lane_change_rate"] = float(stored["lane_change_rate"])
        expected["lane_speeds"] = {lane: stored[f"lane_{lane}"] for lane in range(1, 7)}
    fit, parts = calibration_fit_score(expected, simulated)
    if safety.distance <= 0:
        raise SimulationError("No observed simulation mileage")
    triggers = Counter(reason for event in safety.events for reason in event["reasons"])
    row = {"variant": variant, "seed": seed, "episode": episode.name, "fit": fit, "fit_components": parts,
           "violation_count": len(safety.events), "violations_by_type": dict(triggers),
           "events": safety.events, "vehicle_km": safety.distance / 1000, "fcd": str(fcd), "log": str(log),
           "collision_log": str(collision)}
    write_json(folder / "manifest.json", row)
    return row


def run(workers):
    verify_prerequisites()
    audit_i80()
    ROOT.mkdir(parents=True, exist_ok=True)
    with study_lock(ROOT / "run.lock"):
        return run_locked(workers)


def run_locked(workers):
    command = [sys.executable, "-m", "src.evaluation.ngsim_braking_revision", "--prepare-only"]
    if MERGE_SCREEN:
        command.append("--merge-screen")
    if HEADWAY_SCREEN:
        command.append("--headway-screen")
    if GEOMETRY_SCREEN:
        command.append("--geometry-screen")
    if IDM_SCREEN:
        command.append("--idm-screen")
    if ENTRY_SCREEN:
        command.append("--entry-screen")
    subprocess.run(command, check=True)
    closed = read_json(I80 / "calibration_closure.json")
    plan = read_json(ROOT / "protocol.json")
    assets = load_dataset_config(DATASET).get_sumo_config_path().parent
    jobs = []
    for start in TRAINING_WINDOWS:
        episode = ROOT / str(start)
        speeds = {int(lane): caps for lane, caps in read_json(episode / "speed_conditions.json").items()}
        for variant, seed in product(plan["variants"], SEEDS):
            jobs.append((episode / f"{variant}_{seed}", assets, episode, closed, speeds, variant, seed))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        results = []
        for row in pool.map(screen_case, jobs):
            results.append(row)
            print(f"{row['episode']} {row['variant']} seed {row['seed']}: "
                  f"fit {row['fit']:.2f}, {row['violation_count']} violation events", flush=True)
    variants = {}
    for name in plan["variants"]:
        runs = [row for row in results if row["variant"] == name]
        scores = {str(start): mean(row["fit"] for row in runs if row["episode"] == str(start))
                  for start in TRAINING_WINDOWS}
        variants[name] = {"fit_by_episode": scores, "violation_count": sum(row["violation_count"] for row in runs),
                          "qualified": all(value >= ACCEPTABLE_FIT_THRESHOLD for value in scores.values())
                          and all(row["violation_count"] == 0 for row in runs)}
    report = {"protocol": plan, "runs": results, "variants": variants}
    write_json(ROOT / "report.json", report)
    print(variants, flush=True)
    return report


def prepare():
    closure = read_json(I80 / "calibration_closure.json")
    pointer = read_json(I80.parent / "transfer_revision/latest_safe_entry.json")
    archived_revision = Path(pointer["report"]).with_name("revision_closure.json")
    selected = read_json(archived_revision)
    if not selected["safe_entry"] or selected["parameters"] != closure["parameters"]:
        raise SimulationError("Cannot verify the archived safe-insertion parameters")
    quantile = selected["selected"]["entry_speed_quantile"]
    config = load_dataset_config(DATASET)
    assets = config.get_sumo_config_path().parent
    parquet = Path(config.processed_data_path) / "trajectories.parquet"
    plan = {"dataset": DATASET, "is_synthetic": False, "scope": "Training only, 0% AV",
            "starts_ms": list(TRAINING_WINDOWS), "cutoff_ms": closure["start_ms"],
            "split_sha256": closure["split_sha256"], "source_sha256": file_hash(parquet),
            "model_sha256": file_hash(archived_revision), "entry_quantile": quantile, "seeds": list(SEEDS),
            "variants": ["step", "ramp"], "max_cap_slew_m_s2": MAX_RATE,
            "fit_threshold": ACCEPTABLE_FIT_THRESHOLD,
            "qualification": "Both training episodes must average at least 80, with zero violations in every ramp run."}
    if MERGE_SCREEN:
        comparison = STUDY_ROOT / "report.json"
        plan.update(variants=["cautious_merge"], lcAssertive=MERGE_ASSERTIVENESS,
                    step_control_sha256=file_hash(comparison),
                    qualification="Both training episodes must average at least 80, with zero violations in every candidate run.")
    if HEADWAY_SCREEN:
        plan.update(variants=list(FOLLOWING_HEADWAYS), desired_headway_seconds=FOLLOWING_HEADWAYS,
                    step_control_sha256=file_hash(STUDY_ROOT / "report.json"),
                    qualification="Both training episodes must average at least 80, with zero violations in every candidate run.")
    if GEOMETRY_SCREEN:
        plan.update(variants=["network_geometry", "network_geometry_braking"],
                    position_mapping="Project corridor stations onto straight SUMO lane shapes; score SUMO x",
                    braking_variant="Followers anticipate their leader's emergency braking capability",
                    qualification="Both episodes must average at least 80 with zero violations in all seeds.")
    if IDM_SCREEN:
        plan.update(variants=["idm"], car_following_model="IDM",
                    qualification="Both training episodes must average at least 80 and all six runs must have zero violations.")
    if ENTRY_SCREEN:
        plan.update(variants=["entry_only"], boundary_scope="Measured entry speeds applied to the approach edge only",
                    qualification="Both episodes must average at least 80 with zero violations across all six runs.")
    if plan["source_sha256"] != closure["processed_sha256"]:
        raise SimulationError("Processed observations changed")
    plan_file = ROOT / "protocol.json"
    if plan_file.exists() and read_json(plan_file) != plan:
        raise SimulationError("The braking revision protocol changed")
    if not plan_file.exists():
        write_json(plan_file, plan)
    for start in TRAINING_WINDOWS:
        episode = ROOT / str(start)
        episode.mkdir(exist_ok=True)
        observed = read_window(parquet, start, DURATION, closure["start_ms"], ROOT)
        speeds, _ = entry_conditions(observed, quantile, DURATION)
        _build_demand(episode, observed, type_source=assets / "i80.rou.xml")
        expected = measure(observed)
        np.savez_compressed(episode / "training_metrics.npz", flow=expected["flow"], headway=expected["headway"],
                            flow_series=expected["flow_series"], lane_change_rate=expected["lane_change_rate"],
                            **{f"lane_{lane}": samples for lane, samples in expected["lane_speeds"].items()})
        write_json(episode / "speed_conditions.json", speeds)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=6)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--merge-screen", action="store_true", help="Test wider lane-change gaps with the step schedule")
    mode.add_argument("--headway-screen", action="store_true", help="Test longer following headways with the step schedule")
    mode.add_argument("--geometry-screen", action="store_true", help="Test corrected lane coordinates and braking anticipation")
    mode.add_argument("--idm-screen", action="store_true", help="Test the Intelligent Driver Model on calibration data")
    mode.add_argument("--entry-screen", action="store_true", help="Apply measured entry speeds only on the approach")
    parser.add_argument("--prepare-only", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.prepare_only:
        prepare()
    else:
        run(args.workers)
