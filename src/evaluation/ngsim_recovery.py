"""Run paired human-driver and AV recovery trials on recorded I-80 demand."""

from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
from random import Random

import libsumo as api  # Load SUMO's native libraries before pandas loads Arrow.

from src.calibration.engine import study_lock
from src.common.errors import SimulationError
from src.evaluation.kpis import safe_recovery
from src.evaluation.ngsim_av_stability import prepare_case, profiles_from_archive
from src.evaluation.oracle import CarFollowingParams, minimum_safe_following_distance
from src.evaluation.validation import audit_i80, read_json
from src.experiments.matrix import file_hash, verify_prerequisites, write_json
from src.simulation.av.approach_b import SPEED_MODE
from src.simulation.av.assignment import assign_vehicles
from src.simulation.av.scenario import scenario_options


ROOT = Path("results/ngsim_i80/recovery")
FAULTS = ("sensor_dropout", "communication_loss", "localization_error")
SEEDS = (45, 46, 47)
PENETRATION = 25
HORIZON = 10


def fault_inputs(vehicle_id, kind, age):
    return {"range_sensor_available": kind != "sensor_dropout",
            "heartbeat_age_seconds": float(age) if kind == "communication_loss" else 0.0,
            "reported_lane": "outside_route" if kind == "localization_error" else api.vehicle.getLaneID(vehicle_id)}


def identify_fault(signals, actual_lane):
    if not signals["range_sensor_available"]:
        return "sensor_dropout"
    if signals["heartbeat_age_seconds"] >= 1:
        return "communication_loss"
    if signals["reported_lane"] != actual_lane:
        return "localization_error"
    return None


def gap_and_ttc(car, speed):
    leader = api.vehicle.getLeader(car, 150.0)
    if not leader or not leader[0]:
        return None, None, None
    lead, separation = leader
    gap = separation + api.vehicle.getMinGap(car)
    closing = speed - api.vehicle.getSpeed(lead)
    return lead, gap, max(0, gap) / closing if closing > 0 else None


def choose_target(assignment, params):
    vehicle = api.vehicle
    for car in sorted(vehicle.getIDList()):
        if (assignment.get(car) != "AV" or vehicle.getRoadID(car) != "approach"
                or vehicle.getLanePosition(car) > 60):
            continue
        speed = vehicle.getSpeed(car)
        lead, gap, ttc = gap_and_ttc(car, speed)
        min_gap = minimum_safe_following_distance(speed, params).value
        if (speed >= 5 and lead and assignment.get(lead) == "HV" and api.vehicle.getSpeed(lead) >= 3
                and gap >= min_gap and (ttc is None or ttc > 3)):
            return {"vehicle": car, "leader": lead, "speed": speed, "gap": gap,
                    "time": api.simulation.getTime(), "leader_speed": vehicle.getSpeed(lead)}
    return None


def activate_current(model):
    cars = api.vehicle
    for car in sorted(cars.getIDList()):
        if model.assignment[car] == "AV":
            cars.setType(car, model.av_types[cars.getTypeID(car)])
            cars.setSpeedMode(car, SPEED_MODE)
            model.applied.append(car)
            model.active.add(car)


def pair(job):
    source, params, kind, seed = job
    observations = {}
    for group in ("baseline", "av"):
        observations[group] = simulate(source, params, kind, seed, group)
    before = [entry["initial_state"] for entry in observations.values()]
    matched = before[0] is not None and before[0] == before[1]
    print(f"{kind}, seed {seed}: {'matched' if matched else 'unmatched'}", flush=True)
    return {"fault": kind, "seed": seed, "matched": matched, "groups": observations}


