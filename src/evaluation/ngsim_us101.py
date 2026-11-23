"""Evaluate closed I-80 settings on an independent NGSIM US-101 segment."""

from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
from xml.etree import ElementTree as ET

import numpy as np
import pandas as pd

from src.calibration.engine import study_lock
from src.calibration.ngsim_pilot import TYPES, _read_fcd, _xml
from src.common.errors import SimulationError
from src.evaluation import ngsim_validation as scoring
from src.evaluation.ngsim_transfer import BLOCK, ENTRY_LIMIT_M, entry_conditions
from src.experiments.matrix import file_hash, verify_prerequisites, write_json
from src.simulation.output_validation import validate_simulation_outputs
from src.simulation.runner import run_sumo


DATASET = "ngsim_us101"
ROOT = Path("results/ngsim_us101/cross_site")
RAW = Path("datasets/ngsim_us101/raw")
START_MS = int(datetime.fromisoformat("2005-06-15T08:08:00-07:00").timestamp() * 1000)
REPLICATION_START_MS = int(datetime.fromisoformat("2005-06-15T07:51:00-07:00").timestamp() * 1000)
REPLICATION_ROOT = ROOT.parent / "independent_replication"
DURATION = scoring.VALIDATION_DURATION
UPSTREAM, DOWNSTREAM = 250, 500
GEOMETRY = {"sample_range": (300, 490), "station": 350}
LANES = 6
FEET_TO_METERS = 0.3048
EDGE = "us101"
TYPE_SOURCE = Path("datasets/ngsim_i80/sumo/i80.rou.xml")


