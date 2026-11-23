"""Audit the frozen safety envelope against archived I-80 SUMO traces."""

from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from xml.etree import ElementTree as ET

from src.calibration.ngsim_pilot import WARMUP
from src.evaluation.kpis import safety_envelope, violation_reasons
from src.evaluation.validation import original_validation, read_json
from src.experiments.matrix import file_hash, write_json


OUT = Path("results/ngsim_i80/safety_audit.json")


def audit_run(manifest):
    run = read_json(manifest)
    fcd = Path(run["fcd"])
    scenario = str(fcd.parent)
    collision_file = fcd.with_name(fcd.name.replace("_fcd.xml", "_collisions.xml"))
    collisions = defaultdict(set)
    for node in ET.parse(collision_file).getroot().iter("collision"):
        tick = round(float(node.get("time")) * 10)
        collisions[tick].update(node.get(role) for role in ("collider", "victim") if node.get(role))
    route_path = fcd.parent / "routes.rou.xml"
    lengths = {node.get("id"): float(node.get("length")) for node in ET.parse(route_path).getroot().findall("vType")}
    events, active, previous = [], {}, {}
    distance_m = 0.0
    frames = 0
    previous_tick = None
    stream = ET.iterparse(fcd, events=("start", "end"))
    _, root = next(stream)
    for kind, frame in stream:
        if kind != "end" or frame.tag != "timestep":
            continue
        tick = round(float(frame.get("time")) * 10)
        if previous_tick is None or tick != previous_tick + 1:
            previous, active = {}, {}
        current, lanes = {}, defaultdict(list)
        for node in frame.iterfind("vehicle"):
            vehicle = node.get("id")
            speed = float(node.get("speed"))
            current[vehicle] = speed
            lanes[node.get("lane")].append((float(node.get("pos")), vehicle, speed, lengths[node.get("type")]))
        if tick >= WARMUP * 10:
            frames += 1
            distance_m += sum(current.values()) / 10
            next_active = {}
            for lane in lanes.values():
                lane.sort()
                for idx, (position, vehicle, speed, _) in enumerate(lane):
                    old_speed = previous.get(vehicle)
                    # Retain a braking violation only when the 6-decimal output
                    # still exceeds the threshold after accounting for rounding.
                    acceleration = (speed - old_speed + .000001) * 10 if old_speed is not None else None
                    ttc = headway = None
                    if idx + 1 < len(lane):
                        ahead, _, lead_speed, length = lane[idx + 1]
                        gap = max(0, ahead - position - length)
                        ttc = gap / (speed - lead_speed) if speed > lead_speed else None
                        headway = gap / speed if speed > 0 else None
                    reasons = violation_reasons(collision=vehicle in collisions.get(tick, ()),
                                                ttc=ttc, acceleration=acceleration, headway=headway, speed=speed)
                    if reasons:
                        record = active.get(vehicle)
                        if record is None:
                            record = {"scenario": scenario, "vehicle": vehicle, "start_seconds": tick / 10,
                                      "reasons": []}
                            events.append(record)
                        record["reasons"] = sorted(set(record["reasons"]) | set(reasons))
                        record["end_seconds"] = tick / 10
                        next_active[vehicle] = record
            active = next_active
        previous = current
        previous_tick = tick
        root.remove(frame)
    return {"seed": run["seed"], "scenario": scenario, "fcd": str(fcd), "fcd_sha256": file_hash(fcd),
            "routes_sha256": file_hash(route_path), "collision_sha256": file_hash(collision_file),
            "frames": frames, "vehicle_km": distance_m / 1000, "events": events}


def run():
    _, original, _ = original_validation()
    revision = read_json("results/ngsim_i80/transfer_revision/latest_safe_entry.json")
    revised = read_json(revision["report"])
    sets = {"original_baseline": original["groups"]["baseline"]["manifests"],
            "original_calibrated": original["groups"]["calibrated"]["manifests"],
            "safe_insertion": revised["revised"]["manifests"]}
    with ProcessPoolExecutor(max_workers=3) as pool:
        details = {}
        for name, manifests in sets.items():
            rows = list(pool.map(audit_run, map(Path, manifests)))
            events = [event for row in rows for event in row["events"]]
            details[name] = {"runs": rows, "measured_lower_bound": safety_envelope(
                events, sum(row["vehicle_km"] for row in rows), complete=False)}
            value = details[name]["measured_lower_bound"]["value"]
            print(f"{name}: {value['events'] if value else 0} observed violation events", flush=True)
    write_json(OUT, {"dataset": "ngsim_i80", "is_synthetic": False,
                     "scope": "Archived 0% AV trajectories; same-lane leaders only",
                     "method": "Post-warmup positions and 10 Hz speed differences, route vehicle lengths, SUMO collision log",
                     "limitation": "Junction-spanning leader pairs and mixed-autonomy cells are outside this audit. "
                                   "The measured event count is a lower bound, sufficient to rule out zero when positive.",
                     "groups": details})
    return details


if __name__ == "__main__":
    run()
