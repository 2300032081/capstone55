"""Reproduce the ROBO-28 CP1 mixed-autonomy reference from frozen calibration assets."""
import hashlib
import json
import platform
import sys
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from xml.etree import ElementTree as ET

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

import src.evaluation.ngsim_av_stability as runner

EVIDENCE = Path("reports/cp1_reference_evidence")
CAL = Path("results/ngsim_i80/boundary_calibration/b7d2899906f5/report.json")
ARCHIVE = Path("results/ngsim_i80/av_stability/runs/reference_b_25_45")
SOURCE = Path("datasets/ngsim_i80/raw/ngsim_i80_source.json")
SPLIT = Path("datasets/ngsim_i80/processed/split_manifest.json")


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def trips(path):
    return {node.attrib["id"]: node.attrib for node in ET.parse(path).iter("tripinfo")}


def main():
    started = datetime.now(timezone.utc)
    clock = perf_counter()
    report = read(CAL)
    selected = report["best_by_fit"]
    source = Path(selected["output_dir"])
    archived = read(ARCHIVE / "manifest.json")
    split = read(SPLIT)
    provenance = read(SOURCE)
    assets = ("i80.sumocfg", "routes.rou.xml", "network.net.xml", "boundary.add.xml")
    routes = ET.parse(source / "routes.rou.xml")
    count = len(routes.findall("vehicle"))
    expected_av = count // 4
    checks = {
        "observed_source_digest_matches_previously_verified_replay": provenance["sha256"] == read(
            Path("reports/ngsim_i80_demo_verification.json"))["source_sha256"],
        "archive_integrity": all(digest(Path(path)) == value for path, value in archived["output_hashes"].items()),
    }
    from src.calibration.ngsim_pilot import START_MS
    checks["calibration_only"] = (not report["is_synthetic"] and split["dataset_id"] == "ngsim_i80"
                                  and START_MS + runner.DURATION * 1000 <= int(split["metadata"]["time_cutoff"]))
    if not all(checks.values()):
        raise SystemExit(f"Reference preconditions failed: {checks}")
    runner.ROOT = EVIDENCE / ("run_" + started.strftime("%Y%m%dT%H%M%S%fZ"))
    actual = runner.simulate_cell(("reference", source, "b", 25, 45))
    recorded = runner.ROOT / "runs" / actual["id"]
    completed = trips(recorded / "tripinfo.xml")
    expected = trips(ARCHIVE / "tripinfo.xml")
    checks.update({
        "expected_counts_from_frozen_demand": (count, expected_av, count - expected_av) == (2052, 513, 1539),
        "expected_assignments": (actual["vehicles_av"], actual["vehicles_human"]) == (expected_av, count - expected_av),
        "expected_step_count": actual["steps"] == 9600,
        "every_completed_trip_attribute_matches_archive": bool(expected) and completed == expected,
        "metrics_match_archived_oracle": actual["metrics"] == archived["metrics"],
        "safety_telemetry_matches_archived_oracle": read(recorded / "safety_events.json") == read(ARCHIVE / "safety_events.json"),
    })
    version = subprocess.run(["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    result = {
        "evidence_id": "E-CP1-REF-001",
        "scope": "Calibration-period reference assets; no tuning or holdout access",
        "status": "PASS" if all(checks.values()) else "FAIL", "checks": checks,
        "started_utc": started.isoformat(), "ended_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": perf_counter() - clock, "python": platform.python_version(), "platform": platform.platform(),
        "repository_commit": version, "source_sha256": provenance["sha256"], "split_sha256": digest(SPLIT),
        "calibration_report_sha256": digest(CAL), "selected_parameters": selected.get("params", selected.get("vector")),
        "calibration_asset_sha256": {name: digest(source / name) for name in assets},
        "oracle_manifest_sha256": digest(ARCHIVE / "manifest.json"),
        "oracle_trip_count": len(expected), "actual_trip_count": len(completed),
        "calibration_window_ms": [START_MS, START_MS + runner.DURATION * 1000],
        "assessed_simulation_seconds": [runner.WARMUP, runner.DURATION], "actual": actual,
        "run_directory": str(recorded),
    }
    receipt = runner.ROOT / "verification.json"
    receipt.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"receipt": str(receipt), **result}, indent=2))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())