def read_observations(source, start_ms=START_MS):
    columns = {"Vehicle_ID": "id", "Local_Y": "position", "v_Vel": "speed", "Lane_ID": "lane",
               "v_Class": "v_Class", "Global_Time": "Global_Time"}
    end = start_ms + DURATION * 1000
    chunks = []
    for chunk in pd.read_csv(source, chunksize=250_000):
        selected = chunk[chunk["Global_Time"].between(start_ms - 100, end, inclusive="left")]
        if not selected.empty:
            chunks.append(selected)
    if not chunks:
        raise SimulationError("The US-101 source does not cover the preselected episode")
    selected = pd.concat(chunks, ignore_index=True)
    unique = selected.drop_duplicates()
    tracks = unique[list(columns)].rename(columns=columns).copy()
    ticks = np.sort(tracks["Global_Time"].unique())
    if not np.array_equal(ticks, np.arange(start_ms - 100, end, 100)):
        raise SimulationError("The US-101 episode lacks continuous 10 Hz coverage")
    if tracks.duplicated(["id", "Global_Time"]).any():
        raise SimulationError("The US-101 episode contains duplicate vehicle timestamps")
    tracks["tick"] = ((tracks["Global_Time"] - start_ms) // 100).astype("int32")
    tracks[["position", "speed"]] *= FEET_TO_METERS
    return tracks, len(selected) - len(unique)


def boundary_inputs(tracks, closure):
    # Give the simulator only the initial state and records around the entry plane.
    initial = tracks.loc[tracks["tick"].eq(0) & tracks["position"].between(UPSTREAM, DOWNSTREAM, inclusive="left")]
    entry = tracks.loc[tracks["position"].between(UPSTREAM - ENTRY_LIMIT_M, UPSTREAM + ENTRY_LIMIT_M)]
    ordered = entry.sort_values(["id", "tick"], kind="stable")
    previous = ordered.groupby("id")[["position", "tick"]].shift()
    arrivals = ordered.loc[
        ordered["tick"].gt(0) & ordered["tick"].eq(previous["tick"] + 1)
        & previous["position"].lt(UPSTREAM) & ordered["position"].ge(UPSTREAM)
    ].copy()
    arrivals["position"] = UPSTREAM
    demand = pd.concat([initial, arrivals]).sort_values(["tick", "id"], kind="stable")
    demand = demand.loc[demand["lane"].between(1, LANES)].drop_duplicates("id")
    if demand.empty or not set(demand["v_Class"]).issubset(TYPES):
        raise SimulationError("US-101 boundary demand is empty or contains an unsupported vehicle class")
    entry = entry.loc[entry["tick"].ge(0)].assign(position=lambda frame: frame["position"] - UPSTREAM)
    speeds, fallback = entry_conditions(entry, closure["entry_speed_quantile"], DURATION)
    return demand, speeds, fallback


def build_network(folder):
    nodes = ET.Element("nodes")
    ET.SubElement(nodes, "node", id="entry", x="0", y="0")
    ET.SubElement(nodes, "node", id="exit", x=str(DOWNSTREAM - UPSTREAM), y="0")
    edges = ET.Element("edges")
    ET.SubElement(edges, "edge", {"id": EDGE, "from": "entry", "to": "exit", "numLanes": str(LANES),
                                  "speed": "29.06", "width": "3.66"})
    _xml(folder / "segment.nod.xml", nodes)
    _xml(folder / "segment.edg.xml", edges)
    process = subprocess.run(["netconvert", "-n", "segment.nod.xml", "-e", "segment.edg.xml",
                              "-o", "segment.net.xml"], cwd=folder, check=False, capture_output=True, text=True)
    if process.returncode:
        raise SimulationError(process.stderr)


def build_inputs(folder, demand, parameters, speeds):
    routes = ET.Element("routes")
    routes.extend(ET.parse(TYPE_SOURCE).getroot().findall("vType"))
    routes.find("./vType[@id='car']").attrib.update({key: str(value) for key, value in parameters.items()})
    ET.SubElement(routes, "route", id="through", edges=EDGE)
    for row in demand.itertuples(index=False):
        ET.SubElement(routes, "vehicle", id=f"us101_{row.id}", type=TYPES[row.v_Class][0], route="through",
                      depart=f"{row.tick / 10:.1f}", departLane=str(LANES - row.lane),
                      departPos=f"{row.position - UPSTREAM:.3f}", departSpeed="max")
    _xml(folder / "routes.rou.xml", routes)
    additional = ET.Element("additional")
    for lane, values in (speeds or {}).items():
        sign = ET.SubElement(additional, "variableSpeedSign", id=f"speed_{lane}", lanes=f"{EDGE}_{LANES - lane}")
        for index, value in enumerate(values):
            ET.SubElement(sign, "step", time=str(index * BLOCK), speed=f"{value:.6f}")
    _xml(folder / "boundary.add.xml", additional)
    configuration = ET.Element("configuration")
    files = ET.SubElement(configuration, "input")
    ET.SubElement(files, "net-file", value="../segment.net.xml")
    ET.SubElement(files, "route-files", value="routes.rou.xml")
    ET.SubElement(files, "additional-files", value="boundary.add.xml")
    timing = ET.SubElement(configuration, "time")
    ET.SubElement(timing, "end", value=str(DURATION))
    ET.SubElement(timing, "step-length", value="0.1")
    ET.SubElement(ET.SubElement(configuration, "processing"), "time-to-teleport", value="-1")
    _xml(folder / "us101.sumocfg", configuration)


def run(*, replicate=False):
    verify_prerequisites()
    output = REPLICATION_ROOT if replicate else ROOT
    output.mkdir(parents=True, exist_ok=True)
    with study_lock(output / "run.lock"):
        return evaluate(replicate=replicate)


def evaluate(*, replicate=False):
    freeze = ROOT / "model_freeze.json"
    output = REPLICATION_ROOT if replicate else ROOT
    start_ms = REPLICATION_START_MS if replicate else START_MS
    end_ms = start_ms + DURATION * 1000
    closure = json.loads(freeze.read_bytes())
    for key in ("original", "revision"):
        if file_hash(Path(closure[f"{key}_closure"])) != closure[f"{key}_sha256"]:
            raise SimulationError("The frozen I-80 calibration has changed")
    provenance = json.loads((RAW / f"{DATASET}_source.json").read_bytes())
    source = RAW / f"{DATASET}_usdot.csv"
    if provenance["dataset"] != DATASET or file_hash(source) != provenance["sha256"]:
        raise SimulationError("The US-101 trajectories failed the provenance check")
    if (closure["seeds"] != list(scoring.SEEDS) or closure["required_gain_pp"] != scoring.DELTA_PP
            or not closure["safe_entry"]):
        raise SimulationError("The evaluation conflicts with the frozen model and scoring contract")
    baseline = json.loads(Path(closure["original_closure"]).read_bytes())
    revision = json.loads(Path(closure["revision_closure"]).read_bytes())
    if (closure["baseline_parameters"] != baseline["baseline_parameters"]
            or closure["parameters"] != baseline["parameters"]
            or closure["parameters"] != revision["parameters"]
            or closure["entry_speed_quantile"] != revision["selected"]["entry_speed_quantile"]):
        raise SimulationError("US-101 model settings differ from the archived I-80 settings")
    baseline_report = json.loads(Path("results/ngsim_i80/pilot/report.json").read_bytes())
    if file_hash(TYPE_SOURCE) != baseline_report["assets"]["file_hashes"][TYPE_SOURCE.name]:
        raise SimulationError("Frozen vehicle types changed")
    if file_hash(Path("docs/00_requirements/FROZEN_HASHES.json")) != baseline["frozen_definitions_manifest_sha256"]:
        raise SimulationError("Frozen I-80 scoring manifest changed")
    protocol = {
        "dataset": DATASET, "scope": "independent_cross_site_segment", "recorded_at": datetime.now(timezone.utc).isoformat(),
        "model_freeze_sha256": file_hash(freeze), "source_sha256": provenance["sha256"],
        "start_ms": start_ms, "end_exclusive_ms": end_ms,
        "segment_m": [UPSTREAM, DOWNSTREAM], "interior": GEOMETRY, "warmup_seconds": scoring.WARMUP,
        "window_seconds": scoring.WINDOW, "block_seconds": scoring.BLOCK_SECONDS, "metrics": scoring.METRICS,
        "required_gain_pp": scoring.DELTA_PP, "seeds": scoring.SEEDS, "insertion": "max_safe_both_groups",
        "duplicates": "count exact published repeats once; reject conflicting vehicle timestamps",
    }
    if replicate:
        original = json.loads((ROOT / "protocol.json").read_bytes())
        if end_ms > original["start_ms"] - 100:
            raise SimulationError("The replication overlaps the first US-101 validation episode")
        for field in ("model_freeze_sha256", "source_sha256", "segment_m", "interior", "metrics",
                      "warmup_seconds", "window_seconds", "block_seconds", "required_gain_pp", "seeds", "insertion"):
            if original[field] != json.loads(json.dumps(protocol[field])):
                raise SimulationError(f"The replication changes the original US-101 protocol field {field}")
        protocol.update(scope="independent_cross_site_replication",
                        selection="07:51 PDT, one minute into the first published recording period",
                        previous_episode=[original["start_ms"], original["end_exclusive_ms"]])
    protocol_path = output / "protocol.json"
    if protocol_path.exists():
        prior = json.loads(protocol_path.read_bytes())
        protocol["recorded_at"] = prior["recorded_at"]
        if prior != json.loads(json.dumps(protocol)):
            raise SimulationError("A different US-101 protocol was already recorded")
    else:
        write_json(protocol_path, protocol)
    if replicate:
        with (output / "observation_access.jsonl").open("a", encoding="utf-8") as access:
            access.write(json.dumps({"caller": "ngsim_us101.evaluate", "time": datetime.now(timezone.utc).isoformat(),
                                     "source": str(source), "start_ms": start_ms - 100, "end_exclusive_ms": end_ms,
                                     "protocol_sha256": file_hash(protocol_path)}) + "\n")
    tracks, duplicates = read_observations(source, start_ms)
    demand, speeds, fallback = boundary_inputs(tracks, closure)
    build_network(output)
    simulations, manifests = {}, {}
    for name, parameters, profile in (("baseline", closure["baseline_parameters"], None),
                                      ("calibrated", closure["parameters"], speeds)):
        simulations[name], manifests[name] = [], []
        for seed in scoring.SEEDS:
            folder = output / f"{name}_{seed}"
            folder.mkdir(exist_ok=True)
            build_inputs(folder, demand, parameters, profile)
            result = run_sumo(folder / "us101.sumocfg", seed=seed, end_time=DURATION, timeout_s=180,
                              output_dir=folder, collect_fcd=True)
            validation = validate_simulation_outputs(folder, require_tripinfo=True, min_trips=1)
            if not result.success or not validation.valid:
                raise SimulationError(f"US-101 {name} seed {seed} did not pass SUMO output checks")
            fcd = folder / f"{result.run_id}_fcd.xml"
            simulated = _read_fcd(fcd, edges={EDGE: (UPSTREAM, LANES)})
            simulations[name].append(scoring.metric_blocks(simulated, scoring.WINDOW, **GEOMETRY))
            manifests[name].append({"seed": seed, "config": str(folder / "us101.sumocfg"), "fcd": str(fcd),
                                    "log": str(result.log_file)})
            print(f"Completed US-101 {name} seed {seed}", flush=True)
    observed = scoring.observed_intervals(tracks, **GEOMETRY)
    groups = {name: scoring.agreement(observed, runs) for name, runs in simulations.items()}
    result = scoring.kpi3_result(groups)
    write_json(output / "report.json", {
        "protocol": protocol, "is_synthetic": False, "observed_rows": int(tracks["tick"].ge(0).sum()),
        "exact_export_repeats": duplicates, "scheduled_vehicles": len(demand),
        "entry_fallback_blocks": fallback, "observed_intervals": observed,
        "runs": manifests, "groups": groups, "cross_site_agreement": result,
    })
    print(json.dumps(result), flush=True)
    return result


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replicate", action="store_true", help="Evaluate the earlier, disjoint US-101 episode")
    args = parser.parse_args()
    raise SystemExit(0 if run(replicate=args.replicate)["status"] == "PASS" else 2)
