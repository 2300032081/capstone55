"""Check or reproduce the fixed CP1 reference from the included real-data fixture."""
import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath
import sys
from time import perf_counter
from xml.etree import ElementTree as ET

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
os.chdir(REPO)

from src import cp1_runner
from src.simulation.av.assignment import scheduled_vehicle_ids

FIXTURE = Path("fixtures/ngsim_i80")
EVIDENCE = Path("evidence")
ORACLE = EVIDENCE / "reference_oracle"
EXPECTED = (2052, 513, 1539)
ASSETS = ("network.net.xml", "boundary.add.xml", "routes.rou.xml", "i80.sumocfg")


def trip_attributes(path):
    return {row.attrib["id"]: row.attrib for row in ET.parse(path).iter("tripinfo")}


def verify_archive():
    read = cp1_runner.read_json
    receipt = read(EVIDENCE / "cp1_reference_verification.json")
    calibration = read(EVIDENCE / "calibration_report.json")
    provenance = read(EVIDENCE / "ngsim_i80_source.json")
    split = read(EVIDENCE / "split_provenance.json")
    configuration = read(EVIDENCE / "reference_configuration.json")
    oracle = read(ORACLE / "manifest.json")
    start, end = receipt["calibration_window_ms"]
    n = len(scheduled_vehicle_ids(ET.parse(FIXTURE / "routes.rou.xml").getroot()))
    expected_trips = trip_attributes(ORACLE / "tripinfo.xml")
    checks = {
        "calibration_partition": (not calibration["is_synthetic"] and split["dataset_id"] == "ngsim_i80"
                                  and start < end <= int(split["time_cutoff_ms"])),
        "source_provenance": receipt["source_sha256"] == provenance["sha256"],
        "split_provenance": receipt["split_sha256"] == split["original_split_manifest_sha256"],
        "calibration_archive": cp1_runner.file_hash(EVIDENCE / "calibration_report.json")
                               == receipt["calibration_report_sha256"],
        "fixture_hashes": all(cp1_runner.file_hash(FIXTURE / name) == receipt["calibration_asset_sha256"][name]
                              for name in ASSETS),
        "controller_configuration": all(cp1_runner.file_hash(path) == digest
                                            for path, digest in configuration["configuration_sha256"].items()),
        "oracle_integrity": (cp1_runner.file_hash(ORACLE / "manifest.json") == receipt["oracle_manifest_sha256"]
                             and all(cp1_runner.file_hash(ORACLE / PureWindowsPath(path).name) == digest
                                     for path, digest in oracle["output_hashes"].items())),
        "expected_demand_and_assignments": (n, oracle["vehicles_av"], oracle["vehicles_human"]) == EXPECTED,
        "expected_completed_trips": len(expected_trips) == receipt["oracle_trip_count"] == 1993,
        "original_reference_receipt": receipt["status"] == "PASS" and all(receipt["checks"].values()),
    }
    return checks, oracle, expected_trips


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-only", action="store_true", help="Verify packaged evidence without starting SUMO.")
    args = parser.parse_args()
    checks, oracle, expected_trips = verify_archive()
    status = "PASS" if all(checks.values()) else "FAIL"
    print(json.dumps({"scope": "archive integrity", "status": status, "checks": checks}, indent=2))
    if args.check_only or status == "FAIL":
        return int(status == "FAIL")

    tools = Path(os.environ.get("SUMO_HOME", "")) / "tools"
    if not (tools / "traci").is_dir():
        parser.error("Set SUMO_HOME to the SUMO 1.27.1 installation and put its bin directory on PATH.")
    sys.path.insert(0, str(tools))
    started = datetime.now(timezone.utc)
    clock = perf_counter()
    cp1_runner.ROOT = Path("results/cp1") / started.strftime("%Y%m%dT%H%M%S%fZ")
    actual = cp1_runner.simulate_cell(("reference", FIXTURE, "b", 25, 45))
    folder = cp1_runner.ROOT / "runs" / actual["id"]
    trips = trip_attributes(folder / "tripinfo.xml")
    live_checks = {
        "assignments": (actual["vehicles_av"], actual["vehicles_human"]) == EXPECTED[1:],
        "steps": actual["steps"] == oracle["steps"] == 9600,
        "trip_attributes": trips == expected_trips,
        "traffic_metrics": actual["metrics"] == oracle["metrics"],
        "safety_telemetry": cp1_runner.read_json(folder / "safety_events.json")
                             == cp1_runner.read_json(ORACLE / "safety_events.json"),
    }
    result = {
        "scope": "fixed CP1 mixed-autonomy reproduction",
        "status": "PASS" if all(live_checks.values()) else "FAIL",
        "checks": live_checks,
        "started_at": started.isoformat(),
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": perf_counter() - clock,
        "finished_trips": len(trips),
        "result_directory": str(folder),
        "actual": actual,
    }
    path = cp1_runner.ROOT / "verification.json"
    cp1_runner.write_json(path, result)
    print(json.dumps(result, indent=2))
    return int(result["status"] == "FAIL")


if __name__ == "__main__":
    raise SystemExit(main())
