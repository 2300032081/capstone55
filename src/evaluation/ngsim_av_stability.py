"""Run the matched I-80 AV matrix with a separately recorded empirical baseline."""

from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
import shutil
from statistics import mean, stdev
from xml.etree import ElementTree as ET

import libsumo as api  # Load SUMO's native libraries before pandas loads Arrow.

from src.calibration.engine import study_lock
from src.calibration.ngsim_pilot import DURATION, WARMUP, _xml
from src.common.errors import SimulationError
from src.evaluation.av_benefit import effects
from src.evaluation.flip_detector import detect_flips, stability
from src.evaluation.kpis import conclusion_stability, violation_reasons
from src.evaluation.validation import I80, audit_i80, read_json
from src.experiments.matrix import file_hash, verify_prerequisites, write_json
from src.simulation.av.assignment import PENETRATION_LEVELS
from src.simulation.av.scenario import AVScenario, scenario_options


ROOT = Path("results/ngsim_i80/av_stability")
BASELINE_SEEDS = tuple(range(45, 55))
MATRIX_SEEDS = BASELINE_SEEDS[:3]
METRICS = {
    "throughput": ("traffic", "throughput", 1),
    "delay": ("traffic", "delay", -1),
    "violation_rate": ("traffic", "violation_rate", -1),
}


class SafetyMonitor:
    def __init__(self):
        self.active = {}
        self.events = []
        self.distance = 0.0

    def observe(self, api, seconds):
        vehicle = api.vehicle
        cars = vehicle.getIDList()
        speeds = {car: vehicle.getSpeed(car) for car in cars}
        collision = set(api.simulation.getCollidingVehiclesIDList())
        self.distance += sum(speeds.values()) * api.simulation.getDeltaT()
        active = {}
        for car, speed in speeds.items():
            leader = vehicle.getLeader(car, 150.0)
            ttc = headway = None
            if leader and leader[0] in speeds:
                gap = max(0.0, leader[1] + vehicle.getMinGap(car))
                closing = speed - speeds[leader[0]]
                ttc = gap / closing if closing > 0 else None
                headway = gap / speed if speed > 0 else None
            reasons = violation_reasons(collision=car in collision, ttc=ttc, acceleration=vehicle.getAcceleration(car),
                                        headway=headway, speed=speed)
            if reasons:
                event = self.active.get(car)
                if event is None:
                    event = {"vehicle": car, "start_seconds": seconds, "reasons": []}
                    self.events.append(event)
                event["end_seconds"] = seconds
                event["reasons"] = sorted(set(event["reasons"]) | set(reasons))
                active[car] = event
        self.active = active


def profiles_from_archive():
    selected = read_json(I80.parent / "empirical_alternatives/report.json")
    if selected["dataset"] != "ngsim_i80" or selected["status"] != "PASS":
        raise SimulationError("Confirmed empirical alternatives are required before the AV matrix")
    reference = read_json(read_json(I80 / "calibration_closure.json")["calibration_report"])
    profiles = {"reference": reference["best_by_fit"]["output_dir"]}
    for alternative in selected["distinct_alternatives"]:
        trial = selected["confirmations"][int(alternative["trial"]) - 1]["screen"]
        profiles[alternative["trial"]] = trial["output_dir"]
    return profiles


def prepare_case(folder, inputs, approach, penetration, seed):
    folder.mkdir(parents=True, exist_ok=True)
    source = Path(inputs)
    for name in ("network.net.xml", "boundary.add.xml"):
        shutil.copyfile(source / name, folder / name)
    routes = ET.parse(source / "routes.rou.xml").getroot()
    model = AVScenario(routes, scenario_options(f"av_{approach}_{penetration}"), seed)
    _xml(folder / "routes.rou.xml", routes)
    config = ET.parse(source / "i80.sumocfg").getroot()
    config.find("./input/net-file").set("value", "network.net.xml")
    _xml(folder / "i80.sumocfg", config)
    return model


def simulate_cell(job):
    profile, source, approach, penetration, seed = job
    case_id = f"{profile}_{approach}_{penetration}_{seed}"
    folder = ROOT / "runs" / case_id
    evidence = folder / "manifest.json"
    if evidence.is_file():
        row = read_json(evidence)
        if all(Path(name).is_file() and file_hash(name) == digest for name, digest in row["output_hashes"].items()):
            return row
    model = prepare_case(folder, source, approach, penetration, seed)
    trip = folder / "tripinfo.xml"
    collision = folder / "collisions.xml"
    log = folder / "sumo.log"
    safety = SafetyMonitor()
    api.start(["sumo", "-c", str(folder / "i80.sumocfg"), "--seed", str(seed), "--no-step-log", "true",
               "--tripinfo-output", str(trip.resolve()), "--collision-output", str(collision.resolve()),
               "--log", str(log.resolve())])
    steps = 0
    try:
        version = api.getVersion()[1]
        if "1.27.1" not in version:
            raise SimulationError(f"Expected the archived SUMO 1.27.1 engine, found {version}")
        while api.simulation.getTime() < DURATION:
            api.simulationStep()
            steps += 1
            model.after_step(api)
            seconds = api.simulation.getTime()
            if WARMUP <= seconds < DURATION:
                safety.observe(api, seconds)
    finally:
        api.close()
    trips = [row for row in ET.parse(trip).getroot().iter("tripinfo")
             if WARMUP <= float(row.get("arrival")) < DURATION]
    if steps != DURATION * 10 or not trips or safety.distance <= 0:
        raise SimulationError(f"Incomplete SUMO telemetry for {case_id}")
    safety_path = folder / "safety_events.json"
    write_json(safety_path, {"events": safety.events, "vehicle_km": safety.distance / 1000})
    values = {"throughput": len(trips) * 3600 / (DURATION - WARMUP),
              "delay": mean(float(row.get("timeLoss")) for row in trips),
              "violation_rate": len(safety.events) * 1000 / (safety.distance / 1000)}
    row = {"id": case_id, "dataset": "ngsim_i80", "status": "COMPLETE", "calibration": profile,
           "approach": approach, "penetration": penetration, "seed": seed, "steps": steps,
           "sumo_version": version, "vehicles_av": len(model.applied), "vehicles_human": model.human_departed,
           "metrics": {"traffic": {name: {"value": value} for name, value in values.items()}},
           "output_hashes": {str(path): file_hash(path) for path in (trip, collision, log, safety_path)}}
    write_json(evidence, row)
    return row


