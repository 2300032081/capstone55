"""Stage implementations for the resumable experiment pipeline."""

from dataclasses import asdict
import json
from pathlib import Path
import shutil

import yaml

from src.calibration.alternative_engine import AlternativeConfig, AlternativeEngine
from src.calibration.alternatives import trial_records, verify_approved_rules
from src.calibration.analysis import analyze_profiles
from src.calibration.objectives import ACCEPTABLE_FIT_THRESHOLD
from src.calibration.sensitivity_check import CalibrationError, DEFAULT_BOUNDS, run_sensitivity, sensitivity_path
from src.common.errors import DatasetNotReadyError, SimulationError
from src.data.readiness import check_readiness
from src.data.registry import get_dataset_adapter
from src.evaluation.av_benefit import effects
from src.evaluation.flip_detector import detect_flips, frozen_variability
from src.evaluation.metrics import compute_metrics, metrics_to_dict
from src.experiments.matrix import Cell, input_hash, run_cell, write_cells, write_json
from src.network.validate_assets import validate_assets
from src.simulation.av.assignment import PENETRATION_LEVELS
from src.simulation.dataset_runner import run_dataset_scenario


def validate(context, options, work):
    result = check_readiness(context.config.id)
    return {"status": "COMPLETE" if result.is_ready() else "BLOCKED", "data": result.model_dump(mode="json")}


def prepare(context, options, work):
    cfg = context.config
    if cfg.is_synthetic:
        source = cfg.get_dataset_root() / "data/metadata.json"
        if not source.is_file():
            raise DatasetNotReadyError(f"Synthetic metadata missing: {source}")
        output = work / "metadata.json"
        shutil.copyfile(source, output)
        files = [output]
    else:
        folder = get_dataset_adapter(cfg.id).prepare(force=True)
        files = [file for file in Path(folder).rglob("*") if file.is_file()]
        if not files:
            raise DatasetNotReadyError("No processed observations were produced")
    return {"data": {"files": [str(file) for file in files]}, "artifacts": files}


def assets(context, options, work):
    validation = validate_assets(context.config.id)
    return {"status": "COMPLETE" if validation.success else "BLOCKED", "data": asdict(validation)}


class CrashObserver:
    """Fault injection restricted to the SUMO child owned by this TraCI connection."""

    def __init__(self, output, context):
        self.output = output
        self.context = context

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def after_step(self, traci):
        if traci.simulation.getTime() >= 3:
            process = traci._process
            if process is None or process.poll() is not None:
                raise SimulationError("No live SUMO child owned by the fault test")
            self.context.fire_fault("kill_sumo", stage="baseline", pid=process.pid)
            process.kill()
            process.wait(timeout=10)
            raise SimulationError("Injected SUMO crash after 3 simulated seconds")


def baseline(context, options, work):
    cfg = context.config
    crash = context.pending_fault("kill_sumo")
    manifest = run_dataset_scenario(
        cfg.id, seed=options["seed"], duration_override_seconds=options.get("duration_seconds"),
        inspector_factory=(lambda folder: CrashObserver(folder, context)) if crash else None,
    )
    if not manifest.success:
        raise SimulationError(manifest.error_message)
    trip = Path(manifest.tripinfo_file)
    metrics = compute_metrics(trip, warmup_seconds=manifest.warmup_sim_seconds,
                              simulation_duration=manifest.duration_sim_seconds,
                              network_file=cfg.get_sumo_network_path())
    manifest_path = Path(manifest.output_dir) / "manifest.json"
    return {"data": {"manifest": str(manifest_path), "metrics": metrics_to_dict(metrics)},
            "artifacts": list(Path(manifest.output_dir).glob("*"))}


def _engine(context, work, seed, options, overrides=()):
    defaults = {row["name"]: row["default"]
                for row in yaml.safe_load(Path(DEFAULT_BOUNDS).read_bytes())["parameters"]}
    starting_points = tuple(dict(defaults, **patch) for patch in overrides)
    return AlternativeEngine(AlternativeConfig(
        context.config.id, "flow_only", DEFAULT_BOUNDS, seed, options["budget"],
        max_wall_time_seconds=options["timeout_seconds"], starting_points=starting_points,
    ), work)


def sensitivity(context, options, work):
    gate_path = sensitivity_path(context.config)
    engine = _engine(context, work, 1, {"budget": 1, "timeout_seconds": 120})
    try:
        gate = engine.require_gate()
    except CalibrationError:
        if not options.get("refresh_if_stale"):
            raise
        gate = run_sensitivity(context.config.id)
        if not gate["passed"]:
            return {"status": "BLOCKED", "data": {"reason": "Sensitivity gate failed"}, "artifacts": [gate_path]}
    return {"data": {"passed": gate["passed"], "report": str(gate_path)}, "artifacts": [gate_path]}


def _trial_artifacts(engine, report, trials):
    paths = [engine.db_path, engine.access_log]
    if report["reference_manifest"]:
        paths.extend(Path(report["reference_manifest"]).parent.iterdir())
    for trial in trials:
        if trial["manifest_id"]:
            folder = Path(engine.dataset_config.output_base_dir) / trial["manifest_id"]
            paths.extend(folder.iterdir())
    return [path for path in paths if path.is_file()]


