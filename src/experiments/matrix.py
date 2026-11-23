"""Execute and audit paired SUMO experiments."""

from collections import defaultdict
import csv
from dataclasses import asdict, dataclass
from hashlib import file_digest
from itertools import combinations, product
import json
from pathlib import Path
from statistics import mean, stdev
import subprocess
import sys
import time
from xml.etree.ElementTree import ParseError

from scipy.stats import t
import yaml

from src.calibration.engine import study_lock
from src.common.errors import Robo28Error, SimulationError
from src.data.readiness import check_readiness
from src.data.registry import load_dataset_config
from src.evaluation.metrics import compute_metrics, metrics_to_dict
from src.simulation.av.assignment import PENETRATION_LEVELS
from src.simulation.dataset_runner import compute_config_hash, run_dataset_scenario
from src.simulation.sumo_env import get_tool_version

REQUIRED_TAGS = ("kpi-rubric-frozen-v1", "split-frozen-v1", "baseline-variability-frozen-v1",
                 "diversity-rule-frozen-v1")
DEFAULT_CONFIG = "configs/experiments/matrix.yaml"


@dataclass(frozen=True)
class Cell:
    dataset: str
    calibration: str
    approach: str
    penetration: int
    seed: int

    @property
    def id(self):
        return compute_config_hash(asdict(self))[:20]


def enumerate_cells(dataset, profiles, seeds, *, smoke=False):
    combinations_ = product(profiles, ("a", "b"), PENETRATION_LEVELS, seeds)
    if smoke:
        combinations_ = product(profiles[:1], ("a",), (0, 100), seeds[:1])
    return [Cell(dataset, *factors) for factors in combinations_]


def verify_prerequisites():
    tags = subprocess.check_output(["git", "tag", "--list"], text=True).splitlines()
    missing = set(REQUIRED_TAGS) - set(tags)
    if missing:
        raise SimulationError(f"Missing frozen tags: {', '.join(sorted(missing))}")
    if subprocess.run([sys.executable, "scripts/verify_frozen.py"], check=False).returncode:
        raise SimulationError("Frozen definitions failed verification")


def file_hash(path):
    with Path(path).open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def input_hash(config):
    base = Path(config.get_dataset_root())
    assets = [config.get_sumo_network_path(), config.get_sumo_routes_path(), config.get_sumo_config_path()]
    if config.sumo.additional_file:
        assets.append(base / config.sumo.additional_file)
    assets += list(Path("configs/av_scenarios").glob("*.yaml"))
    assets += list(Path("src/simulation/av").glob("*.py"))
    assets += [Path(name) for name in ("src/simulation/dataset_runner.py", "src/simulation/runner.py",
                                      "src/evaluation/metrics.py", "src/experiments/matrix.py",
                                      "docs/00_requirements/FROZEN_HASHES.json")]
    return compute_config_hash({
        "dataset": config.model_dump(mode="json"), "sumo": get_tool_version("sumo"),
        "files": {str(path): file_hash(path) for path in assets},
    })


