"""Record live lead-vehicle readings from a TraCI simulation."""

import csv
from pathlib import Path


FIELDS = (
    "dataset", "scenario", "time_s", "reference_id", "vehicle_type", "vehicle_class",
    "speed_kmh", "lane_id", "lane_index", "lane_position_m", "route_distance_m",
    "leader_status", "leader_id", "leader_speed_kmh", "leader_gap_excluding_min_gap_m",
    "bumper_gap_m", "selection_event", "previous_reference_id",
)


def vehicle_class(type_id):
    return "AV" if type_id.startswith("av_") else "HV"


class ReferenceSelector:
    def __init__(self, requested):
        self.requested = requested
        self.reference = None
        self.selected_once = False

    def update(self, live, get_type):
        previous = self.reference
        if previous in live:
            return previous, "", None
        desired_class = {"first_av": "AV", "first_hv": "HV"}.get(self.requested)
        if desired_class:
            candidates = (id_ for id_ in live if vehicle_class(get_type(id_)) == desired_class)
        elif not self.selected_once:
            candidates = (id_ for id_ in live if id_ == self.requested)
        else:
            candidates = iter(live)
        self.reference = next(candidates, None)
        event = ""
        if previous is not None:
            event = "reference_replaced" if self.reference is not None else "reference_unavailable"
        elif self.reference is not None:
            event = "reference_reacquired" if self.selected_once else "reference_selected"
        self.selected_once |= self.reference is not None
        return self.reference, event, previous


def vehicle_readings(vehicle, id_):
    type_id = vehicle.getTypeID(id_)
    reading = {
        "vehicle_type": type_id,
        "vehicle_class": vehicle_class(type_id),
        "speed_kmh": vehicle.getSpeed(id_) * 3.6,
        "lane_id": vehicle.getLaneID(id_),
        "lane_index": vehicle.getLaneIndex(id_),
        "lane_position_m": vehicle.getLanePosition(id_),
        "route_distance_m": vehicle.getDistance(id_),
        "leader_status": "no leader",
    }
    leader = vehicle.getLeader(id_)
    if leader and leader[0]:
        leader_id, clearance = leader
        reading.update(leader_status="leader found", leader_id=leader_id,
                       leader_speed_kmh=vehicle.getSpeed(leader_id) * 3.6,
                       leader_gap_excluding_min_gap_m=clearance,
                       bumper_gap_m=clearance + vehicle.getMinGap(id_))
    return reading


class Inspector:
    def __init__(self, output, dataset, scenario, reference, *, gui=False, capture_screenshot=True):
        self.output = Path(output)
        self.dataset = dataset
        self.scenario = scenario
        self.selector = ReferenceSelector(reference)
        self.gui = gui
        self.samples = 0
        self.view_id = None
        self.tracked = None
        self.screenshot = self.output / "inspector.png"
        self.screenshot_requested = False
        self.capture_screenshot = capture_screenshot
        self.gui_warnings = []
        self.panel = None
        self.stream = None

    def __enter__(self):
        if self.gui:
            try:
                from src.visualization.inspector_panel import InspectorPanel
                self.panel = InspectorPanel()
            except (ImportError, RuntimeError) as error:
                self.gui_warnings.append(f"Companion panel unavailable: {error}")
        self.stream = (self.output / "inspector.csv").open("w", encoding="utf-8", newline="")
        self.writer = csv.DictWriter(self.stream, FIELDS)
        self.writer.writeheader()
        return self

    def __exit__(self, *_):
        self.stream.close()
        if self.panel:
            self.panel.close()

    def after_step(self, traci):
        live = traci.vehicle.getIDList()
        reference, event, previous = self.selector.update(live, traci.vehicle.getTypeID)
        reading = {"dataset": self.dataset, "scenario": self.scenario, "time_s": traci.simulation.getTime(),
                   "reference_id": reference, "selection_event": event, "previous_reference_id": previous}
        if reference is None:
            reading["leader_status"] = "no reference"
        else:
            reading.update(vehicle_readings(traci.vehicle, reference))
            self.samples += 1
        self.writer.writerow(reading)
        self.stream.flush()
        if self.gui:
            self._update_gui(traci, reading)
        return reading

    def _update_gui(self, traci, reading):
        from traci.exceptions import TraCIException

        if self.panel:
            self.panel.show(reading)
        try:
            if self.view_id is None:
                self.view_id = next(iter(traci.gui.getIDList()), None)
            if self.view_id is None:
                return
            reference = reading["reference_id"]
            if reference != self.tracked:
                traci.gui.trackVehicle(self.view_id, reference or "")
                if reference:
                    traci.gui.setZoom(self.view_id, 300.0)
                self.tracked = reference
            if self.capture_screenshot and reading["leader_status"] == "leader found" and not self.screenshot_requested:
                self.screenshot_requested = True
                traci.gui.screenshot(self.view_id, str(self.screenshot.resolve()))
        except (AttributeError, TraCIException) as error:
            warning = f"SUMO-GUI command unavailable: {error}"
            if warning not in self.gui_warnings:
                self.gui_warnings.append(warning)

    def summary(self):
        captured = self.screenshot.is_file() and self.screenshot.stat().st_size > 0
        return {"csv": str(self.output / "inspector.csv"), "reference": self.selector.requested,
                "samples_with_reference": self.samples, "gui": self.gui, "gui_warnings": self.gui_warnings,
                "screenshot": str(self.screenshot) if captured else None,
                "screenshot_status": "CAPTURED" if captured else "NOT RUN"}
