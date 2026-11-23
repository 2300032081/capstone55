"""Generate the Prompt 15 acceptance ledger from executed tests and saved evidence."""

from collections import Counter
from datetime import datetime, timezone
from itertools import product
import json
import os
from pathlib import Path
import subprocess
import sys
from xml.etree import ElementTree as ET

from scripts.verify_frozen import main as verify_frozen
from src.calibration.analysis import MIN_DISTANCE, normalized_distance
from src.common.errors import Robo28Error, SimulationError
from src.evaluation import kpis
from src.evaluation.validation import I80, check_calibration_access, observation_confidence, original_validation, read_json
from src.experiments.matrix import file_hash, write_json


DATASETS = ("ngsim_i80", "pems", "sumo_example")
TESTS = {
    "NT1": "unconstrained_calibration",
    "NT2": "equal_fit_av_disagreement",
    "NT3": "matching_flow_bad_speed",
    "NT4": "observation_dropout",
    "NT5": "disabled_dynamics_detected",
}
TEST_OUTCOMES = {
    "NT1": "Underdetermined calibration was flagged.",
    "NT2": "Opposite AV effects produced an explicit warning.",
    "NT3": "Matching flow did not mask the speed distribution failure.",
    "NT4": "The missing interval reduced confidence and produced a warning.",
    "NT5": "SUMO telemetry exposed unsafe headway in the disabled-dynamics fixture.",
}
KPI_NAMES = {
    "KPI1": "Calibration fit", "KPI2": "Conclusion stability", "KPI3": "Independent agreement",
    "KPI4": "Safe recovery", "KPI5": "Safety-envelope violations",
}


