"""Reconcile CP1 KPI evidence from saved results without reading traffic partitions."""
import json
import sys
from collections import Counter
from math import isclose
from pathlib import Path
from statistics import mean
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.evaluation.kpis import calibration_fit, recovery_outcome, safe_recovery, safety_envelope
from src.evaluation.ngsim_validation import kpi3_result
from src.simulation.av.assignment import assign_vehicles, scheduled_vehicle_ids

ROOT = Path("results/ngsim_i80")
ARCHIVE = Path("reports/ngsim_i80")
CP1 = Path("reports/cp1_reference_evidence")


def read(path):
    return json.loads(path.read_bytes())


def main():
    calibration = read(ROOT / "boundary_calibration/b7d2899906f5/report.json")
    runs = [calibration["best_by_fit"], *calibration["confirmations"]]
    weights = {
        "speed_distribution": .30, "flow_accuracy": .25, "headway_distribution": .20,
        "lane_change_frequency": .15, "temporal_correlation": .10,
    }
    assert [x["seed"] for x in runs] == [42, 43, 44]
    for run in runs:
        weighted = sum(run["fit_components"][name] * w for name, w in weights.items())
        assert isclose(weighted, run["fit_score"], abs_tol=1e-10)
    fit = calibration_fit(runs)
    assert fit["status"] == "PASS" and isclose(fit["value"], calibration["average_across_seeds"])

    validation = read(ROOT / "validation/faf80600fb2f/validation_report_reviewed.json")
    groups = validation["groups"]
    agreement = kpi3_result(groups)
    assert [sum(w["agreement"] is True for w in groups[key]["windows"])
            for key in ("baseline", "calibrated")] == [0, 0]
    assert agreement["status"] == "FAIL" and agreement["gain_pp"] == 0

    recovery_archive = read(ROOT / "recovery/report.json")
    groups = {"baseline": [], "av": []}
    for pair in recovery_archive["pairs"]:
        assert pair["matched"]
        for arm, event in pair["groups"].items():
            recorded = read(Path(event["telemetry"]))
            assert recorded["event"] == event
            assert recorded["trace"]
            groups[arm].append(event)
    assert all(len(events) == 9 for events in groups.values())
    recovery = safe_recovery(groups["baseline"], groups["av"])
    assert recovery["value"] == read(ARCHIVE / "kpi4_evidence.json")["value"]
    successes = {arm: sum(recovery_outcome(e) is True for e in events) for arm,events in groups.items()}

    previous = read(ROOT / "safety_audit.json")["groups"]["original_calibrated"]["runs"]
    previous_events = [e for run in previous for e in run["events"]]
    v1 = safety_envelope(previous_events, sum(run["vehicle_km"] for run in previous), complete=False)
    assert v1["value"]["events"] == 5
    receipt = read(CP1 / "run_20261125T151733378280Z/verification.json")
    case = Path(receipt["run_directory"])
    fresh = read(case / "safety_events.json")
    roster = scheduled_vehicle_ids(ET.parse(case / "routes.rou.xml").getroot())
    assignment = assign_vehicles(roster, receipt["actual"]["penetration"], receipt["actual"]["seed"])
    counts = Counter(assignment[e["vehicle"]] for e in fresh["events"])
    fresh_events = [{**e, "scenario": receipt["actual"]["id"]} for e in fresh["events"]]
    fresh_gate = safety_envelope(fresh_events, fresh["vehicle_km"], complete=False)
    assert sum(counts.values()) == fresh_gate["value"]["events"] == 10
    assert all(e["reasons"] == ["critical_ttc"] for e in fresh_events)
    assert receipt["status"] == "PASS"
    result = {
        "evidence_id": "E-CP1-KPI-001",
        "scope": "Read-only archive reconciliation; no SUMO, observed target reads, tuning or new acceptance run.",
        "status": "PASS",
        "calibration": {"mean": fit["value"], "conditions": [
            {"seed": x["seed"], "value": x["fit_score"], "components": x["fit_components"]} for x in runs]},
        "historical_agreement": agreement,
        "recovery_oracle": {**recovery["value"], "successful": successes},
        "historical_safety": {**v1["value"], "trigger_counts": Counter(
            reason for e in previous_events for reason in e["reasons"])},
        "fresh_safety": {**fresh_gate["value"], "control_event_counts": counts},
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