def simulate(source, params, kind, seed, group):
    level = PENETRATION if group == "av" else 0
    folder = ROOT / f"{kind}_{seed}_{group}"
    model = prepare_case(folder, source, "b", level, seed)
    # Assign eligible subjects from the same prospective cohort in both runs.
    cohort = assign_vehicles(model.assignment, PENETRATION, seed)
    controller_params = scenario_options(f"av_b_{PENETRATION}")[2]["controller"]
    earliest = Random(f"ngsim-i80:{kind}:{seed}").randrange(85, 136)
    log = folder / "sumo.log"
    api.start(["sumo", "-c", str(folder / "i80.sumocfg"), "--seed", str(seed), "--no-step-log", "true",
               "--log", str(log.resolve()), "--collision-output", str((folder / "collisions.xml").resolve())])
    initial = None
    trace = []
    detected = None
    collision = False
    lost = False
    try:
        while api.simulation.getTime() < earliest + 15:
            api.simulationStep()
            if api.simulation.getTime() >= earliest:
                initial = choose_target(cohort, params)
                if initial is not None:
                    break
        if initial is not None:
            car = initial["vehicle"]
            # Apply exactly the same physical lead-vehicle stimulus in the matched run.
            api.vehicle.slowDown(initial["leader"], max(0, initial["leader_speed"] - 3), 2.0)
            if level:
                activate_current(model)
                model.active.discard(car)
            for frame in range(HORIZON * 10 + 1):
                seconds = api.simulation.getTime()
                if frame > 0 and level:
                    model.after_step(api)
                collision |= bool(api.simulation.getCollidingVehiclesIDList())
                if car not in api.vehicle.getIDList():
                    lost = car in api.simulation.getStartingTeleportIDList()
                    break
                speed = api.vehicle.getSpeed(car)
                _, gap, ttc = gap_and_ttc(car, speed)
                trace.append({"time": seconds, "speed": speed, "gap_m": gap, "ttc_seconds": ttc,
                              "safe_gap_m": minimum_safe_following_distance(speed, params).value})
                if level:
                    age = seconds - initial["time"]
                    signals = fault_inputs(car, kind, age)
                    detected = identify_fault(signals, api.vehicle.getLaneID(car))
                    trace[-1]["signals"] = signals
                    trace[-1]["detected_fault"] = detected
                    if detected:
                        target = max(0.0, speed - controller_params["max_decel"] * api.simulation.getDeltaT())
                        api.vehicle.setSpeed(car, target)
                        trace[-1]["fallback_speed_command"] = target
                    else:
                        model.acc.apply(api.vehicle, car, api.simulation.getDeltaT())
                if frame < HORIZON * 10:
                    api.simulationStep()
    finally:
        api.close()
    duration = round(trace[-1]["time"] - trace[0]["time"], 3) if trace else 0
    ttcs = [point["ttc_seconds"] for point in trace if point["ttc_seconds"] is not None]
    slowed = initial is not None and bool(trace) and min(point["speed"] for point in trace) <= initial["speed"] - 1
    record = {"fault_type": kind, "penetration": level, "observed_seconds": duration, "collision": collision,
              "fallback": bool(slowed and (not level or detected == kind)),
              "safe_following_distance": all(point["gap_m"] is None or point["gap_m"] >= point["safe_gap_m"]
                                             for point in trace) if trace else None,
              "loss_of_control": lost, "minimum_ttc_seconds": min(ttcs) if ttcs else None,
              "ttc_observed": bool(trace), "initial_state": initial,
              "telemetry": str(folder / "telemetry.json"), "log": str(log)}
    write_json(folder / "telemetry.json", {"event": record, "trace": trace})
    return record


def run(workers):
    verify_prerequisites()
    audit_i80()
    ROOT.mkdir(parents=True, exist_ok=True)
    with study_lock(ROOT / "run.lock"):
        source = profiles_from_archive()["reference"]
        closure = read_json("results/ngsim_i80/validation/calibration_closure.json")
        p = closure["parameters"]
        params = CarFollowingParams(p["tau"], 29.06, p["accel"], p["decel"], p["minGap"], 5.0, p["sigma"])
        plan = {"dataset": "ngsim_i80", "seeds": list(SEEDS), "faults": list(FAULTS), "av_percent": PENETRATION,
                "horizon_seconds": HORIZON, "inputs": str(source),
                "input_hashes": {name: file_hash(Path(source) / name) for name in
                                 ("network.net.xml", "routes.rou.xml", "boundary.add.xml", "i80.sumocfg")},
                "design": "Same pre-fault human traffic state and shared lead slowdown. Compare the native human "
                          "response with the 25% AV cohort enabled at onset and one subject's faulted ACC input.",
                "faults_are_simulated": True,
                "shared_fallback_response": "Measured speed decreases at least 1 m/s. AV also detects the fault "
                                            "and issues fallback commands; 0% retains SUMO human driving.",
                "eligibility": "Seeded start from 85 to 135 seconds, first eligible matched follower within 15 s, "
                               "initially on the approach with a human leader and the approved following margin.",
                "limitation": "Sensor, heartbeat and localization faults are injected at a test interface. "
                              "This measures the simulated fallback, once the relevant fault becomes detectable."}
        protocol = ROOT / "protocol.json"
        if protocol.exists() and read_json(protocol) != plan:
            raise SimulationError("The recovery protocol changed")
        if not protocol.exists():
            write_json(protocol, plan)
        with ProcessPoolExecutor(max_workers=workers) as pool:
            pairs = list(pool.map(pair, ((source, params, kind, seed) for kind, seed in product(FAULTS, SEEDS))))
        if all(row["matched"] for row in pairs):
            result = safe_recovery(*([row["groups"][name] for row in pairs] for name in ("baseline", "av")))
        else:
            result = safe_recovery([], [])
            result["detail"] = "Some seeded cases did not produce an identical usable pre-fault pair."
        write_json(ROOT / "report.json", {"dataset": "ngsim_i80", "is_synthetic": False,
                                         "protocol": str(protocol), "pairs": pairs, "result": result})
        print(result, flush=True)
        return result


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=4)
    run(parser.parse_args().workers)