def write_json(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temp.replace(path)


def read_cache(path, expected_hash):
    try:
        entry = json.loads(path.read_bytes())
        if entry["status"] == "COMPLETE" and entry["config_hash"] == expected_hash:
            outputs = entry["output_hashes"]
            if outputs and all(file_hash(file) == digest for file, digest in outputs.items()):
                return entry
    except (OSError, ValueError, KeyError):
        pass
    return None


def run_cell(cell, profile, duration, inputs, path):
    fingerprint = compute_config_hash({"inputs": inputs, "cell": asdict(cell),
                                       "params": profile, "duration": duration})
    cached = read_cache(path, fingerprint)
    if cached:
        return cached
    row = {"id": cell.id, **asdict(cell), "config_hash": fingerprint,
           "status": "RUNNING", "attempts": [], "metrics": None}
    try:
        previous = json.loads(path.read_bytes())
        if previous["config_hash"] == fingerprint and previous["status"] in {"RUNNING", "FAILED"}:
            row["attempts"] = previous["attempts"]
    except (OSError, ValueError, KeyError):
        pass
    write_json(path, row)
    for _ in range(len(row["attempts"]), 2):
        started = time.monotonic()
        manifest = None
        try:
            manifest = run_dataset_scenario(
                cell.dataset, f"av_{cell.approach}_{cell.penetration}", cell.seed,
                calibration_id=cell.calibration, vehicle_parameters=profile, duration_override_seconds=duration,
            )
            if not manifest.success:
                raise SimulationError(manifest.error_message)
            output = Path(manifest.output_dir)
            trip = Path(manifest.tripinfo_file)
            files = [output / "manifest.json", trip, Path(manifest.summary_file), Path(manifest.collision_file),
                     Path(manifest.log_file), trip.with_name(trip.name.replace("tripinfo.xml", "fcd.xml"))]
            values = compute_metrics(trip, summary_file=Path(manifest.summary_file),
                                     warmup_seconds=manifest.warmup_sim_seconds,
                                     simulation_duration=manifest.duration_sim_seconds,
                                     network_file=load_dataset_config(cell.dataset).get_sumo_network_path())
            outputs = {str(file): file_hash(file) for file in files}
            if not values.throughput_completed_trips.is_valid():
                raise SimulationError("No valid throughput in the measurement window")
            row.update(status="COMPLETE", metrics=metrics_to_dict(values), output_hashes=outputs,
                       storage_bytes=sum(file.stat().st_size for file in output.iterdir() if file.is_file()),
                       runtime_seconds=time.monotonic() - started, simulation_manifest=str(files[0]),
                       oracle={"status": "NOT_APPLICABLE",
                               "reason": "The congested multilane merge is outside the uniform single-lane oracle."})
            break
        except (Robo28Error, OSError, ValueError, ParseError) as error:
            row["attempts"].append({"error": str(error), "run_id": manifest.run_id if manifest else None})
            write_json(path, row)
    if row["status"] != "COMPLETE":
        row["status"] = "FAILED"
    write_json(path, row)
    return row


def numeric_metrics(row):
    return {f"{group}.{name}": metric["value"]
            for group, values in row["metrics"].items() if group != "metadata"
            for name, metric in values.items()}


def statistics(rows):
    groups = defaultdict(list)
    paired = defaultdict(list)
    for row in rows:
        groups[row["calibration"], row["approach"], row["penetration"]].append(row)
        if row["status"] == "COMPLETE":
            paired[row["seed"], row["approach"]].append(row)
    summary, identical = [], []
    for (calibration, approach, penetration), group in groups.items():
        values = defaultdict(list)
        for row in group:
            if row["status"] == "COMPLETE":
                for metric, value in numeric_metrics(row).items():
                    valid = values[metric]
                    if value is not None:
                        valid.append(value)
        for metric, present in values.items():
            count = len(present)
            average = mean(present) if count else None
            spread = stdev(present) if count > 1 else None
            margin = float(t.ppf(0.975, count - 1) * spread / count**0.5) if count > 1 else None
            summary.append({"calibration": calibration, "approach": approach, "penetration": penetration,
                            "metric": metric, "n_valid": count, "n_planned": len(group), "mean": average,
                            "sd": spread, "ci95_low": average - margin if margin is not None else None,
                            "ci95_high": average + margin if margin is not None else None})
    for group in paired.values():
        for a, b in combinations(group, 2):
            first, second = numeric_metrics(a), numeric_metrics(b)
            if first == second and any(value is not None for value in first.values()):
                identical.append([a["id"], b["id"]])
    return summary, identical


def throughput_diagnostics(summary):
    groups = defaultdict(dict)
    for row in summary:
        if row["metric"] == "throughput.veh_per_hour" and row["n_valid"] == row["n_planned"]:
            groups[row["calibration"], row["approach"]][row["penetration"]] = row["mean"]
    result = []
    for (calibration, approach), levels in groups.items():
        values = [levels[level] for level in PENETRATION_LEVELS if level in levels]
        deltas = [after - before for before, after in zip(values, values[1:])]
        result.append({"calibration": calibration, "approach": approach, "mean_by_penetration": levels,
                       "non_monotonic": any(d > 0 for d in deltas) and any(d < 0 for d in deltas)})
    return result


def write_cells(path, rows):
    metrics = sorted({metric for row in rows if row["status"] == "COMPLETE" for metric in numeric_metrics(row)})
    fields = ["id", "dataset", "calibration", "approach", "penetration", "seed", "config_hash",
              "status", "simulation_manifest", "runtime_seconds", *metrics]
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({**row, **(numeric_metrics(row) if row["status"] == "COMPLETE" else {})})


def run_matrix(dataset, config_file=DEFAULT_CONFIG, *, smoke=False, confirm=False):
    verify_prerequisites()
    config = load_dataset_config(dataset)
    readiness = check_readiness(dataset)
    if not readiness.is_ready():
        raise SimulationError(f"{dataset} blocked: {'; '.join(readiness.findings)}")
    if dataset != "sumo_example" or not config.is_synthetic:
        raise SimulationError("The matrix requires accepted standard calibrations for this dataset")
    settings = yaml.safe_load(Path(config_file).read_bytes())
    report = json.loads((Path("results/calibration") / f"{dataset}_alternatives.json").read_bytes())
    profiles = {f"{row['calibration_id']}:{row['trial']}": row["params"]
                for row in report["groups"]["standard"]["accepted"]}
    seeds = settings["seeds"]
    if not profiles or not seeds or len(seeds) != len(set(seeds)) or any(type(seed) != int or seed < 0 for seed in seeds):
        raise SimulationError("The matrix requires selected profiles and distinct nonnegative seeds")
    root = Path(config.output_base_dir) / "matrix"
    mode = "smoke" if smoke else "full"
    folder = root / mode
    manifests = folder / "cells"
    manifests.mkdir(parents=True, exist_ok=True)
    with study_lock(root / "matrix.lock"):
        return execute_matrix(config, profiles, settings, seeds, folder, manifests, smoke, confirm)


def execute_matrix(config, profiles, settings, seeds, folder, manifests, smoke, confirm):
    duration = settings["smoke_duration_seconds"] if smoke else None
    inputs = input_hash(config)
    cells = enumerate_cells(config.id, list(profiles), seeds, smoke=smoke)
    # Use prior measured SUMO runs for estimation. Approach B's TraCI overhead
    # can be substantially higher than the native CACC runtime.
    previous = []
    for path in Path(config.output_base_dir).glob(f"{config.id}_av_*_*/manifest.json"):
        run = json.loads(path.read_bytes())
        if run.get("success") and run.get("av"):
            previous.append(run)
    if not previous:
        raise SimulationError("Run the AV smoke simulations from Prompt 10 before estimating a matrix")
    span = duration or config.simulation.duration_seconds
    max_seconds = max(run["duration_seconds"] / run["duration_sim_seconds"] for run in previous) * span
    max_bytes = max(Path(run["tripinfo_file"]).with_name(
        Path(run["tripinfo_file"]).name.replace("tripinfo.xml", "fcd.xml")
    ).stat().st_size / run["duration_sim_seconds"] for run in previous) * span
    estimate = {"cells": len(cells), "simulation_attempts": 2 * len(cells),
                "wall_seconds": round(2 * len(cells) * (max_seconds + 5), 2),
                "storage_mb": round(2 * len(cells) * max_bytes * 1.20 / 1_000_000, 2)}
    print(f"{config.id} SYNTHETIC matrix estimate: {estimate}")
    if not smoke:
        smoke_path = folder.parent / "smoke" / "matrix.json"
        ready = json.loads(smoke_path.read_bytes()) if smoke_path.is_file() else {}
        if (ready.get("status") != "COMPLETE" or ready.get("input_hash") != inputs
                or ready.get("profiles") != {next(iter(profiles)): next(iter(profiles.values()))}
                or ready.get("seeds") != seeds[:1] or ready.get("duration_seconds") != settings["smoke_duration_seconds"]):
            raise SimulationError("Run and verify the matching smoke matrix before the full matrix")
        for cell in enumerate_cells(config.id, list(profiles), seeds, smoke=True):
            fingerprint = compute_config_hash({"inputs": inputs, "cell": asdict(cell),
                                               "params": profiles[cell.calibration],
                                               "duration": settings["smoke_duration_seconds"]})
            if read_cache(smoke_path.parent / "cells" / f"{cell.id}.json", fingerprint) is None:
                raise SimulationError("Smoke cell output changed. Rerun the smoke matrix.")
        if not confirm:
            raise SimulationError("Full matrix requires approval after smoke and --confirm")
    elif not confirm and any(estimate[name] > limit for name, limit in settings["limits"].items()):
        raise SimulationError("Smoke estimate exceeds configured limits. Pass --confirm.")
    rows = [run_cell(cell, profiles[cell.calibration], duration, inputs, manifests / f"{cell.id}.json")
            for cell in cells]
    summary, defects = statistics(rows)
    failures = [row for row in rows if row["status"] != "COMPLETE"]
    result = {"dataset": config.id, "is_synthetic": True, "input_hash": inputs, "estimate": estimate,
              "status": "PARTIAL" if failures or defects else "COMPLETE",
              "profiles": {cell.calibration: profiles[cell.calibration] for cell in cells},
              "seeds": seeds[:1] if smoke else seeds, "duration_seconds": span,
              "completed": len(rows) - len(failures), "failed": len(failures), "identical_metric_defects": defects,
              "throughput_diagnostics": throughput_diagnostics(summary),
              "cells": [str(manifests / f"{row['id']}.json") for row in rows]}
    write_cells(folder / "cells.csv", rows)
    write_json(folder / "summary.json", summary)
    write_json(folder / "failures.json", [row for row in rows if row["attempts"]])
    write_json(folder / "matrix.json", result)
    print(f"{result['status']}: {result['completed']} complete, {result['failed']} failed, "
          f"{len(defects)} identical-metric defects. Evidence: {folder / 'matrix.json'}")
    return result
