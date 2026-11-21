"""Read mapped SUMO measurements and restrict empirical training reads to calibration."""

from collections import defaultdict
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np

from src.calibration.mapping import MappingError
from src.data.split import HeldOutAccessError
from src.evaluation.metrics import read_vehicle_steps


def load_calibration_observations(adapter, *, split="calibration"):
    """Reject any non-calibration partition before calling the dataset adapter."""
    if split != "calibration":
        raise HeldOutAccessError(f"Calibration cannot read the {split!r} partition")
    observations = adapter.observations(split="calibration")
    if observations.empty:
        raise MappingError("No observations in the calibration partition")
    return observations


def read_synthetic_run(manifest, mapping, network_file):
    """Extract aligned five-minute windows and distribution samples from a SUMO run."""
    output = Path(manifest.output_dir)
    start, end = manifest.warmup_sim_seconds, manifest.duration_sim_seconds
    width = 300
    starts = np.arange(start, end - width + 1, width)
    if not len(starts):
        raise MappingError("No complete five-minute measurement windows")

    files = [output / "detectors.xml", output / "lanechanges.xml"]
    fcd = Path(manifest.tripinfo_file).name.removesuffix("tripinfo.xml") + "fcd.xml"
    fcd_file = output / fcd
    for path in (*files, fcd_file):
        if not path.is_file():
            raise MappingError(f"Missing mapped SUMO observations: {path}")

    detector_windows = {}
    for interval in ET.parse(files[0]).getroot().iter("interval"):
        begin = float(interval.attrib["begin"])
        if begin in starts and float(interval.attrib["end"]) == begin + width:
            detector_windows[interval.attrib["id"], begin] = interval.attrib

    lane_by_detector = {item["id"]: item["lane"] for item in mapping.expected_detectors}
    values = defaultdict(list)
    variance_lanes = set()
    metrics = {
        "traffic_flow": ("flow", "nVehContrib", "veh/5min"),
        "speed": ("speed", "speed", "m/s"),
    }
    derived_units = {
        "speed_distribution": "m/s",
        "time_headway": "seconds",
        "lane_change_rate": "events/s",
    }
    for observation in mapping.observations:
        if observation.interval_seconds != width:
            raise MappingError(f"{observation.name}: expected a 300-second interval")
        if observation.observed_quantity == "speed_variance":
            lane = lane_by_detector.get(observation.detector_id)
            if lane is None or observation.units not in {"m²/s²", "m^2/s^2", "(m/s)^2"}:
                raise MappingError(f"{observation.name}: invalid variance units or detector")
            variance_lanes.add(lane)
            continue
        if observation.observed_quantity in derived_units:
            if observation.units != derived_units[observation.observed_quantity]:
                raise MappingError(f"{observation.name}: unsupported units {observation.units}")
            continue
        if observation.observed_quantity not in metrics:
            raise MappingError(f"{observation.name}: unsupported quantity {observation.observed_quantity}")
        key, attribute, unit = metrics[observation.observed_quantity]
        if observation.units != unit:
            raise MappingError(f"{observation.name}: expected {unit}, got {observation.units}")
        series = []
        for begin in starts:
            interval = detector_windows.get((observation.detector_id, begin))
            if interval is None:
                raise MappingError(f"Missing {observation.detector_id} window beginning at {begin}")
            value = float(interval[attribute])
            series.append(np.nan if key == "speed" and value < 0 else value)
        values[key].append(series)
    if not values["flow"] or not values["speed"] or not variance_lanes:
        raise MappingError("Synthetic mapping requires flow, mean speed and speed variance")

    lane_speeds = {lane: [] for lane in lane_by_detector.values()}
    window_speeds = defaultdict(list)
    parser = ET.iterparse(fcd_file, events=("start", "end"))
    _, root = next(parser)
    for event, element in parser:
        if event != "end" or element.tag != "timestep":
            continue
        time = float(element.attrib["time"])
        if time >= end:
            break
        if time >= start:
            window = int((time - start) // width)
            for vehicle in element.findall("vehicle"):
                lane = vehicle.attrib["lane"]
                if lane in lane_speeds:
                    speed = float(vehicle.attrib["speed"])
                    lane_speeds[lane].append(speed)
                    if lane in variance_lanes:
                        window_speeds[lane, window].append(speed)
        root.remove(element)

    _, _, headways, _, _ = read_vehicle_steps(fcd_file, network_file, start, end)
    changes = sum(
        start <= float(change.attrib["time"]) < end
        for change in ET.parse(files[1]).getroot().iter("change")
    )
    flow = np.array(values["flow"])
    return {
        "flow": flow.ravel(),
        "flow_series": flow.sum(axis=0),
        "speed": np.array(values["speed"]).ravel(),
        "speed_variance": np.array([
            np.var(samples) for _, samples in sorted(window_speeds.items())
        ]),
        "headway": np.array(headways),
        "lane_speeds": {lane: np.array(samples) for lane, samples in lane_speeds.items()},
        "lane_change_rate": changes / (end - start),
    }