def calibration(context, options, work):
    engine = _engine(context, work, options["seed"], options, ({},))
    report = engine.optimize()
    state = "COMPLETE"
    reason = None
    if (report["stop_reason"] != "Budget exhausted" or report["best_fit_score"] is None
            or report["best_fit_score"] < ACCEPTABLE_FIT_THRESHOLD):
        state, reason = "DEGRADED", "Calibration budget ended without a verified fit"
    if context.pending_fault("non_convergence"):
        context.fire_fault("non_convergence", stage="calibration")
        state, reason = "DEGRADED", "Injected optimizer non-convergence"
    trials = trial_records(engine, context.reproduction_command)
    return {"status": state, "data": {**report, "degraded_reason": reason, "trials": trials},
            "artifacts": _trial_artifacts(engine, report, trials)}


def alternatives(context, options, work):
    verify_approved_rules()
    seeds = options["seeds"]
    if not seeds or len(set(seeds)) != len(seeds):
        raise SimulationError("Alternative searches require distinct configured seeds")
    starts = yaml.safe_load(Path("configs/calibration/alternatives.yaml").read_bytes())["groups"]["standard"]
    by_seed = {study["seed"]: study["starts"] for study in starts["studies"]}
    if set(seeds) - by_seed.keys():
        raise SimulationError("An alternative seed is missing its prespecified starting points")
    trials, artifacts, summaries = [], [], []
    reference = context.read("calibration")["reference_manifest"]
    for seed in seeds:
        engine = _engine(context, work, seed, options, by_seed[seed])
        engine.shared_reference_manifest = reference
        summary = engine.optimize()
        summaries.append(summary)
        outcomes = trial_records(engine, context.reproduction_command)
        artifacts.extend(_trial_artifacts(engine, summary, outcomes))
        trials.extend(outcomes)
        reference = reference or summary["reference_manifest"]
    comparison = analyze_profiles(trials, engine.bounds, engine.require_gate())
    if not comparison["accepted"]:
        return {"status": "BLOCKED", "data": {"reason": "No acceptable AV profiles", **comparison},
                "artifacts": artifacts}
    incomplete = any(row["stop_reason"] != "Budget exhausted" for row in summaries)
    return {"status": "DEGRADED" if incomplete else "COMPLETE",
            "data": {**comparison, "studies": summaries}, "artifacts": artifacts}


def matrix(context, options, work):
    cfg = context.config
    profiles = context.read("alternatives")["accepted"][:options["max_profiles"]]
    seeds, approaches, levels = options["seeds"], options["approaches"], options["penetrations"]
    if (not profiles or not approaches or not seeds or 0 not in levels
            or set(approaches) - {"a", "b"} or set(levels) - set(PENETRATION_LEVELS)
            or any(len(seq) != len(set(seq)) for seq in (seeds, approaches, levels))):
        raise SimulationError("Invalid matrix factors or missing accepted profiles")
    inputs = input_hash(cfg)
    rows, paths = [], []
    for row in profiles:
        selection = f"{row['calibration_id']}:{row['trial']}"
        for approach in approaches:
            for level in levels:
                for seed in seeds:
                    cell = Cell(cfg.id, selection, approach, level, seed)
                    path = work / f"{cell.id}.json"
                    rows.append(run_cell(cell, row["params"], options.get("duration_seconds"), inputs, path))
                    paths.append(path)
    table = work / "cells.csv"
    write_cells(table, rows)
    failed = sum(row["status"] != "COMPLETE" for row in rows)
    return {"status": "DEGRADED" if failed else "COMPLETE",
            "data": {"cells": [str(path) for path in paths], "failed": failed, "options": options,
                     "planned": len(rows), "calibrations": list(dict.fromkeys(row["calibration"] for row in rows))},
            "artifacts": paths + [table] + [Path(path) for row in rows for path in row.get("output_hashes", {})]}


def evaluation(context, options, work):
    matrix = context.read("av_matrix")
    rows = [json.loads(Path(path).read_bytes()) for path in matrix["cells"]]
    settings = matrix["options"]
    values = [row for row in effects(rows, matrix["calibrations"], settings["seeds"])
              if row["approach"] in settings["approaches"] and row["penetration"] in settings["penetrations"]]
    frozen = frozen_variability(context.config.id)
    baseline = json.loads(Path("docs/00_requirements/baseline_variability.json").read_bytes())
    horizon = settings.get("duration_seconds") or context.config.simulation.duration_seconds
    compatible = (horizon == baseline["simulation_duration_seconds"]
                  and context.config.simulation.warmup_seconds == baseline["warmup_seconds"])
    flips = detect_flips(values, frozen) if compatible else []
    status = "insufficient_data"
    if flips and all(row["complete"] for row in flips):
        status = "flip" if any(row["flips"] for row in flips) else "no_flip"
    evidence = {"benefits": values, "flip_status": status, "flip_comparisons": flips,
                "reason": None if compatible else "Smoke horizon differs from the frozen baseline horizon"}
    path = work / "flip_report.json"
    write_json(path, evidence)
    return {"data": evidence, "artifacts": [path]}


STAGES = {"validate": validate, "prepare": prepare, "validate_assets": assets,
          "baseline": baseline, "sensitivity": sensitivity, "calibration": calibration,
          "alternatives": alternatives, "av_matrix": matrix, "evaluation": evaluation}
