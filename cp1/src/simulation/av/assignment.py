"""Assign AVs against a fixed scheduled cohort."""

from decimal import Decimal, ROUND_HALF_UP
from random import Random

from src.common.errors import SimulationError

PENETRATION_LEVELS = (0, 25, 50, 75, 100)


def assign_vehicles(vehicle_ids, percent, seed):
    if percent not in PENETRATION_LEVELS:
        raise SimulationError(f"Unsupported AV penetration {percent}%")
    ordered = sorted(vehicle_ids)
    if len(ordered) != len(set(ordered)):
        raise SimulationError("Demand contains duplicate vehicle IDs")
    Random(seed).shuffle(ordered)
    count = (percent * len(ordered) + 50) // 100
    return {vehicle_id: "AV" if i < count else "HV" for i, vehicle_id in enumerate(ordered)}


def _milliseconds(seconds):
    return int((Decimal(seconds) * 1000).to_integral_value(rounding=ROUND_HALF_UP))


def scheduled_vehicle_ids(routes):
    """Read explicit IDs and deterministic SUMO flow IDs without rewriting demand."""
    ids = [element.attrib["id"] for element in routes if element.tag in {"vehicle", "trip"}]
    for flow in routes.findall("flow"):
        attrs = flow.attrib
        if "probability" in attrs or attrs.get("period", "").startswith("exp("):
            raise SimulationError("Exact AV assignment requires deterministic demand")
        if "number" in attrs:
            count = int(attrs["number"])
        else:
            if "end" not in attrs or not ("period" in attrs or "vehsPerHour" in attrs):
                raise SimulationError("AV assignment requires a finite, explicit flow schedule")
            period = attrs.get("period")
            interval = _milliseconds(period if period is not None else Decimal(3600) / Decimal(attrs["vehsPerHour"]))
            length = _milliseconds(attrs["end"]) - _milliseconds(attrs.get("begin", "0"))
            if interval <= 0 or length < 0:
                raise SimulationError("Invalid flow interval")
            count = (length + interval - 1) // interval
        ids.extend(f"{attrs['id']}.{i}" for i in range(count))
    if not ids:
        raise SimulationError("AV assignment requires vehicle-level demand")
    return ids
