"""Evaluate closed NGSIM settings once against the frozen chronological holdout."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from statistics import mean, stdev
from uuid import uuid4
from xml.etree import ElementTree as ET

import numpy as np
import pandas as pd
from scipy.stats import t

from src.calibration.engine import study_lock
from src.calibration.ngsim_boundary import create_inputs
from src.calibration.ngsim_pilot import DATASET, WARMUP, WINDOW, _build_demand, _read_fcd, _summary, measure, trajectory_samples
from src.calibration.objectives import calibration_fit_score
from src.common.errors import SimulationError
from src.data.registry import load_dataset_config
from src.experiments.matrix import file_hash, verify_prerequisites, write_json
from src.evaluation.validation import check_calibration_access, observation_confidence
from src.simulation.output_validation import validate_simulation_outputs
from src.simulation.runner import run_sumo
from src.simulation.sumo_env import get_tool_version

ROOT = Path("results/ngsim_i80/validation")
BLOCK_SECONDS = 60
VALIDATION_DURATION = WARMUP + 2 * WINDOW
SEEDS = (45, 46, 47)
DELTA_PP = 3
METRICS = ("flow_veh_per_hour", "mean_headway_seconds", *(f"lane_{i}_mean_speed_m_s" for i in range(1, 7)))


def _log_access(path, *, state, **record):
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps({"time": datetime.now(timezone.utc).isoformat(), "state": state,
                                 "caller": "src.evaluation.ngsim_validation", "partition": "validation",
                                 **record}) + "\n")


def _closed_inputs(config, requested):
    """Verify the selected model, scoring definitions and source without reading held-out rows."""
    pilot_root = Path(config.output_base_dir)
    pointer = json.loads((pilot_root / "boundary_calibration/latest_hov.json").read_bytes())
    report_path = Path(pointer["report"])
    report = json.loads(report_path.read_bytes())
    if pointer["status"] != "PASS" or report["status"] != "PASS" or report["dataset"] != DATASET:
        raise SimulationError("A confirmed I-80 boundary calibration is required")
    chosen = report["best_by_fit"]
    if requested not in ("best", str(chosen["output_dir"]), Path(chosen["output_dir"]).name):
        raise SimulationError("The requested calibration is not the confirmed I-80 profile")
    baseline_path = pilot_root / "pilot/report.json"
    baseline = json.loads(baseline_path.read_bytes())
    original = config.get_sumo_config_path().parent
    for name, expected in baseline["assets"]["file_hashes"].items():
        if file_hash(original / name) != expected:
            raise SimulationError(f"Original I-80 model does not match calibration: {name}")
    selected_run = Path(chosen["output_dir"])
    for name, expected in chosen["asset_hashes"].items():
        if file_hash(selected_run / name) != expected:
            raise SimulationError(f"Confirmed I-80 model input changed: {name}")
    processed = Path(config.processed_data_path)
    manifest_path = processed / "split_manifest.json"
    parquet = processed / "trajectories.parquet"
    observation = report["observation"]
    if (observation["partition"] != "calibration" or file_hash(manifest_path) != observation["split_sha256"]
            or file_hash(parquet) != observation["processed_sha256"]):
        raise SimulationError("NGSIM observations or frozen split changed after calibration")
    split = json.loads(manifest_path.read_bytes())
    cutoff = int(split["metadata"]["time_cutoff"])
    last = int(split["metadata"]["time_max"])
    end = cutoff + VALIDATION_DURATION * 1000
    if (split["dataset_id"] != DATASET or split["split_method"] != "temporal"
            or observation["end_exclusive_ms"] > cutoff or not end - 100 <= last):
        raise SimulationError("The requested validation window is incompatible with the frozen split")
    audit = []
    for path in (pilot_root / "pilot/observation_access.jsonl",
                 pilot_root / "boundary_calibration/observation_access.jsonl"):
        events = [json.loads(row) for row in path.read_text(encoding="utf-8").splitlines() if row.strip()]
        check_calibration_access(events, cutoff, observation["split_sha256"])
        audit.append({"path": str(path), "records": len(events), "sha256": file_hash(path)})
    closure = {
        "dataset": DATASET, "is_synthetic": False, "calibration_closed": True,
        "profile": str(selected_run), "calibration_report": str(report_path),
        "calibration_report_sha256": file_hash(report_path), "calibration_access_audit": audit,
        "baseline_report_sha256": file_hash(baseline_path), "parameters": chosen["parameters"],
        "baseline_parameters": baseline["trials"][0]["parameters"],
        "boundary_sha256": chosen["asset_hashes"]["boundary.add.xml"],
        "calibrated_network_sha256": chosen["asset_hashes"]["network.net.xml"],
        "split_sha256": observation["split_sha256"], "processed_sha256": observation["processed_sha256"],
        "frozen_definitions_manifest_sha256": file_hash(Path("docs/00_requirements/FROZEN_HASHES.json")),
        "seeds": list(SEEDS), "start_ms": cutoff, "end_exclusive_ms": end, "required_gain_pp": DELTA_PP,
    }
    existing = ROOT / "calibration_closure.json"
    if existing.is_file():
        if json.loads(existing.read_bytes()) != closure:
            raise SimulationError("Existing held-out closure differs from the requested model or split")
    else:
        write_json(existing, closure)
    return closure, original, selected_run, parquet


def _read_holdout(closure, parquet):
    closure_path = ROOT / "calibration_closure.json"
    saved = json.loads(closure_path.read_bytes())
    if saved != closure or not saved.get("calibration_closed"):
        raise SimulationError("Held-out access requires the saved and verified calibration closure")
    start, end = closure["start_ms"], closure["end_exclusive_ms"]
    log = ROOT / "heldout_access.jsonl"
    details = {"what": str(parquet), "start_ms": start, "end_exclusive_ms": end,
               "why": "Held-out I-80 evaluation after calibration was closed",
               "closure_sha256": file_hash(closure_path)}
    _log_access(log, state="requested", **details)
    rows = pd.read_parquet(
        parquet, columns=["Vehicle_ID", "Global_Time", "Local_Y", "Lane_ID", "v_Vel", "v_Class"],
        filters=[("Global_Time", ">=", start), ("Global_Time", "<", end)],
    )
    if (rows.empty or rows["Global_Time"].min() != start or rows["Global_Time"].max() != end - 100
            or not rows["Global_Time"].drop_duplicates().sort_values().diff().dropna().eq(100).all()):
        _log_access(log, state="rejected", rows=len(rows), **details)
        raise SimulationError("The held-out records do not cover the planned 10 Hz evaluation window")
    _log_access(log, state="read", rows=len(rows), **details)
    rows = rows.rename(columns={"Vehicle_ID": "id", "Local_Y": "position", "Lane_ID": "lane", "v_Vel": "speed"})
    rows["tick"] = ((rows["Global_Time"] - start) // 100).astype("int32")
    return rows


def _fixed_boundary(path):
    root = ET.parse(path)
    return {int(sign.get("id").rsplit("_", 1)[1]): [float(step.get("speed")) for step in sign.findall("step")]
            for sign in root.getroot().findall("variableSpeedSign")}


def metric_blocks(data, seconds, **geometry):
    """Measure identical windows using observational samples or SUMO trajectories."""
    windowed, crossings, _ = trajectory_samples(data, VALIDATION_DURATION, **geometry)
    windowed["block"] = (windowed["tick"] - WARMUP * 10) // (10 * seconds)
    crossings["block"] = ((crossings["time"] - WARMUP) // seconds).astype(int)
    crossings["headway"] = crossings.groupby(["lane", "block"])["time"].diff()
    blocks = range((VALIDATION_DURATION - WARMUP) // seconds)
    result = []
    for block in blocks:
        at = crossings.loc[crossings["block"] == block]
        speeds = windowed[windowed["block"] == block].groupby("lane")["speed"].mean()
        record = {"flow_veh_per_hour": len(at) * 3600 / seconds}
        headways = at.loc[at["headway"] > 0, "headway"]
        record["mean_headway_seconds"] = float(headways.mean()) if len(headways) else None
        for lane in range(1, 7):
            record[f"lane_{lane}_mean_speed_m_s"] = float(speeds[lane]) if lane in speeds else None
        result.append(record)
    return result


def observed_intervals(data, **geometry):
    blocks = metric_blocks(data, BLOCK_SECONDS, **geometry)
    observed = metric_blocks(data, WINDOW, **geometry)
    result = []
    per_window = WINDOW // BLOCK_SECONDS
    for index, estimates in enumerate(observed):
        values = blocks[index * per_window:(index + 1) * per_window]
        intervals = {}
        for metric in METRICS:
            samples = [row[metric] for row in values if row[metric] is not None]
            if len(samples) == per_window and estimates[metric] is not None:
                half = float(t.ppf(.975, len(samples) - 1)) * stdev(samples) / len(samples) ** .5
                intervals[metric] = [max(0, estimates[metric] - half), estimates[metric] + half]
            else:
                intervals[metric] = None
        result.append({"window": index + 1, "observed": estimates, "ci95": intervals, "block_values": values})
    return result


def agreement(observed, simulations):
    """All required metrics must agree for a complete validation scenario."""
    windows = []
    for index, target in enumerate(observed):
        summary = {}
        for name in METRICS:
            values = [sim[index][name] for sim in simulations]
            interval = target["ci95"][name]
            good_data = interval is not None and len(values) == len(SEEDS) and all(
                v is not None and np.isfinite(v) for v in values)
            prediction = mean(values) if good_data else None
            within = interval[0] <= prediction <= interval[1] if good_data else None
            summary[name] = {"simulated_mean": prediction, "simulated_per_seed": values,
                             "observed": target["observed"][name], "observed_ci95": interval, "agreement": within}
        cases = [value["agreement"] for value in summary.values()]
        # The required conditions are conjunctive. One measured miss rules
        # out agreement even if another metric could not be measured.
        outcome = False if False in cases else None if None in cases else True
        windows.append({"window": target["window"], "metrics": summary, "agreement": outcome})
    complete = bool(windows) and all(row["agreement"] is not None for row in windows)
    rate = 100 * sum(row["agreement"] for row in windows) / len(windows) if complete else None
    return {"agreement_percent": rate, "windows": windows}


def kpi3_result(groups):
    baseline, calibrated = (groups[name]["agreement_percent"] for name in ("baseline", "calibrated"))
    target = baseline + DELTA_PP if baseline is not None else None
    status = "BLOCKED" if target is None or calibrated is None else "PASS" if calibrated >= target else "FAIL"
    return {"status": status, "baseline_percent": baseline, "target_percent": target,
            "calibrated_percent": calibrated,
            "gain_pp": calibrated - baseline if None not in (baseline, calibrated) else None}


def _simulate(folder, original, demand, observed, seed, parameters, *, speeds=None, calibrated_network=None):
    folder.mkdir()
    network = create_inputs(folder, original, parameters, speeds, hov=speeds is not None, demand_file=demand,
                            duration=VALIDATION_DURATION)
    if calibrated_network is not None and file_hash(network) != calibrated_network:
        raise SimulationError("Validation network differs from the closed calibrated model")
    result = run_sumo(folder / "i80.sumocfg", seed=seed, end_time=VALIDATION_DURATION, timeout_s=180,
                      output_dir=folder, collect_fcd=True)
    check = validate_simulation_outputs(folder, require_tripinfo=True, min_trips=1)
    if not result.success or not check.valid:
        raise SimulationError("SUMO holdout output validation failed")
    fcd = folder / f"{result.run_id}_fcd.xml"
    simulation = _read_fcd(fcd)
    fit, parts = calibration_fit_score(measure(observed, VALIDATION_DURATION), measure(simulation, VALIDATION_DURATION))
    run = {"seed": seed, "parameters": parameters, "network_sha256": file_hash(network),
           "routes_sha256": file_hash(folder / "routes.rou.xml"),
           "boundary_sha256": file_hash(folder / "boundary.add.xml"),
           "dataset": DATASET, "partition": "validation", "fcd": str(fcd), "log": str(result.log_file),
           "sumo_version": get_tool_version("sumo"),
           "diagnostic_rubric_fit": fit if np.isfinite(fit) else None,
           "diagnostic_rubric_components": {k: v if np.isfinite(v) else None for k, v in parts.items()},
           "metrics": metric_blocks(simulation, WINDOW)}
    path = folder / "manifest.json"
    write_json(path, run)
    return run["metrics"], str(path)


def run(requested="best"):
    verify_prerequisites()
    ROOT.mkdir(parents=True, exist_ok=True)
    config = load_dataset_config(DATASET)
    with study_lock(ROOT / "validation.lock"):
        closure, original, selected, parquet = _closed_inputs(config, requested)
        print("Held-out budget: 2 profiles × 3 matched seeds × 660 s. Calibration is closed.", flush=True)
        observed = _read_holdout(closure, parquet)
        output = ROOT / uuid4().hex[:12]
        output.mkdir()
        planned = observed_intervals(observed)
        demand = _build_demand(output, observed, type_source=original / "i80.rou.xml")
        profiles = [
            ("baseline", closure["baseline_parameters"], None),
            ("calibrated", closure["parameters"], _fixed_boundary(selected / "boundary.add.xml")),
        ]
        report = {
            "dataset": DATASET, "is_synthetic": False, "status": "RUNNING",
            "closure": str(ROOT / "calibration_closure.json"), "heldout_access_log": str(ROOT / "heldout_access.jsonl"),
            "start_ms": closure["start_ms"], "end_exclusive_ms": closure["end_exclusive_ms"],
            "warmup_seconds": WARMUP, "window_seconds": WINDOW,
            "seeds": list(SEEDS), "demand": demand, "groups": {}, "observed_intervals": planned,
            "observation_confidence": observation_confidence(planned),
        }
        evidence = output / "validation_report.json"
        write_json(evidence, report)
        for name, params, speeds in profiles:
            simulations, manifests, errors = [], [], []
            for seed in SEEDS:
                try:
                    metrics, path = _simulate(output / f"{name}_{seed}", original, output / "i80.rou.xml",
                                              observed, seed, params, speeds=speeds,
                                              calibrated_network=closure["calibrated_network_sha256"] if speeds else None)
                except (SimulationError, OSError, ValueError) as error:
                    errors.append({"seed": seed, "error": str(error)})
                else:
                    simulations.append(metrics)
                    manifests.append(path)
            report["groups"][name] = {**agreement(planned, simulations), "manifests": manifests, "errors": errors}
            write_json(evidence, report)
        result = kpi3_result(report["groups"])
        status = result["status"]
        report.update(status=status, kpi3=result,
                      limitations=["Two five-minute validation windows on one corridor",
                                   "Approximate confidence intervals from five one-minute blocks per window",
                                   "Observed initial conditions and entry demand drive both test simulations",
                                   "Previously fixed boundary schedule transferred from calibration"])
        write_json(evidence, report)
        write_json(ROOT / "latest.json", {"status": status, "report": str(evidence)})
        print(f"Independent data agreement: {status}. Evidence: {evidence}", flush=True)
        return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--calibration", default="best")
    args = parser.parse_args()
    raise SystemExit(0 if run(args.calibration)["status"] == "PASS" else 2)
