"""Wire the fixed AV cohort to SUMO after vehicle insertion."""

import json
from pathlib import Path
import re
from xml.etree.ElementTree import Element

import yaml

from src.common.errors import SimulationError
from src.simulation.av.approach_a import cacc_vehicle_type
from src.simulation.av.approach_b import ACC, SPEED_MODE
from src.simulation.av.assignment import PENETRATION_LEVELS, assign_vehicles, scheduled_vehicle_ids

CONFIG_DIR = Path("configs/av_scenarios")


def scenario_options(scenario):
    if scenario == "baseline":
        return None
    match = re.fullmatch(r"av_([ab])_(0|25|50|75|100)", scenario)
    if not match:
        raise SimulationError(f"Unknown scenario {scenario!r}. Use baseline or av_a_N / av_b_N.")
    approach, penetration = match.groups()
    levels = yaml.safe_load((CONFIG_DIR / "penetration.yaml").read_bytes())["levels"]
    if tuple(levels) != PENETRATION_LEVELS:
        raise SimulationError("AV penetration configuration differs from the frozen levels")
    settings = yaml.safe_load((CONFIG_DIR / f"approach_{approach}.yaml").read_bytes())
    return approach, int(penetration), settings


def calibration_profile(dataset, selection):
    """Resolve a selected standard Prompt 9 trial by calibration ID and trial."""
    report_path = Path("results/calibration") / f"{dataset}_alternatives.json"
    if not report_path.is_file():
        raise SimulationError(f"No standard alternatives report for {dataset}")
    report = json.loads(report_path.read_bytes())
    study, _, number = selection.partition(":")
    if report["dataset"] == dataset:
        for row in report["groups"]["standard"]["accepted"]:
            if row["calibration_id"] == study and (not number or str(row["trial"]) == number):
                return row["params"]
    raise SimulationError(f"{selection} is not a selected standard calibration for {dataset}")


class AVScenario:
    def __init__(self, routes, options, seed):
        approach, self.penetration, settings = options
        self.assignment = assign_vehicles(scheduled_vehicle_ids(routes), self.penetration, seed)
        self.av_types = {}
        self.applied = []
        self.human_departed = 0
        self.commands = 0
        self.active = set()
        self.sumo_version = None
        self.acc = ACC(**settings["controller"]) if approach == "b" else None
        if not self.penetration:
            return
        if routes.find("./vType[@id='DEFAULT_VEHTYPE']") is None and any(
            element.tag in {"vehicle", "flow", "trip"} and not element.get("type") for element in routes
        ):
            routes.insert(0, Element("vType", id="DEFAULT_VEHTYPE"))
        for index, human_type in reversed(list(enumerate(routes))):
            if human_type.tag != "vType":
                continue
            type_id = human_type.attrib["id"]
            if self.acc is None:
                automated = cacc_vehicle_type(human_type, settings["vehicle_type"])
            else:
                automated = Element("vType", dict(human_type.attrib, id=f"av_{type_id}", color="0,180,245"))
            if routes.find(f"./vType[@id='{automated.attrib['id']}']") is not None:
                raise SimulationError("AV vehicle type ID already exists in demand")
            self.av_types[type_id] = automated.attrib["id"]
            routes.insert(index + 1, automated)

    def after_step(self, traci):
        if self.sumo_version is None:
            self.sumo_version = traci.getVersion()[1]
        vehicle = traci.vehicle
        simulation = traci.simulation
        arrived = set(simulation.getArrivedIDList())
        for vehicle_id in simulation.getDepartedIDList():
            assigned = self.assignment.get(vehicle_id)
            if assigned is None:
                raise SimulationError(f"Departed vehicle absent from assignment: {vehicle_id}")
            if assigned == "HV":
                self.human_departed += 1
                continue
            if vehicle_id in arrived:
                raise SimulationError(f"AV trip finished before its type could be applied: {vehicle_id}")
            type_id = vehicle.getTypeID(vehicle_id)
            if type_id not in self.av_types:
                raise SimulationError(f"Unrecognized vehicle type for AV assignment: {type_id}")
            vehicle.setType(vehicle_id, self.av_types[type_id])
            vehicle.setColor(vehicle_id, (0, 180, 245, 255))
            self.applied.append(vehicle_id)
            if self.acc is None:
                vehicle.setSpeedFactor(vehicle_id, 1.0)
            else:
                vehicle.setSpeedMode(vehicle_id, SPEED_MODE)
                self.active.add(vehicle_id)
        if self.active:
            self.active.difference_update(arrived)
            on_road = self.active.intersection(vehicle.getIDList())
            step = simulation.getDeltaT()
            for vehicle_id in sorted(on_road):
                self.acc.apply(vehicle, vehicle_id, step)
                self.commands += 1
