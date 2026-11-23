"""Verify archived independent validation without reopening held-out trajectories."""

from datetime import datetime
import json
from pathlib import Path

from src.common.errors import SimulationError
from src.experiments.matrix import file_hash


I80 = Path("results/ngsim_i80/validation")


def read_json(path):
    return json.loads(Path(path).read_bytes())


def access_events(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def observation_confidence(windows):
    missing = [{"window": row["window"], "metric": metric} for row in windows
               for metric, interval in row["ci95"].items() if interval is None]
    return {"status": "REDUCED" if missing or not windows else "COMPLETE",
            "warnings": ([f"Window {row['window']} has no interval for {row['metric']}." for row in missing]
                         if windows else ["No observation windows are available."])}


def check_calibration_access(records, cutoff, split_hash=None):
    """Fail closed when calibration provenance is absent or crosses the holdout."""
    if not records or any(
        row.get("partition") != "calibration"
        or not isinstance(row.get("start_ms"), int)
        or not isinstance(row.get("end_exclusive_ms"), int)
        or not row["start_ms"] < row["end_exclusive_ms"] <= cutoff
        or (split_hash is not None and row.get("split_sha256") != split_hash)
        for row in records
    ):
        raise SimulationError("Calibration access log is missing or contains a holdout read")


def audit_i80(closure_path=I80 / "calibration_closure.json"):
    closure = read_json(closure_path)
    if not closure.get("calibration_closed"):
        raise SimulationError("The I-80 calibration was never closed")
    calibration_path = Path(closure["calibration_report"])
    if file_hash(calibration_path) != closure["calibration_report_sha256"]:
        raise SimulationError("The closed calibration report has changed")
    calibration = read_json(calibration_path)
    parquet = Path(calibration["observation"]["processed_source"])
    manifest = parquet.with_name("split_manifest.json")
    if file_hash(parquet) != closure["processed_sha256"] or file_hash(manifest) != closure["split_sha256"]:
        raise SimulationError("The processed observations or frozen split have changed")
    cutoff = int(read_json(manifest)["metadata"]["time_cutoff"])
    if cutoff != closure["start_ms"] or not closure["calibration_access_audit"]:
        raise SimulationError("The calibration closure disagrees with the frozen split")
    logs = []
    for row in closure["calibration_access_audit"]:
        path = Path(row["path"])
        events = access_events(path)
        if len(events) != row["records"] or file_hash(path) != row["sha256"]:
            raise SimulationError(f"Calibration log changed: {path}")
        check_calibration_access(events, cutoff, closure["split_sha256"])
        logs.append({"path": str(path), "records": len(events), "sha256": row["sha256"]})
    heldout = closure_path.with_name("heldout_access.jsonl")
    events = access_events(heldout)
    requests = {
        (row["caller"], row["what"], row["start_ms"], row["end_exclusive_ms"])
        for row in events if row.get("state") == "requested"
    }
    closed_by = max(datetime.fromisoformat(row["time"]) for row in calibration["confirmations"])
    closure_hash = file_hash(closure_path)
    if not any(row.get("state") == "read" for row in events) or any(
        row.get("partition") != "validation"
        or row.get("closure_sha256") != closure_hash
        or row.get("start_ms") != cutoff
        or row.get("end_exclusive_ms") != closure["end_exclusive_ms"]
        or datetime.fromisoformat(row["time"]) < closed_by
        or (row["caller"], row["what"], row["start_ms"], row["end_exclusive_ms"]) not in requests
        for row in events
    ):
        raise SimulationError("Held-out access log disagrees with the saved calibration closure")
    revision_root = I80.parent / "transfer_revision"
    for pointer in sorted(revision_root.glob("latest*.json")):
        folder = Path(read_json(pointer)["report"]).parent
        revision_path = folder / "revision_closure.json"
        revision = read_json(revision_path)
        path = folder / "observation_access.jsonl"
        events_revision = access_events(path)
        training = [row for row in events_revision if row.get("partition") == "calibration"]
        validation = [row for row in events_revision if row.get("partition") == "validation"]
        check_calibration_access(training, cutoff)
        if (revision["previous_closure_sha256"] != closure_hash
                or revision["split_sha256"] != closure["split_sha256"]
                or len(training) + len(validation) != len(events_revision)
                or not any(row.get("state") == "read" for row in validation)
                or any(row["start_ms"] < cutoff or not row["entry_only"]
                       for row in validation)):
            raise SimulationError(f"Unexpected transfer revision access: {path}")
        logs.append({"path": str(path), "records": len(training), "sha256": file_hash(path)})
    alternative_log = I80.parent / "empirical_alternatives/observation_access.jsonl"
    if alternative_log.is_file():
        alternatives = access_events(alternative_log)
        check_calibration_access(alternatives, cutoff, closure["split_sha256"])
        logs.append({"path": str(alternative_log), "records": len(alternatives), "sha256": file_hash(alternative_log)})
    screen_root = I80.parent / "braking_revision"
    for screen in (screen_root, screen_root / "merge_screen", screen_root / "headway_screen", screen_root / "geometry_screen", screen_root / "idm_screen", screen_root / "entry_screen"):
        if not (screen / "report.json").is_file():
            continue
        plan = read_json(screen / "protocol.json")
        path = screen / "observation_access.jsonl"
        screening = access_events(path)
        check_calibration_access(screening, cutoff)
        completed = {row["start_ms"] for row in screening if row.get("state") == "read"}
        if (completed != set(plan["starts_ms"]) or plan["split_sha256"] != closure["split_sha256"]
                or plan["source_sha256"] != closure["processed_sha256"]):
            raise SimulationError("The braking revision access disagrees with its calibration-only protocol")
        logs.append({"path": str(path), "records": len(screening), "sha256": file_hash(path)})
    return {"status": "PASS", "cutoff_ms": cutoff, "calibration_logs": logs,
            "heldout_access": str(heldout), "heldout_access_records": len(events)}


def original_validation():
    """Return official I-80 evidence after verifying the partition guard."""
    audit = audit_i80()
    pointer = read_json(I80 / "latest.json")
    report_path = Path(pointer["report"])
    report = read_json(report_path)
    closure = read_json(I80 / "calibration_closure.json")
    if (report["dataset"] != "ngsim_i80" or report["is_synthetic"]
            or report["status"] != pointer["status"] or report["status"] != report["kpi3"]["status"]
            or report["start_ms"] != audit["cutoff_ms"] or report["end_exclusive_ms"] != closure["end_exclusive_ms"]
            or report["seeds"] != closure["seeds"]):
        raise SimulationError("The I-80 validation report does not match the closed run")
    return report_path, report, audit
