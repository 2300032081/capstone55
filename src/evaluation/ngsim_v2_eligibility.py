"""Preflight the frozen US-101 interval without importing simulator bindings."""

import csv
from datetime import datetime
from hashlib import file_digest
import json
import re
from pathlib import Path
import shutil
from xml.etree import ElementTree

import pandas as pd


START_MS = int(datetime.fromisoformat("2005-06-15T08:21:00-07:00").timestamp() * 1000)
END_MS = int(datetime.fromisoformat("2005-06-15T08:32:00-07:00").timestamp() * 1000)
COLUMNS = {"Vehicle_ID", "Local_Y", "v_Vel", "Lane_ID", "v_Class", "Global_Time"}


def read_json(path):
    return json.loads(Path(path).read_bytes())


def sha256(path):
    with Path(path).open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def check_window(source, expected_hash, intervals, start, end):
    digest = sha256(source)
    print(f"Raw source SHA-256: {digest}")
    if digest != expected_hash:
        raise ValueError("US-101 raw source hash mismatch")

    leading = start - 100
    for name, left, right in intervals:
        if left < end and leading < right:
            raise ValueError(f"US-101 window overlaps recorded access: {name}")
        print(f"Recorded interval is disjoint: {name} [{left}, {right})")

    with source.open(encoding="utf-8-sig", newline="") as stream:
        header = set(next(csv.reader(stream), []))
    if missing := COLUMNS - header:
        raise ValueError(f"US-101 source columns are missing: {sorted(missing)}")

    ticks = set()
    for chunk in pd.read_csv(source, usecols=["Global_Time"], dtype="int64", chunksize=250_000):
        stamps = chunk["Global_Time"]
        ticks.update(stamps.loc[stamps.between(leading, end, inclusive="left")].unique())
    expected = set(range(leading, end, 100))
    missing = expected - ticks
    off_grid = ticks - expected
    print(f"Timestamp-only coverage [{leading}, {end}): {len(ticks & expected)}/{len(expected)} ticks, "
          f"{len(missing)} missing, {len(off_grid)} off-grid")
    if missing or off_grid:
        raise ValueError("US-101 window lacks full 10 Hz coverage")


def recorded_intervals(ledger, results, expected_hash):
    # Protocols specify the scoring input start; the historical loader read a leading tick.
    scopes = {}
    for protocol in sorted(results.rglob("protocol.json")):
        record = read_json(protocol)
        if record["source_sha256"] != expected_hash:
            raise ValueError(f"Archived source hash differs in {protocol}")
        scopes[protocol.parent.name] = (record["start_ms"], record["end_exclusive_ms"])
        yield str(protocol), record["start_ms"] - 100, record["end_exclusive_ms"]
    for study in ("cross_site", "independent_replication"):
        match = re.search(rf"^\|{study}\|[^|]+\|\[(\d+), (\d+)\)\|", ledger, re.MULTILINE)
        if study not in scopes or match is None:
            raise ValueError(f"Missing US-101 study in the protocol archive or ledger: {study}")
        start, end = scopes[study]
        left, right = map(int, match.groups())
        if left not in (start, start - 100) or right != end:
            raise ValueError(f"US-101 ledger and protocol disagree: {study}")
        yield f"holdout ledger ({study})", min(left, start - 100), right
    access_logs = sorted(results.rglob("*access*.jsonl"))
    if not access_logs:
        raise ValueError("US-101 access log is missing")
    for path in access_logs:
        for line in path.read_text(encoding="utf-8").splitlines():
            record = json.loads(line)
            if record.get("source_sha256", expected_hash) != expected_hash:
                raise ValueError(f"Archived source hash differs in {path}")
            yield str(path), record["start_ms"], record["end_exclusive_ms"]


def check_prerequisites(results):
    original = results / "cross_site"
    model = original / "model_freeze.json"
    protocol = read_json(original / "protocol.json")
    freeze = read_json(model)
    if (sha256(model) != protocol["model_freeze_sha256"] or freeze["dataset"] != "ngsim_us101"
            or freeze["seeds"] != protocol["seeds"] or not freeze["safe_entry"]
            or freeze["required_gain_pp"] != protocol["required_gain_pp"]):
        raise ValueError("Archived US-101 model freeze does not match the scoring contract")
    for key in ("original", "revision"):
        if sha256(freeze[f"{key}_closure"]) != freeze[f"{key}_sha256"]:
            raise ValueError(f"Archived model closure hash mismatch: {key}")
    assets = Path("datasets/ngsim_i80/sumo/i80.rou.xml")
    pilot = read_json("results/ngsim_i80/pilot/report.json")
    types = {item.get("id") for item in ElementTree.parse(assets).findall("vType")}
    if sha256(assets) != pilot["assets"]["file_hashes"][assets.name] or types != {"car", "motorcycle", "truck"}:
        raise ValueError("Archived vehicle types do not match")
    if not all(shutil.which(tool) for tool in ("sumo", "netconvert")):
        raise ValueError("SUMO or netconvert executable is missing")
    print("Archived model, scoring inputs and vehicle types verified; required executables are present.")


def main():
    try:
        root = Path("datasets/ngsim_us101/raw")
        results = Path("results/ngsim_us101")
        provenance = read_json(root / "ngsim_us101_source.json")
        if provenance["dataset"] != "ngsim_us101":
            raise ValueError("Unexpected source dataset")
        ledger = Path("docs/remediation/holdout_ledger.md").read_text(encoding="utf-8-sig")
        intervals = recorded_intervals(ledger, results, provenance["sha256"])
        check_window(root / "ngsim_us101_usdot.csv", provenance["sha256"], intervals, START_MS, END_MS)
        check_prerequisites(results)
    except (OSError, ValueError, KeyError, StopIteration) as error:
        print(f"BLOCKED: {error}")
        return 1
    print("Metadata checks passed; observed speed and flow targets were not loaded.")
    # Both archived studies used the same source, and their reader decoded all CSV
    # columns in each chunk before filtering by timestamp. Their ledgers track
    # retained rows, so disjoint recorded windows do not establish an unread export.
    print("BLOCKED: the archived US-101 reader decoded the full CSV before selecting each recorded interval. "
          "The proposed interval was not selected or scored in those studies, but it cannot be certified as unread.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
