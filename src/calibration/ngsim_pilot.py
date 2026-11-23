"""Run a bounded I-80 engineering pilot on the first NGSIM calibration window."""

import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import subprocess
import time
from xml.etree import ElementTree as ET

import numpy as np
import pandas as pd
import yaml

from src.calibration.objectives import ACCEPTABLE_FIT_THRESHOLD, ObjectiveWeights, calibration_fit_score, multi_metric_objective
from src.calibration.sensitivity_check import DEFAULT_BOUNDS, OBJECTIVE_WEIGHTS, load_bounds
from src.common.errors import SimulationError
from src.data.registry import load_dataset_config
from src.experiments.matrix import file_hash, verify_prerequisites, write_json
from src.network.validate_assets import validate_assets
from src.simulation.dataset_runner import run_dataset_scenario

DATASET = "ngsim_i80"
START_MS = 1113433140000
WARMUP = 60
DURATION = 960
WINDOW = 300
SITE_LENGTH = 503
RAMP_START = 82
MERGE_START = 128
MERGE_END = 205
STATION = 350
SAMPLE_START, SAMPLE_END = 80, 500
WIDTH = 3.66
SEED = 42
DESIGN = "fhwa_schematic_v1"
ALTERNATIVES = ({}, {"tau": 0.8, "sigma": 0.35}, {"tau": 1.25, "sigma": 0.55})
LINKS = ("approach", "merge_zone", "downstream", "powell_ramp")
ORIGINS = (0, MERGE_START, MERGE_END, RAMP_START)
TYPES = {1: ("motorcycle", "motorcycle"), 2: ("car", "passenger"), 3: ("truck", "truck")}
MODEL_FILES = ("i80.nod.xml", "i80.edg.xml", "i80.con.xml", "i80.net.xml", "i80.rou.xml",
               "i80.add.xml", "i80.sumocfg", "gui-settings.xml", "pilot_model.json")


def _xml(path, root):
    ET.indent(root, space="  ")
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


def _site_network(folder):
    """Build a schematic, flat network using FHWA dimensions and lane order."""
    nodes = ET.Element("nodes")
    for name, x, y in (("upstream", 0, 0), ("join", MERGE_START, 0),
                        ("taper", MERGE_END, 0), ("exit", SITE_LENGTH, 0),
                        ("powell", RAMP_START, -5.5)):
        ET.SubElement(nodes, "node", id=name, x=str(x), y=str(y))
    edges = ET.Element("edges")
    for link, start, end, count, speed in zip(
        LINKS, ("upstream", "join", "taper", "powell"), ("join", "taper", "exit", "join"),
        (6, 7, 6, 1), (29.06, 29.06, 29.06, 15.65),
    ):
        ET.SubElement(edges, "edge", {"id": link, "from": start, "to": end, "numLanes": str(count),
                                     "speed": str(speed), "width": str(WIDTH), "priority": "2" if count > 1 else "1"})
    connections = ET.Element("connections")
    for first, second, lane_in, lane_out in [
        *(("approach", "merge_zone", lane, lane + 1) for lane in range(6)),
        ("powell_ramp", "merge_zone", 0, 0),
        *(("merge_zone", "downstream", lane + 1, lane) for lane in range(6)),
        ("merge_zone", "downstream", 0, 0),
    ]:
        ET.SubElement(connections, "connection", {"from": first, "to": second,
                                                  "fromLane": str(lane_in), "toLane": str(lane_out)})
    _xml(folder / "i80.nod.xml", nodes)
    _xml(folder / "i80.edg.xml", edges)
    _xml(folder / "i80.con.xml", connections)
    result = subprocess.run(["netconvert", "--node-files", "i80.nod.xml", "--edge-files", "i80.edg.xml",
                             "--connection-files", "i80.con.xml", "--output-file", "i80.net.xml",
                             "--offset.disable-normalization", "true"], cwd=folder, capture_output=True, text=True)
    if result.returncode:
        raise SimulationError(result.stderr)


