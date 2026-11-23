"""Compare calibration profiles using the frozen Prompt 9 selection rule."""

from copy import copy
import hashlib
from itertools import combinations
import json
from math import isfinite, sqrt
from pathlib import Path
from types import SimpleNamespace
from xml.etree.ElementTree import ParseError

import numpy as np

from src.calibration.engine import study_lock
from src.calibration.objectives import ACCEPTABLE_FIT_THRESHOLD
from src.calibration.sensitivity_check import CalibrationError
from src.common.errors import Robo28Error

FIT_TOLERANCE = 5.0
MIN_DISTANCE = 0.25
MIN_PROFILES = 3


def normalized_distance(first, second, bounds):
    return sqrt(sum(((first[name] - second[name]) / (high - low)) ** 2
                    for name, (low, high) in bounds.items()))


def objective_direction_probe(engine, reference_manifest, params, parameter, values, seed):
    """Measure the objective at fixed-seed, one-parameter perturbations."""
    values = list(values)
    if len(values) < 2 or len(values) != len(set(values)):
        raise CalibrationError("A direction probe requires at least two distinct values")
    if parameter not in engine.bounds or set(params) != set(engine.bounds):
        raise CalibrationError("A direction probe requires a complete profile and a known parameter")
    profiles = [dict(params, **{parameter: value}) for value in values]
    if any(not lo <= profile[key] <= hi for profile in profiles for key, (lo, hi) in engine.bounds.items()):
        raise CalibrationError("Direction probe outside configured bounds")
    reference_bytes = Path(reference_manifest).read_bytes()
    if seed == json.loads(reference_bytes)["seed"]:
        raise CalibrationError("Direction probes require a different seed from the reference")
    context = {
        "study": engine.calibration_id, "objective_id": engine.config.objective_id,
        "reference_manifest": str(reference_manifest), "reference_sha256": hashlib.sha256(reference_bytes).hexdigest(),
        "seed": seed, "parameter": parameter, "profiles": profiles,
    }
    key = hashlib.sha256(json.dumps(context, sort_keys=True).encode()).hexdigest()[:16]
    probe = copy(engine)
    probe.calibration_id = f"direction_probe_{key}"
    # Read the group's existing reference directly without updating an Optuna study.
    probe.shared_reference_manifest = None
    output = probe.storage_dir / f"{probe.calibration_id}.json"
    probe.access_log = output.with_suffix(".jsonl")
    with study_lock(output.with_suffix(".lock")):
        report = json.loads(output.read_bytes()) if output.exists() else dict(context, runs=[])
        pending = profiles[len(report["runs"]):]
        if pending:
            probe._load_reference(SimpleNamespace(user_attrs={"reference_manifest": str(reference_manifest)}), 120)
        for profile in pending:
            row = {"params": profile, "seed": seed, "manifest": None, "objective": None, "fit_score": None}
            try:
                manifest = probe._measure_trial(profile, seed, 120)
                row["manifest"] = str(Path(manifest.output_dir) / "manifest.json")
                if not manifest.success:
                    raise CalibrationError(manifest.error_message)
                row["objective"], row["fit_score"], _ = probe._score_trial(manifest)
                row["status"] = "COMPLETE"
            except (OSError, ValueError, ParseError, Robo28Error) as error:
                row.update(status="FAILED", error=str(error))
            report["runs"].append(row)
            losses = [run["objective"] for run in report["runs"] if run["status"] == "COMPLETE"]
            complete = len(losses) == len(profiles)
            report["objective_span"] = max(losses) - min(losses) if complete else None
            report["identical_loss_at_sampled_values"] = report["objective_span"] == 0 if complete else None
            temp = output.with_suffix(".tmp")
            temp.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
            temp.replace(output)
    return report


def select_profiles(candidates, bounds):
    accepted, rejected, eligible = [], [], []
    for candidate in candidates:
        score = candidate["fit_score"]
        if candidate["status"] != "COMPLETE" or score is None or not isfinite(score):
            rejected.append({**candidate, "reason": "evaluation incomplete, failed, or undefined"})
        elif score < ACCEPTABLE_FIT_THRESHOLD:
            rejected.append({**candidate, "reason": "below fit cutoff"})
        else:
            eligible.append(candidate)
    eligible.sort(key=lambda row: (-row["fit_score"], row["calibration_id"], row["trial"]))
    for candidate in eligible:
        if eligible[0]["fit_score"] - candidate["fit_score"] > FIT_TOLERANCE:
            rejected.append({**candidate, "reason": "outside similar-fit band"})
        elif any(normalized_distance(candidate["params"], row["params"], bounds) < MIN_DISTANCE
                 for row in accepted):
            rejected.append({**candidate, "reason": "too close to selected profile"})
        else:
            accepted.append(candidate)
    rejected.sort(key=lambda row: (row["calibration_id"], row["trial"]))
    return accepted, rejected


def analyze_profiles(candidates, bounds, gate, *, nt1=False):
    accepted, rejected = select_profiles(candidates, bounds)
    distances = [
        {"a": [a["calibration_id"], a["trial"]], "b": [b["calibration_id"], b["trial"]],
         "distance": normalized_distance(a["params"], b["params"], bounds),
         "fit_gap": abs(a["fit_score"] - b["fit_score"])}
        for a, b in combinations(accepted, 2)
    ]
    columns = {name: [row["params"][name] for row in accepted] for name in bounds}
    spread = {name: {"min": min(values), "max": max(values),
                     "normalized_range": (max(values) - min(values)) / (bounds[name][1] - bounds[name][0])}
              for name, values in columns.items() if values}
    correlations = [
        {"a": a, "b": b, "pearson": float(np.clip(np.corrcoef(columns[a], columns[b])[0, 1], -1, 1))}
        for a, b in combinations(bounds, 2)
        if len(accepted) >= 3 and spread[a]["normalized_range"] and spread[b]["normalized_range"]
    ]
    return {
        "accepted": accepted, "rejected": rejected, "pairwise": distances, "spread": spread,
        "accepted_parameter_correlations": correlations,
        "ofat_sensitivity": {name: {"status": entry["status"], "metric_spans": entry["metric_spans"]}
                             for name, entry in gate["parameters"].items()},
        "target_met": len(accepted) >= MIN_PROFILES,
        "underdetermined": nt1 and len(accepted) >= 2,
    }
