"""Run and report bounded, sensitivity-gated alternative calibration studies."""

from collections import Counter
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import subprocess

import optuna
import yaml

from src.calibration.analysis import MIN_DISTANCE, analyze_profiles, normalized_distance, objective_direction_probe
from src.calibration.alternative_engine import AlternativeConfig, AlternativeEngine, alternative_gate_path
from src.calibration.cost_estimator import check_cost_limits, estimate_calibration_cost, print_cost_estimate
from src.calibration.engine import study_lock
from src.calibration.objectives import ACCEPTABLE_FIT_THRESHOLD
from src.calibration.sensitivity_check import CalibrationError, require_supported_dataset

STORAGE = Path("results/calibration")
RULES = Path("docs/calibration/alternative_rules.md")
TAG = "diversity-rule-frozen-v1"


def verify_approved_rules():
    frozen = subprocess.run(["git", "show", f"{TAG}:{RULES.as_posix()}"],
                            capture_output=True, check=False)
    manifest = json.loads(Path("docs/00_requirements/FROZEN_HASHES.json").read_bytes())
    content = RULES.read_bytes()
    digest = hashlib.sha256(content).hexdigest()
    if frozen.returncode or content != frozen.stdout or digest != manifest["hashes"].get(
        "../calibration/alternative_rules.md"
    ):
        raise CalibrationError("Prompt 9 rules must match the approved tag and frozen hash")
    return digest


def report_path(dataset):
    return STORAGE / f"{dataset}_alternatives.json"


def trial_records(engine, command):
    study = optuna.load_study(study_name=engine.calibration_id, storage=engine.storage_url)
    records = []
    for trial in study.trials:
        evaluation = trial.user_attrs.get("evaluation", {})
        records.append({
            "calibration_id": engine.calibration_id, "trial": trial.number, "status": trial.state.name,
            "params": trial.params, "objective": trial.value, "fit_score": evaluation.get("fit_score"),
            "metrics": evaluation.get("metrics"), "manifest_id": evaluation.get("manifest_id"),
            "simulation_seed": trial.user_attrs.get("sim_seed"), "attempts": trial.user_attrs.get("attempts", []),
            "reference_manifest": study.user_attrs.get("reference_manifest"), "command": command,
        })
    return records


def run_alternatives(dataset, config_file, *, confirm=False):
    require_supported_dataset(dataset)
    STORAGE.mkdir(parents=True, exist_ok=True)
    with study_lock(report_path(dataset).with_suffix(".lock")):
        return _run_locked(dataset, config_file, confirm)