def run_tests(root, name, file):
    xml = root / f"{name}.xml"
    xml.unlink(missing_ok=True)
    run = subprocess.run([sys.executable, "-m", "pytest", file, "-q", "-rs", f"--junitxml={xml}"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    log = root / f"{name}.log"
    log.write_text(run.stdout + run.stderr, encoding="utf-8")
    cases = ET.parse(xml).getroot().findall(".//testcase") if xml.exists() else []
    statuses = {}
    for case in cases:
        statuses[case.get("name")] = ("FAIL" if case.find("failure") is not None or case.find("error") is not None
                                      else "BLOCKED" if case.find("skipped") is not None else "PASS")
    return run.returncode, statuses, [log, *([xml] if xml.exists() else [])]


def attach(result, *paths):
    return {**result, "evidence": [str(path) for path in paths]}


def unavailable_kpis():
    return {
        "KPI1": kpis.finding("BLOCKED", detail="No confirmed multi-seed training fit for this dataset."),
        "KPI2": kpis.conclusion_stability({}),
        "KPI3": kpis.finding("BLOCKED", detail="No eligible held-out agreement result for this dataset."),
        "KPI4": kpis.safe_recovery([], []),
        "KPI5": kpis.safety_envelope([], None, complete=False),
    }


def empirical_i80(scores, folder):
    validation_path, validated, audit = original_validation()
    audit_path = folder / "leakage_audit.json"
    write_json(audit_path, audit)
    closure = read_json(I80 / "calibration_closure.json")
    training_path = Path(closure["calibration_report"])
    training = read_json(training_path)
    runs = [training["best_by_fit"], *training["confirmations"]]
    if training["observation"]["partition"] != "calibration" or any(
        run["parameters"] != closure["parameters"] or run.get("is_synthetic") for run in runs
    ):
        raise SimulationError("The archived training scores do not belong to the closed empirical profile")
    scores["KPI1"] = attach(kpis.calibration_fit(runs), training_path)
    scores["KPI3"] = attach(kpis.independent_agreement(validated["groups"]), validation_path, audit_path)
    if scores["KPI3"]["value"] != validated["kpi3"]:
        raise SimulationError("Recomputed agreement differs from the archived I-80 decision")
    score_context = {"training_seeds": [row["seed"] for row in runs],
                     "training_components": [row["fit_components"] for row in runs],
                     "observation_confidence": observation_confidence(validated["observed_intervals"])}
    transfer = Path("results/ngsim_us101/cross_site/report.json")
    if transfer.is_file():
        report = read_json(transfer)
        if report["protocol"]["dataset"] == "ngsim_us101" and not report["is_synthetic"]:
            score_context["us101_supporting_transfer"] = {**report["cross_site_agreement"], "evidence": str(transfer)}
    replication = transfer.parent.parent / "independent_replication/report.json"
    if replication.is_file():
        report = read_json(replication)
        if report["protocol"]["dataset"] == "ngsim_us101" and not report["is_synthetic"]:
            score_context["us101_replication"] = {**report["cross_site_agreement"], "evidence": str(replication)}
    return audit_path, score_context


def synthetic_evidence(scores):
    fit_path = Path("results/calibration/synthetic_local_fit_confirmation.json")
    if fit_path.is_file():
        source = read_json(fit_path)
        if source["synthetic"]:
            runs = [{"fit_score": run["fit"], "seed": run["seed"], "status": "COMPLETE"}
                    for run in source["runs"] if run["params"] == source["confirmed_params"]]
            scores["KPI1"] = attach(kpis.calibration_fit(runs), fit_path)
    flip_path = Path("results/sumo_example/explorer/flip_report.json")
    if flip_path.is_file():
        source = read_json(flip_path)
        if source["dataset"] == "sumo_example" and source["is_synthetic"]:
            scores["KPI2"] = attach(kpis.conclusion_stability({
                name: row["full_rubric_score"] for name, row in source["stability"].items()
            }), flip_path)
    scores["KPI3"] = kpis.finding("BLOCKED", detail="The synthetic dataset has no empirical holdout.")


def save_report(folder, dataset, rows, context):
    for identifier, title in KPI_NAMES.items():
        path = folder / f"{identifier.lower()}_evidence.json"
        evidence = rows[identifier]
        write_json(path, {"dataset": dataset, "title": title, **evidence,
                          "source_hashes": {item: file_hash(item) for item in evidence["evidence"] if Path(item).is_file()}})
        rows[identifier] = {**evidence, "evidence": [str(path), *evidence["evidence"]]}
    counts = Counter(row["status"] for row in rows.values())
    status = next((state for state in ("FAIL", "BLOCKED", "NOT RUN") if counts[state]), "PASS")
    report = {"dataset": dataset, "scope": "SYNTHETIC" if dataset == "sumo_example" else "EMPIRICAL",
              "status": status, "generated_at": datetime.now(timezone.utc).isoformat(), "counts": {
                  state: counts[state] for state in ("PASS", "FAIL", "BLOCKED", "NOT RUN")},
              "findings": rows, "context": context}
    write_json(folder / "acceptance_report.json", report)
    lines = [f"# Acceptance report for {dataset}", "", f"**{report['scope']} — {status}**", "",
             "| Check | Status | Result | Evidence |", "| --- | --- | --- | --- |"]
    for key, row in rows.items():
        evidence = ", ".join(f"[{Path(path).name}]({Path(os.path.relpath(path, folder)).as_posix()})"
                             for path in row["evidence"])
        value = row["value"]
        if isinstance(value, (int, float)):
            value = f"{value:.2f}"
        elif value is not None:
            value = json.dumps(value, ensure_ascii=False)
        if value is not None and row["detail"]:
            value = f"{value}. {row['detail']}"
        lines.append(f"| {key} | {row['status']} | {value if value is not None else row['detail']} | {evidence} |")
    if "us101_supporting_transfer" in context:
        transfer = context["us101_supporting_transfer"]
        link = Path(os.path.relpath(transfer["evidence"], folder)).as_posix()
        lines.extend(["", f"The separate [US‑101 transfer study]({link}) recorded {transfer['status']} "
                      f"with {transfer['calibrated_percent']:g}% agreement. The frozen empirical KPI3 finding above "
                      "applies to the original I‑80 holdout."])
    if "us101_replication" in context:
        replication = context["us101_replication"]
        link = Path(os.path.relpath(replication["evidence"], folder)).as_posix()
        lines.extend(["", f"The [separate US-101 replication]({link}) recorded {replication['status']} "
                      f"with a gain of {replication['gain_pp']:g} percentage points."])
    if "followup_diagnostics" in context:
        lines.extend(["", "## Follow-up diagnostics", ""])
        for item in context["followup_diagnostics"]:
            link = Path(os.path.relpath(item["evidence"], folder)).as_posix()
            lines.append(f"- [{item['title']}]({link})")
    (folder / "acceptance_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


def i80_supplemental_evidence(scores, context):
    diversity = kpis.finding("BLOCKED", detail="Two distinct alternatives with confirmed multi-seed fits are required.")
    diversity_path = I80.parent / "empirical_alternatives/report.json"
    if diversity_path.is_file():
        report = read_json(diversity_path)
        closure = read_json(I80 / "calibration_closure.json")
        check_calibration_access([report["observation"]], closure["start_ms"], closure["split_sha256"])
        if report["dataset"] != "ngsim_i80" or report["is_synthetic"]:
            raise SimulationError("Evidence is outside the empirical I-80 diversity scope")
        plan = read_json(report["plan"])
        reference_path = Path(closure["calibration_report"])
        if file_hash(reference_path) != plan["source_sha256"] or plan["split_sha256"] != closure["split_sha256"]:
            raise SimulationError("Alternative profiles were compared against a different reference or split")
        reference = read_json(reference_path)["best_by_fit"]["vector"]
        chosen = report["selection"]["accepted"]
        distinct = [profile for profile in chosen if profile["trial"] != "reference"
                    and normalized_distance(profile["params"], reference, plan["bounds"]) >= MIN_DISTANCE]
        status = "PASS" if report["selection"]["target_met"] and len(distinct) >= 2 else "FAIL"
        diversity = attach(kpis.finding(status, len(distinct),
                                        "Number of confirmed, sufficiently distinct alternatives."), diversity_path)
    safety_path = I80.parent / "safety_audit.json"
    if safety_path.is_file():
        report = read_json(safety_path)
        if report["dataset"] != "ngsim_i80" or report["is_synthetic"]:
            raise SimulationError("Evidence is outside the empirical I-80 safety scope")
        stats = report["groups"]["original_calibrated"]
        for run in stats["runs"]:
            if file_hash(run["fcd"]) != run["fcd_sha256"]:
                raise SimulationError("An archived safety trajectory changed")
        scores["KPI5"] = attach(kpis.safety_envelope(
            [event for run in stats["runs"] for event in run["events"]],
            sum(run["vehicle_km"] for run in stats["runs"]), complete=False), safety_path)
        scores["KPI5"]["detail"] = report["limitation"]
        context["i80_safety_scope"] = report["scope"]
    diagnostics = {
        "Calibration-only speed-limit ramp screen": I80.parent / "braking_revision/report.json",
        "Calibration-only wider lane-change gap screen": I80.parent / "braking_revision/merge_screen/report.json",
        "Calibration-only longer following headway screen": I80.parent / "braking_revision/headway_screen/report.json",
        "Calibration-only lane coordinate and braking comparison": I80.parent / "braking_revision/geometry_screen/report.json",
        "Calibration-only Intelligent Driver Model comparison": I80.parent / "braking_revision/idm_screen/report.json",
        "Calibration-only approach speed condition": I80.parent / "braking_revision/entry_screen/report.json",
        "Stability sensitivity to the matched seed subset": I80.parent / "av_stability/failure_diagnostics.json",
        "Stability variance contribution by metric": I80.parent / "av_stability/variance_by_metric.json",
    }
    available = [{"title": name, "evidence": str(path)} for name, path in diagnostics.items() if path.is_file()]
    if available:
        context["followup_diagnostics"] = available
    scores["KPI2"]["detail"] = "The full empirical AV matrix and matching safety-rate variability are required."
    stability_path = I80.parent / "av_stability/report.json"
    if stability_path.is_file():
        matrix = read_json(stability_path)
        if matrix["dataset"] != "ngsim_i80" or matrix["is_synthetic"]:
            raise SimulationError("Stability evidence is outside the empirical I-80 scope")
        plan = read_json(matrix["protocol"])
        baseline = read_json(matrix["baseline"])
        if baseline["n_seeds"] < 10 or baseline["protocol_sha256"] != file_hash(matrix["protocol"]):
            raise SimulationError("Empirical stability baseline differs from the recorded protocol")
        expected = set(product(plan["profiles"], ("a", "b"), plan["levels"], plan["matrix_seeds"]))
        completed = [(row["calibration"], row["approach"], row["penetration"], row["seed"])
                     for row in matrix["runs"] if row["status"] == "COMPLETE"]
        if len(completed) != len(expected) or set(completed) != expected:
            raise SimulationError("The completed empirical cells do not match the recorded matrix")
        result = kpis.conclusion_stability({name: item["full_rubric_score"] for name, item in matrix["scores"].items()})
        if result != matrix["result"]:
            raise SimulationError("The saved stability decision differs from its rubric scores")
        scores["KPI2"] = attach(result, stability_path, matrix["baseline"], matrix["protocol"])
    recovery = Path("results/sumo_example/pipeline/faults/kill_sumo/report.json")
    if recovery.is_file():
        scores["KPI4"]["evidence"].append(str(recovery))
    scores["KPI4"]["detail"] = "Process restart evidence exists. Matched 0% and AV vehicle-level fault responses with ten seconds of safety telemetry are required."
    recovery_path = I80.parent / "recovery/report.json"
    if recovery_path.is_file():
        report = read_json(recovery_path)
        if report["dataset"] != "ngsim_i80" or report["is_synthetic"]:
            raise SimulationError("Recovery evidence is outside the empirical I-80 scope")
        plan = read_json(report["protocol"])
        expected = set(product(plan["faults"], plan["seeds"]))
        recorded = [(pair["fault"], pair["seed"]) for pair in report["pairs"]]
        if set(recorded) != expected or len(recorded) != len(expected):
            raise SimulationError("The executed fault cases differ from the recorded protocol")
        if report["pairs"] and all(pair["matched"] for pair in report["pairs"]):
            groups = [[pair["groups"][group] for pair in report["pairs"]] for group in ("baseline", "av")]
            for baseline_event, av_event in zip(*groups):
                if baseline_event["initial_state"] != av_event["initial_state"]:
                    raise SimulationError("Fault responses lack a matched pre-fault state")
                if baseline_event["penetration"] != 0 or av_event["penetration"] != plan["av_percent"]:
                    raise SimulationError("Fault responses differ from the planned AV levels")
                for event in (baseline_event, av_event):
                    if event != read_json(event["telemetry"])["event"]:
                        raise SimulationError("A saved fault response disagrees with its telemetry")
            result = kpis.safe_recovery(*groups)
            if result != report["result"]:
                raise SimulationError("The saved recovery decision differs from its fault outcomes")
        else:
            result = report["result"]
        scores["KPI4"] = attach(result, recovery_path, report["protocol"])
        scores["KPI4"]["detail"] = "Paired simulated fault responses on real I-80 traffic demand at 0% and 25% AV."
    return diversity


def run(dataset):
    if dataset not in DATASETS:
        raise ValueError(f"Unsupported acceptance dataset: {dataset}")
    if verify_frozen() != 0:
        raise SimulationError("Frozen definitions failed verification")
    folder = Path("reports") / dataset
    folder.mkdir(parents=True, exist_ok=True)
    scores = unavailable_kpis()
    code, leakage_tests, leakage_artifacts = run_tests(folder, "leakage", "tests/negative/test_leakage.py")
    leakage = kpis.finding("PASS" if code == 0 and len(leakage_tests) == 3 and set(leakage_tests.values()) == {"PASS"}
                           else "FAIL", detail="Instrumented readers rejected forbidden parquet access.",
                           evidence=leakage_artifacts)
    context = {}
    if dataset == "ngsim_i80" and leakage["status"] == "PASS":
        try:
            audit, context = empirical_i80(scores, folder)
        except FileNotFoundError as error:
            leakage = kpis.finding("BLOCKED", detail=f"Archived empirical evidence unavailable: {error.filename}",
                                   evidence=leakage_artifacts)
        except (Robo28Error, ValueError, KeyError) as error:
            leakage = kpis.finding("FAIL", detail=str(error), evidence=leakage_artifacts)
            scores = unavailable_kpis()
        else:
            leakage["evidence"].append(str(audit))
    elif dataset == "sumo_example" and leakage["status"] == "PASS":
        synthetic_evidence(scores)
    tests = {label: kpis.finding("NOT RUN") for label in TESTS}
    if leakage["status"] != "FAIL":
        _, statuses, evidence = run_tests(folder, "negative_tests", "tests/negative/test_acceptance_negatives.py")
        for label, name in TESTS.items():
            status = statuses.get(f"test_{label.lower()}_{name}", "NOT RUN")
            tests[label] = kpis.finding(status, detail=TEST_OUTCOMES[label] if status == "PASS" else "",
                                       evidence=evidence)
    test_states = {entry["status"] for entry in tests.values()}
    ac4 = next((state for state in ("FAIL", "BLOCKED", "NOT RUN") if state in test_states), "PASS")
    if dataset == "sumo_example":
        scores["KPI1"]["detail"] += " Synthetic pipeline evidence."
    diversity = (i80_supplemental_evidence(scores, context) if dataset == "ngsim_i80" and leakage["status"] == "PASS"
                 else kpis.finding("BLOCKED", detail="Two alternatives with distinct parameter vectors and multi-seed KPI1 "
                                                     "confirmation on the selected dataset are required."))
    criteria = {
        "AC1": {**scores["KPI1"]},
        "AC2": diversity,
        "AC3": {**scores["KPI3"]},
        "AC4": kpis.finding(ac4, detail="All five scripted negative tests must pass.",
                            evidence=next(iter(tests.values()))["evidence"]),
    }
    return save_report(folder, dataset, {**criteria, **scores, **tests, "Leakage": leakage}, context)