def _inputs(config, evidence):
    processed = Path(config.processed_data_path)
    manifest_path = processed / "split_manifest.json"
    split = json.loads(manifest_path.read_bytes())
    cutoff = int(split["metadata"]["time_cutoff"])
    end_ms = START_MS + DURATION * 1000
    if split["dataset_id"] != DATASET or split["split_method"] != "temporal" or end_ms > cutoff:
        raise SimulationError("The intended pilot window is outside the frozen calibration partition")
    trajectory_path = processed / "trajectories.parquet"
    observed = pd.read_parquet(
        trajectory_path, columns=["Vehicle_ID", "Global_Time", "Local_Y", "Lane_ID", "v_Vel", "v_Class", "v_Length"],
        filters=[("Global_Time", ">=", START_MS), ("Global_Time", "<", end_ms)],
    )
    if (observed.empty or observed["Global_Time"].max() >= cutoff
            or observed["Global_Time"].min() > START_MS or observed["Global_Time"].max() < end_ms - 200):
        raise SimulationError("Observed records do not cover the pilot window")
    if not observed["Global_Time"].drop_duplicates().sort_values().diff().dropna().eq(100).all():
        raise SimulationError("The pilot window contains a gap in the 10 Hz data")
    observed = observed.rename(columns={"Vehicle_ID": "id", "Local_Y": "position", "Lane_ID": "lane", "v_Vel": "speed"})
    observed["tick"] = ((observed["Global_Time"] - START_MS) // 100).astype("int32")
    entry = {"dataset": DATASET, "partition": "calibration", "rows": len(observed),
             "start_ms": START_MS, "end_exclusive_ms": end_ms, "cutoff_ms": cutoff,
             "processed_source": str(trajectory_path), "split_sha256": file_hash(manifest_path),
             "processed_sha256": file_hash(trajectory_path),
             "time": datetime.now(timezone.utc).isoformat()}
    with (evidence / "observation_access.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(entry) + "\n")
    return observed, entry


def _build_demand(folder, observed, *, type_source=None):
    routes = ET.Element("routes")
    if type_source is not None:
        routes.extend(ET.parse(type_source).getroot().findall("vType"))
        if {row.get("id") for row in routes} != {name for name, _ in TYPES.values()}:
            raise SimulationError("Frozen approach vehicle types do not cover the observed classes")
    else:
        for class_id, (name, kind) in TYPES.items():
            length = float(observed.loc[observed["v_Class"] == class_id, "v_Length"].median())
            if not math.isfinite(length):
                raise SimulationError(f"Observed vehicle class {name} is unavailable")
            ET.SubElement(routes, "vType", id=name, vClass=kind, carFollowModel="Krauss",
                          length=f"{length:.3f}", tau="1.0", minGap="2.5")
    route_edges = {
        "main": "approach merge_zone downstream",
        "middle": "merge_zone downstream",
        "downstream": "downstream",
        "ramp": "powell_ramp merge_zone downstream",
    }
    for id_, edges in route_edges.items():
        ET.SubElement(routes, "route", id=id_, edges=edges)
    first_seen = observed.sort_values(["tick", "id"], kind="stable").drop_duplicates("id")
    excluded, added = 0, 0
    for row in first_seen.itertuples(index=False):
        if row.v_Class not in TYPES or not 1 <= row.lane <= 7 or not 0 <= row.position < SITE_LENGTH:
            excluded += 1
            continue
        if row.lane == 7:
            if row.position < MERGE_START - 1:
                route, lane, position = "ramp", 0, max(0, row.position - RAMP_START)
            elif row.position < MERGE_END - 1:
                route, lane, position = "middle", 0, row.position - MERGE_START
            else:
                excluded += 1
                continue
        elif row.position < MERGE_START - 1:
            route, lane, position = "main", 6 - row.lane, row.position
        elif row.position < MERGE_END - 1:
            route, lane, position = "middle", 7 - row.lane, max(0, row.position - MERGE_START)
        else:
            route, lane, position = "downstream", 6 - row.lane, max(0, row.position - MERGE_END)
        ET.SubElement(routes, "vehicle", id=f"i80_{row.id}", type=TYPES[row.v_Class][0], route=route,
                      depart=f"{row.tick / 10:.1f}", departLane=str(lane), departPos=f"{position:.3f}",
                      departSpeed=f"{max(0, row.speed):.3f}")
        added += 1
    if not added:
        raise SimulationError("No observed vehicles could be mapped to the schematic network")
    _xml(folder / "i80.rou.xml", routes)
    return {"vehicles_scheduled": added, "vehicles_excluded": excluded}


def build_assets(config, observed, evidence, provenance):
    folder = config.get_sumo_config_path().parent
    folder.mkdir(parents=True, exist_ok=True)
    record = evidence / "assets.json"
    hashes_key = {key: provenance[key] for key in ("processed_sha256", "split_sha256")}
    if record.is_file():
        saved = json.loads(record.read_bytes())
        if (saved["design"] != DESIGN or saved["input_hashes"] != hashes_key
                or any(not (folder / name).is_file() or saved["file_hashes"][name] != file_hash(folder / name)
                       for name in MODEL_FILES)):
            raise SimulationError("I-80 model inputs or SUMO files changed. Review the existing pilot assets first.")
        return saved
    if any((folder / name).exists() for name in MODEL_FILES):
        raise SimulationError("Existing I-80 SUMO assets have no matching pilot record")
    _site_network(folder)
    demand = _build_demand(folder, observed)
    additional = ET.Element("additional")
    for lane in range(6):
        ET.SubElement(additional, "inductionLoop", id=f"i80_station_{6 - lane}", lane=f"downstream_{lane}",
                      pos=str(STATION - MERGE_END), period=str(WINDOW), file="i80_detectors.xml")
    _xml(folder / "i80.add.xml", additional)
    cfg = ET.Element("configuration")
    names = ET.SubElement(cfg, "input")
    for element, file in (("net-file", "i80.net.xml"), ("route-files", "i80.rou.xml"), ("additional-files", "i80.add.xml")):
        ET.SubElement(names, element, value=file)
    clock = ET.SubElement(cfg, "time")
    ET.SubElement(clock, "begin", value="0")
    ET.SubElement(clock, "end", value=str(DURATION))
    ET.SubElement(clock, "step-length", value="0.1")
    ET.SubElement(ET.SubElement(cfg, "processing"), "time-to-teleport", value="-1")
    _xml(folder / "i80.sumocfg", cfg)
    gui = ET.Element("viewsettings")
    ET.SubElement(ET.SubElement(gui, "scheme", name="real world"), "vehicles", vehicleMode="8")
    ET.SubElement(gui, "viewport", zoom="120", x="250", y="0", angle="0")
    ET.SubElement(gui, "delay", value="15")
    _xml(folder / "gui-settings.xml", gui)
    validation = validate_assets(config.id)
    if not validation.success:
        raise SimulationError("; ".join(validation.findings))
    write_json(folder / "pilot_model.json", {"dataset": DATASET, "design": DESIGN, "scope": "engineering_pilot"})
    metadata = {**demand, "design": DESIGN, "validated": True, "findings": validation.findings,
                "network": str(config.get_sumo_network_path()), "routes": str(config.get_sumo_routes_path()),
                "input_hashes": hashes_key, "file_hashes": {name: file_hash(folder / name) for name in MODEL_FILES}}
    write_json(record, metadata)
    return metadata


def _read_fcd(path, *, edges=None, use_network_x=False):
    chunks = []
    records = []
    stream = ET.iterparse(path, events=("start", "end"))
    _, root = next(stream)
    if edges is None:
        edges = {edge: (start, count) for edge, start, count in zip(LINKS[:3], ORIGINS[:3], (6, 7, 6))}
    for event, frame in stream:
        if event != "end" or frame.tag != "timestep":
            continue
        tick = round(float(frame.get("time")) * 10)
        for car in frame.iterfind("vehicle"):
            edge, _, index = car.get("lane").rpartition("_")
            if edge in edges:
                x, lanes = edges[edge]
                position = float(car.attrib["x"]) if use_network_x else x + float(car.get("pos"))
                records.append((car.get("id"), tick, lanes - int(index), position,
                                float(car.get("speed"))))
        root.remove(frame)
        if len(records) >= 100000:
            chunks.append(pd.DataFrame.from_records(records, columns=["id", "tick", "lane", "position", "speed"]))
            records.clear()
    chunks.append(pd.DataFrame.from_records(records, columns=["id", "tick", "lane", "position", "speed"]))
    return pd.concat(chunks, ignore_index=True)


def trajectory_samples(data, duration, *, sample_range=(SAMPLE_START, SAMPLE_END), station=STATION):
    """Collect aligned mainline samples and interpolated station crossings."""
    samples = data.loc[data["lane"].between(1, 6) & data["position"].between(*sample_range)]
    ordered = samples.sort_values(["id", "tick"], kind="stable")
    previous = ordered[["id", "tick", "lane", "position"]].shift()
    adjacent = ordered["id"].eq(previous["id"]) & ordered["tick"].eq(previous["tick"] + 1)
    measured = ordered["tick"].between(WARMUP * 10, duration * 10 - 1)
    changes = int((adjacent & measured & ordered["lane"].ne(previous["lane"])).sum())
    crossing_mask = adjacent & ordered["position"].ge(station) & previous["position"].lt(station)
    crossings = ordered.loc[crossing_mask, ["tick", "lane"]].copy()
    old_position, position = previous.loc[crossing_mask, "position"], ordered.loc[crossing_mask, "position"]
    crossings["time"] = (crossings["tick"] - 1 + (station - old_position) / (position - old_position)) / 10
    crossings = crossings[crossings["time"].between(WARMUP, duration, inclusive="left")].sort_values("time")
    return ordered.loc[measured].copy(), crossings, changes


def measure(data, duration=DURATION):
    """Apply the same trajectory measurements in physical and simulated data."""
    windowed, crossings, changes = trajectory_samples(data, duration)
    bins = list(range((duration - WARMUP) // WINDOW))
    lanes = list(range(1, 7))
    indices = pd.MultiIndex.from_product([lanes, bins], names=["lane", "bin"])
    counts = crossings.assign(bin=((crossings["time"] - WARMUP) // WINDOW).astype(int))
    flow = counts.groupby(["lane", "bin"]).size().reindex(indices, fill_value=0).to_numpy(dtype=float)
    windowed["bin"] = (windowed["tick"] - WARMUP * 10) // (WINDOW * 10)
    speed = windowed.groupby(["lane", "bin"])["speed"]
    headway = crossings.groupby("lane")["time"].diff().dropna().to_numpy()
    measures = {"flow": flow, "flow_series": flow.reshape(6, len(bins)).sum(axis=0),
                "speed": speed.mean().reindex(indices).to_numpy(),
                "speed_variance": speed.var(ddof=0).reindex(indices).to_numpy(),
                "lane_speeds": {lane: windowed[windowed["lane"].eq(lane)]["speed"].to_numpy() for lane in lanes},
                "headway": headway[headway > 0], "lane_change_rate": changes / (duration - WARMUP)}
    if (not all(np.isfinite(measures[name]).all() for name in ("flow", "speed", "speed_variance", "headway"))
            or not all(len(values) for values in measures["lane_speeds"].values())
            or not len(measures["headway"]) or not flow.sum()):
        raise SimulationError("One or more matched traffic measurements are missing")
    return measures


def _summary(metrics):
    return {"station_flow": metrics["flow"].reshape(6, -1).astype(int).tolist(),
            "station_flow_series": metrics["flow_series"].astype(int).tolist(),
            "mean_speed_m_s": float(np.mean(metrics["speed"])),
            "headway_samples": len(metrics["headway"]),
            "lane_changes_per_second": metrics["lane_change_rate"]}


def _evaluate(config, params, expected):
    started = time.monotonic()
    manifest = run_dataset_scenario(config.id, seed=SEED, vehicle_parameters=params,
                                    detector_interval_seconds=WINDOW, timeout_s=180)
    if not manifest.success:
        raise SimulationError(manifest.error_message)
    trip = Path(manifest.tripinfo_file)
    simulated = measure(_read_fcd(trip.with_name(trip.name.replace("tripinfo.xml", "fcd.xml"))))
    weights = ObjectiveWeights(**yaml.safe_load(OBJECTIVE_WEIGHTS.read_bytes()))
    loss, errors = multi_metric_objective(expected, simulated, weights, "ks")
    fit, components = calibration_fit_score(expected, simulated)
    if not all(math.isfinite(value) for value in (loss, fit, *errors.values(), *components.values())):
        raise SimulationError("Fit cannot be scored with the measured observations")
    return {"parameters": params, "fit_score": fit, "fit_components": components,
            "objective": loss, "objective_components": errors, "simulation": _summary(simulated), "seed": SEED,
            "manifest": str(Path(manifest.output_dir) / "manifest.json"),
            "runtime_seconds": time.monotonic() - started,
            "output_bytes": sum(path.stat().st_size for path in Path(manifest.output_dir).iterdir() if path.is_file())}


def run(budget, *, assets_only=False):
    verify_prerequisites()
    config = load_dataset_config(DATASET)
    if config.is_synthetic or config.simulation.duration_seconds != DURATION:
        raise SimulationError("The I-80 pilot requires its empirical dataset and configured observation horizon")
    evidence = Path(config.output_base_dir) / "pilot"
    evidence.mkdir(parents=True, exist_ok=True)
    observed, provenance = _inputs(config, evidence)
    assets = build_assets(config, observed, evidence, provenance)
    expected = measure(observed)
    candidates = [dict({p["name"]: p["default"] for p in yaml.safe_load(
        Path(DEFAULT_BOUNDS).read_bytes())["parameters"]}, **patch) for patch in ALTERNATIVES[:budget]]
    bounds = load_bounds(DEFAULT_BOUNDS)
    if any(not bounds[name][0] <= value <= bounds[name][1] for p in candidates for name, value in p.items()):
        raise SimulationError("Pilot parameter outside configured bounds")
    path = evidence / "report.json"
    report = {"dataset": DATASET, "is_synthetic": False, "status": "ASSETS_VERIFIED", "scope": "engineering_pilot",
              "formal_empirical_acceptance": "NOT_RUN", "observation": provenance,
              "assets": assets, "observed": _summary(expected), "trials": [],
              "planned_trials": 0 if assets_only else budget}
    print(f"{DESIGN}: {assets['vehicles_scheduled']} observed vehicles scheduled. Evidence: {path}", flush=True)
    if assets_only:
        if not path.exists():
            write_json(path, report)
        return report
    write_json(path, report)
    print(f"Budget: {budget} bounded evaluations. Measure runtime and storage on the first.", flush=True)
    for number, params in enumerate(candidates, 1):
        try:
            row = _evaluate(config, params, expected)
        except (SimulationError, OSError, ValueError) as error:
            report["trials"].append({"parameters": params, "status": "FAIL", "error": str(error)})
        else:
            report["trials"].append({"status": "COMPLETE", **row})
            print(f"Trial {number}/{budget}: {row['fit_score']:.2f}/100, loss {row['objective']:.4f}, "
                  f"{row['runtime_seconds']:.1f}s, {row['output_bytes'] / 1e6:.1f} MB", flush=True)
        write_json(path, report)
    complete = [row for row in report["trials"] if row["status"] == "COMPLETE"]
    report["status"] = "COMPLETE" if len(complete) == budget else "PARTIAL"
    if complete:
        best = min(complete, key=lambda row: row["objective"])
        report["best_by_objective"] = best
        report["best_by_fit"] = max(complete, key=lambda row: row["fit_score"])
    report["fit_cutoff"] = ACCEPTABLE_FIT_THRESHOLD
    report["fit_gate"] = ("PASS" if any(row["fit_score"] >= ACCEPTABLE_FIT_THRESHOLD for row in complete)
                          else "FAIL" if complete else "NOT_RUN")
    write_json(path, report)
    return report


def view_best(duration):
    from src.visualization.inspector import Inspector

    config = load_dataset_config(DATASET)
    reference_name = Path(config.output_base_dir) / "pilot" / "report.json"
    report = json.loads(reference_name.read_bytes())
    row = report["best_by_fit"]
    for name, digest in report["assets"]["file_hashes"].items():
        if file_hash(config.get_sumo_config_path().parent / name) != digest:
            raise SimulationError("I-80 model files differ from the saved pilot")
    print(f"Viewing NGSIM I-80 engineering pilot fit {row['fit_score']:.2f}/100. "
          f"Fit gate: {report['fit_gate']}.", flush=True)
    manifest = run_dataset_scenario(
        DATASET, seed=row["seed"], vehicle_parameters=row["parameters"], use_gui=True,
        detector_interval_seconds=WINDOW, duration_override_seconds=duration,
        inspector_factory=lambda folder: Inspector(folder, DATASET, "baseline", "first_hv",
                                                     gui=True, capture_screenshot=False),
    )
    print(f"Live readings: {manifest.inspection['csv']}")
    print(f"Screenshot: {manifest.inspection['screenshot'] or manifest.inspection['screenshot_status']}")
    return manifest.success


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget", type=int, choices=(1, 2, 3), default=3)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--assets-only", action="store_true")
    mode.add_argument("--view", action="store_true", help="Show the saved best pilot fit in SUMO-GUI")
    parser.add_argument("--duration", type=int, help="Shorten the GUI preview in seconds")
    args = parser.parse_args()
    if args.view:
        raise SystemExit(0 if view_best(args.duration) else 2)
    raise SystemExit(0 if run(args.budget, assets_only=args.assets_only)["status"] in {"COMPLETE", "ASSETS_VERIFIED"} else 2)
