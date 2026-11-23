"""Matched, bounded ablation of calibration objectives."""

from dataclasses import asdict
from pathlib import Path

import yaml

from src.calibration.alternative_engine import AlternativeConfig, AlternativeEngine
from src.calibration.alternatives import STORAGE, trial_records, verify_approved_rules
from src.calibration.analysis import analyze_profiles
from src.calibration.cost_estimator import check_cost_limits, estimate_calibration_cost, print_cost_estimate
from src.calibration.engine import study_lock
from src.common.errors import SimulationError
from src.experiments.matrix import verify_prerequisites, write_json

ABLATION_CONFIG = "configs/calibration/ablation.yaml"


def ablation_path(dataset):
    return STORAGE / f"{dataset}_ablation.json"


def run_ablation(dataset, config_file=ABLATION_CONFIG, *, confirm=False):
    verify_prerequisites()
    rules = verify_approved_rules()
    settings = yaml.safe_load(Path(config_file).read_bytes())
    standard = yaml.safe_load(Path(settings["starts_config"]).read_bytes())["groups"]["standard"]
    bounds = standard["bounds"]
    defaults = {p["name"]: p["default"] for p in yaml.safe_load(Path(bounds).read_bytes())["parameters"]}
    studies = {
        objective: [
            AlternativeEngine(AlternativeConfig(
                dataset, objective, bounds, planned["seed"], settings["trials_per_study"],
                max_wall_time_seconds=settings["study_timeout_seconds"],
                starting_points=tuple(dict(defaults, **point) for point in planned["starts"]),
            ), STORAGE)
            for planned in standard["studies"]
        ]
        for objective in ("flow_only", "multi_metric")
    }
    output = ablation_path(dataset)
    with study_lock(output.with_suffix(".lock")):
        return _execute(dataset, config_file, studies, rules, output, confirm)


def _execute(dataset, config_file, studies, rules, output, confirm):
    gate = studies["flow_only"][0].require_gate()
    count = sum(2 * e.config.budget + 1 for engines in studies.values() for e in engines)
    estimate = estimate_calibration_cost(dataset, count, sensitivity_report=gate, measure_sample=False)
    print_cost_estimate(estimate)
    ok, issues = check_cost_limits(estimate)
    if not ok and not confirm:
        raise SimulationError("Ablation estimate requires --confirm: " + "; ".join(issues))
    command = f'python -m src.cli.main evaluation ablation --dataset {dataset} --config "{Path(config_file).as_posix()}"'
    if confirm:
        command += " --confirm"
    report = {"dataset": dataset, "is_synthetic": True, "rule_sha256": rules,
              "cost_including_retries": asdict(estimate), "groups": {}, "status": "PARTIAL"}
    reference = None
    for objective, engines in studies.items():
        trials, summaries = [], []
        for engine in engines:
            engine.shared_reference_manifest = reference
            result = engine.optimize()
            summaries.append(result)
            reference = result["reference_manifest"]
            if not reference or any(previous["reference_manifest"] != reference for previous in summaries):
                raise SimulationError("Ablation studies must share the same calibration observations")
            trials.extend(trial_records(engine, command))
        comparison = analyze_profiles(trials, engines[0].bounds, gate)
        report["groups"][objective] = {
            **comparison, "studies": summaries, "attempted": len(trials),
            "status": ("COMPLETE" if all(row["stop_reason"] == "Budget exhausted" for row in summaries)
                       else "PARTIAL"),
        }
        write_json(output, report)
    if all(group["status"] == "COMPLETE" for group in report["groups"].values()):
        report["status"] = "COMPLETE"
        write_json(output, report)
    return report