def _run_locked(dataset, config_file, confirm):
    digest = verify_approved_rules()
    config_path = Path(config_file)
    settings = yaml.safe_load(config_path.read_bytes())
    groups = settings["groups"]
    if set(groups) != {"standard", "nt1", "pilot"}:
        raise CalibrationError("Configure standard, nt1, and pilot study groups")
    report = {"dataset": dataset, "is_synthetic": True, "rule_sha256": digest, "groups": {},
              "status": "PARTIAL", "config_sha256": hashlib.sha256(config_path.read_bytes()).hexdigest()}
    plan = {}
    for name, group in groups.items():
        bounds_path = Path(group["bounds"])
        bounds = yaml.safe_load(bounds_path.read_bytes())
        if (name == "nt1") != (bounds.get("experiment_type") == "NT1"):
            raise CalibrationError("Use the NT1 bounds only for the NT1 group")
        defaults = {p["name"]: p["default"] for p in bounds["parameters"]}
        truth = dict(defaults, **group["truth"]) if name == "pilot" else None
        engines = [
            AlternativeEngine(AlternativeConfig(
                dataset, settings["objective"], str(bounds_path), study["seed"], study["budget"],
                max_wall_time_seconds=settings["study_timeout_seconds"],
                starting_points=tuple(dict(defaults, **point) for point in study["starts"]),
                synthetic_reference=truth,
            ), STORAGE)
            for study in group["studies"]
        ]
        if not engines or len({engine.config.seed for engine in engines}) != len(engines):
            raise CalibrationError("Each group needs at least one study and distinct study seeds")
        if truth is not None and any(truth in engine.config.starting_points for engine in engines):
            raise CalibrationError("The pilot truth cannot be a starting point")
        engine = engines[0]
        try:
            gate = engine.require_gate()
        except CalibrationError as error:
            if name != "nt1":
                raise
            gate_file = alternative_gate_path(engine.dataset_config, engine.config.bounds_file)
            report["groups"][name] = {"status": "BLOCKED", "attempted": 0, "reason": str(error),
                                      "gate_evidence": str(gate_file), "underdetermined": None}
            continue
        plan[name] = (engines, gate, truth)

    first_gate = plan["standard"][1]
    evaluations = sum(2 * e.config.budget + 1 for engines, _, _ in plan.values() for e in engines)
    probe = groups["standard"]["objective_probe"]
    evaluations += len(probe["values"])
    estimate = estimate_calibration_cost(dataset, evaluations, sensitivity_report=first_gate, measure_sample=False)
    print_cost_estimate(estimate)
    within_limits, issues = check_cost_limits(estimate)
    if not within_limits and not confirm:
        raise CalibrationError("Use --confirm for this estimate: " + "; ".join(issues))
    report["cost_estimate_including_retries"] = asdict(estimate)
    command = (f'python -m src.cli.main calibration alternatives --dataset {dataset} '
               f'--config "{config_path.as_posix()}"' + (" --confirm" if confirm else ""))
    output = report_path(dataset)
    for name, (engines, gate, truth) in plan.items():
        candidates, studies = [], []
        for engine in engines:
            if studies:
                engine.shared_reference_manifest = studies[0]["reference_manifest"]
            studies.append(engine.optimize())
            candidates.extend(trial_records(engine, command))
        if len({study["reference_manifest"] for study in studies}) != 1:
            raise CalibrationError(f"Studies in {name} used different reference manifests")
        bounds = engines[0].bounds
        analysis = analyze_profiles(candidates, bounds, gate, nt1=name == "nt1")
        complete = all(study["stop_reason"] == "Budget exhausted" for study in studies)
        analysis.update(studies=studies, attempted=len(candidates), bounds=bounds,
                        status="COMPLETE" if complete else "PARTIAL")
        if name == "standard":
            baseline = {p["name"]: p["default"] for p in yaml.safe_load(Path(engines[0].config.bounds_file).read_bytes())["parameters"]}
            analysis["objective_probe"] = objective_direction_probe(
                engines[0], studies[0]["reference_manifest"], baseline, **probe,
            )
            if analysis["objective_probe"]["objective_span"] is None:
                analysis["status"] = "PARTIAL"
        if truth is not None:
            complete = [row for row in candidates if row["status"] == "COMPLETE"]
            best = min(complete, key=lambda row: row["objective"], default=None)
            distance = normalized_distance(truth, best["params"], bounds) if best else None
            analysis["synthetic_recovery"] = {
                "truth": truth, "best_by_objective": best, "distance_to_truth": distance,
                "recovered": best is not None and best["fit_score"] >= ACCEPTABLE_FIT_THRESHOLD
                and distance < MIN_DISTANCE,
            }
        report["groups"][name] = analysis
        if len(report["groups"]) == len(groups) and all(g["status"] == "COMPLETE" for g in report["groups"].values()):
            report["status"] = "COMPLETE"
        temp = output.with_suffix(".tmp")
        temp.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        temp.replace(output)
    return report


def print_parameter_report(report):
    print(f"{report['dataset']} SYNTHETIC ({report['status']})")
    for name, group in report["groups"].items():
        if group["status"] == "BLOCKED":
            print(f"{name}: BLOCKED - {group['reason']}")
            continue
        print(f"{name}: {len(group['accepted'])} selected / {group['attempted']} attempted")
        for pair in group["pairwise"]:
            print(f"  {pair['a']} vs {pair['b']}: distance {pair['distance']:.3f}, fit gap {pair['fit_gap']:.2f}")
        for reason, count in sorted(Counter(row["reason"] for row in group["rejected"]).items()):
            print(f"  {reason}: {count}")
        if name == "nt1":
            print(f"  Underdetermined: {group['underdetermined']}")
        if "synthetic_recovery" in group:
            print(f"  Recovered hidden parameters: {group['synthetic_recovery']['recovered']}")
