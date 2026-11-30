"""Single-cell CP1 runner extracted from the project's I-80 reference implementation."""
import hashlib
import json
import shutil
from pathlib import Path
from statistics import mean
from xml.etree import ElementTree as ET

from src.common.errors import SimulationError
from src.simulation.av.scenario import AVScenario, scenario_options

DURATION = 960
WARMUP = 60
ROOT = Path("results/cp1")
METRICS = ("throughput", "delay", "violation_rate")


def read_json(path):
    return json.loads(path.read_bytes())


def file_hash(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temp.replace(path)


def _xml(path, root):
    ET.indent(root, space="  ")
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


def violation_reasons(*, collision, ttc, acceleration, headway, speed):
    return [reason for reason, found in (
        ("collision", collision),
        ("critical_ttc", ttc is not None and ttc < 1.5),
        ("emergency_braking", acceleration is not None and acceleration < -6),
        ("unsafe_headway", headway is not None and speed is not None and headway < .5 and speed > 20),
    ) if found]


class SafetyMonitor:
    def __init__(self):
        self.active = {}
        self.events = []
        self.distance = 0.0

    def observe(self, api, seconds):
        vehicle = api.vehicle
        cars = vehicle.getIDList()
        speeds = {car: vehicle.getSpeed(car) for car in cars}
        collision = set(api.simulation.getCollidingVehiclesIDList())
        self.distance += sum(speeds.values()) * api.simulation.getDeltaT()
        active = {}
        for car, speed in speeds.items():
            leader = vehicle.getLeader(car, 150.0)
            ttc = headway = None
            if leader and leader[0] in speeds:
                gap = max(0.0, leader[1] + vehicle.getMinGap(car))
                closing = speed - speeds[leader[0]]
                ttc = gap / closing if closing > 0 else None
                headway = gap / speed if speed > 0 else None
            reasons = violation_reasons(collision=car in collision, ttc=ttc, acceleration=vehicle.getAcceleration(car),
                                        headway=headway, speed=speed)
            if reasons:
                event = self.active.get(car)
                if event is None:
                    event = {"vehicle": car, "start_seconds": seconds, "reasons": []}
                    self.events.append(event)
                event["end_seconds"] = seconds
                event["reasons"] = sorted(set(event["reasons"]) | set(reasons))
                active[car] = event
        self.active = active


def prepare_case(folder, inputs, approach, penetration, seed):
    folder.mkdir(parents=True, exist_ok=True)
    source = Path(inputs)
    for name in ("network.net.xml", "boundary.add.xml"):
        shutil.copyfile(source / name, folder / name)
    routes = ET.parse(source / "routes.rou.xml").getroot()
    model = AVScenario(routes, scenario_options(f"av_{approach}_{penetration}"), seed)
    _xml(folder / "routes.rou.xml", routes)
    config = ET.parse(source / "i80.sumocfg").getroot()
    config.find("./input/net-file").set("value", "network.net.xml")
    _xml(folder / "i80.sumocfg", config)
    return model


def simulate_cell(job):
    import traci as api

    profile, source, approach, penetration, seed = job
    case_id = f"{profile}_{approach}_{penetration}_{seed}"
    folder = ROOT / "runs" / case_id
    evidence = folder / "manifest.json"
    if evidence.is_file():
        row = read_json(evidence)
        if all(Path(name).is_file() and file_hash(name) == digest for name, digest in row["output_hashes"].items()):
            return row
    model = prepare_case(folder, source, approach, penetration, seed)
    trip = folder / "tripinfo.xml"
    collision = folder / "collisions.xml"
    log = folder / "sumo.log"
    safety = SafetyMonitor()
    api.start(["sumo", "-c", str(folder / "i80.sumocfg"), "--seed", str(seed), "--no-step-log", "true",
               "--tripinfo-output", str(trip.resolve()), "--collision-output", str(collision.resolve()),
               "--log", str(log.resolve())])
    steps = 0
    try:
        version = api.getVersion()[1]
        if "1.27.1" not in version:
            raise SimulationError(f"Expected the archived SUMO 1.27.1 engine, found {version}")
        while api.simulation.getTime() < DURATION:
            api.simulationStep()
            steps += 1
            model.after_step(api)
            seconds = api.simulation.getTime()
            if WARMUP <= seconds < DURATION:
                safety.observe(api, seconds)
    finally:
        api.close()
    trips = [row for row in ET.parse(trip).getroot().iter("tripinfo")
             if WARMUP <= float(row.get("arrival")) < DURATION]
    if steps != DURATION * 10 or not trips or safety.distance <= 0:
        raise SimulationError(f"Incomplete SUMO telemetry for {case_id}")
    safety_path = folder / "safety_events.json"
    write_json(safety_path, {"events": safety.events, "vehicle_km": safety.distance / 1000})
    values = {"throughput": len(trips) * 3600 / (DURATION - WARMUP),
              "delay": mean(float(row.get("timeLoss")) for row in trips),
              "violation_rate": len(safety.events) * 1000 / (safety.distance / 1000)}
    row = {"id": case_id, "dataset": "ngsim_i80", "status": "COMPLETE", "calibration": profile,
           "approach": approach, "penetration": penetration, "seed": seed, "steps": steps,
           "sumo_version": version, "vehicles_av": len(model.applied), "vehicles_human": model.human_departed,
           "metrics": {"traffic": {name: {"value": value} for name, value in values.items()}},
           "output_hashes": {str(path): file_hash(path) for path in (trip, collision, log, safety_path)}}
    write_json(evidence, row)
    return row
