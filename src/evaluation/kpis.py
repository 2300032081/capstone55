"""Calculate acceptance KPIs using the approved evidence and denominators."""

from collections import Counter, defaultdict
from math import isfinite
from statistics import mean

from src.calibration.objectives import ACCEPTABLE_FIT_THRESHOLD
from src.evaluation.ngsim_validation import DELTA_PP, kpi3_result


def finding(status, value=None, detail="", evidence=()):
    return {"status": status, "value": value, "detail": detail, "evidence": list(map(str, evidence))}


def calibration_fit(confirmation_runs):
    scores = [row["fit_score"] for row in confirmation_runs]
    seeds = {row["seed"] for row in confirmation_runs}
    if (len(seeds) < 2 or len(scores) != len(seeds)
            or any(row["status"] != "COMPLETE" for row in confirmation_runs)
            or any(score is None or not isfinite(score) or not 0 <= score <= 100 for score in scores)):
        return finding("BLOCKED", detail="Complete training scores from distinct seeds are required.")
    value = mean(scores)
    return finding("PASS" if value >= ACCEPTABLE_FIT_THRESHOLD else "FAIL", value, "Mean training fit out of 100.")


def conclusion_stability(complete_scores):
    if not complete_scores or any(score is None or not isfinite(score) for score in complete_scores.values()):
        return finding("BLOCKED", detail="The complete frozen rubric, including the safety rate, is unavailable.")
    return finding("PASS" if min(complete_scores.values()) >= 80 else "FAIL", complete_scores,
                   "Full stability rubric out of 100 for each evaluated AV approach.")


def independent_agreement(groups):
    result = kpi3_result(groups)
    return finding(result["status"], result, "Frozen holdout agreement against baseline plus three percentage points.")


def recovery_outcome(event):
    """Require a full ten-second post-fault record before crediting recovery."""
    checks = (event["collision"], event["fallback"], event["safe_following_distance"], event["loss_of_control"])
    if checks[0] is True or checks[2] is False or checks[3] is True:
        return False
    ttc = event["minimum_ttc_seconds"]
    if ttc is not None and ttc <= 3:
        return False
    if (event["observed_seconds"] < 10 or None in checks
            or (ttc is None and not event.get("ttc_observed", False))):
        return None
    return checks[1]


def safe_recovery(baseline, av_events):
    counts = defaultdict(Counter)
    rates = []
    for events in (baseline, av_events):
        outcomes = [recovery_outcome(event) for event in events]
        rates.append(100 * sum(outcomes) / len(outcomes) if outcomes and None not in outcomes else None)
        for event, outcome in zip(events, outcomes):
            counts[(event["fault_type"], event["penetration"])][str(outcome)] += 1
    if None in rates:
        return finding("BLOCKED", detail="Measured 0% and AV fault responses with complete telemetry are required.")
    return finding("PASS" if rates[1] - rates[0] >= DELTA_PP else "FAIL",
                   {"baseline_percent": rates[0], "av_percent": rates[1], "gain_pp": rates[1] - rates[0],
                    "by_fault_and_penetration": [{"fault": fault, "penetration": level, "outcomes": counts[fault, level]}
                                                 for fault, level in sorted(counts)]})


def violation_reasons(*, collision, ttc, acceleration, headway, speed):
    return [reason for reason, found in (
        ("collision", collision),
        ("critical_ttc", ttc is not None and ttc < 1.5),
        ("emergency_braking", acceleration is not None and acceleration < -6),
        ("unsafe_headway", headway is not None and speed is not None and headway < .5 and speed > 20),
    ) if found]


def safety_envelope(events, vehicle_km, *, complete):
    """Count each consolidated violation once and normalize when mileage exists."""
    identities = {(row["scenario"], row["vehicle"], row["start_seconds"]) for row in events}
    count = len(identities)
    rate = count * 1000 / vehicle_km if vehicle_km is not None and vehicle_km > 0 else None
    status = "FAIL" if count else "PASS" if complete and rate is not None else "BLOCKED"
    value = {"events": count, "vehicle_km": vehicle_km, "rate_per_1000_vehicle_km": rate} if count or complete else None
    detail = ("Complete collision, TTC, braking, headway and mileage evidence is required."
              if status == "BLOCKED" else "Collision, critical TTC, emergency braking and high-speed short headway.")
    return finding(status, value, detail)