def run(workers):
    verify_prerequisites()
    audit_i80()
    ROOT.mkdir(parents=True, exist_ok=True)
    with study_lock(ROOT / "run.lock"):
        return run_locked(workers)


def run_locked(workers):
    profiles = profiles_from_archive()
    inputs = [Path(folder) / name for folder in profiles.values()
              for name in ("network.net.xml", "routes.rou.xml", "boundary.add.xml", "i80.sumocfg")]
    inputs.extend(Path("configs/av_scenarios").glob("*.yaml"))
    plan = {"dataset": "ngsim_i80", "scope": "NGSIM I-80 calibration-period demand; simulated AV outcomes",
            "profiles": profiles, "baseline_seeds": list(BASELINE_SEEDS), "matrix_seeds": list(MATRIX_SEEDS),
            "levels": list(PENETRATION_LEVELS), "warmup_seconds": WARMUP, "end_seconds": DURATION,
            "metrics": list(METRICS), "input_sha256": {str(path): file_hash(path) for path in inputs},
            "safety": "TraCI leader and motion data every 0.1 seconds. Consecutive violations for one vehicle count once."}
    protocol = ROOT / "protocol.json"
    if protocol.is_file() and read_json(protocol) != plan:
        raise SimulationError("Empirical matrix inputs or protocol have changed")
    if not protocol.exists():
        write_json(protocol, plan)
    print(f"Baseline: {len(BASELINE_SEEDS)} seeds. Matrix: {len(profiles)} profiles, 2 approaches, 5 levels, 3 seeds.",
          flush=True)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        baseline_jobs = [("reference", profiles["reference"], "a", 0, seed) for seed in BASELINE_SEEDS]
        baseline_runs = list(pool.map(simulate_cell, baseline_jobs))
        baseline = {}
        for name in METRICS:
            samples = [row["metrics"]["traffic"][name]["value"] for row in baseline_runs]
            sigma = stdev(samples)
            baseline[name] = {"mean": mean(samples), "std_dev": sigma, "flip_threshold_2sigma": 2 * sigma,
                              "per_seed": samples}
        frozen = ROOT / "empirical_baseline.json"
        record = {"protocol_sha256": file_hash(protocol), "n_seeds": len(baseline_runs), "metrics": baseline}
        if frozen.exists() and read_json(frozen) != record:
            raise SimulationError("The recorded empirical baseline has changed")
        if not frozen.exists():
            write_json(frozen, record)
        print("Recorded the ten-seed empirical baseline before running AV cells.", flush=True)
        jobs = [(profile, profiles[profile], approach, level, seed)
                for profile, approach, level, seed in product(profiles, ("a", "b"), PENETRATION_LEVELS, MATRIX_SEEDS)
                if level or approach == "a"]
        rows = []
        for index, row in enumerate(pool.map(simulate_cell, jobs), 1):
            rows.append(row)
            if index % 15 == 0 or index == len(jobs):
                print(f"Completed {index}/{len(jobs)} distinct SUMO cells.", flush=True)
    rows.extend({**row, "id": row["id"] + "_shared", "approach": "b"}
                for row in list(rows) if row["penetration"] == 0)
    paired = effects(rows, profiles, MATRIX_SEEDS, metrics=METRICS)
    comparisons = detect_flips(paired, baseline)
    scores = {}
    for approach in ("a", "b"):
        subset = [row for row in paired if row["approach"] == approach]
        cells = [row for row in comparisons if row["approach"] == approach]
        score = stability(subset, cells, baseline)
        score["full_rubric_score"] = score["score"] if all(row["complete"] for row in cells) else None
        score["status"] = "complete" if score["full_rubric_score"] is not None else "insufficient_data"
        score.pop("missing_metric", None)
        scores[approach] = score
    result = conclusion_stability({name: score["full_rubric_score"] for name, score in scores.items()})
    write_json(ROOT / "report.json", {"dataset": "ngsim_i80", "is_synthetic": False, "result": result,
                                     "protocol": str(protocol), "baseline": str(frozen), "runs": rows,
                                     "paired_effects": paired, "comparisons": comparisons, "scores": scores})
    print(result, flush=True)
    return result


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    run(args.workers)
