"""Frozen conclusion flips and stability scoring for measured AV benefits."""

import json
from collections import defaultdict
from itertools import combinations
from math import isclose, isfinite
from pathlib import Path
from statistics import mean, stdev, variance

from scipy.stats import kendalltau

from scripts.verify_frozen import main as verify_frozen
from src.common.errors import SimulationError
from src.evaluation.av_benefit import BENEFITS

BASELINE = Path("docs/00_requirements/baseline_variability.json")
WEIGHTS = {"variance_ratio": .40, "flip_detection": .35, "rank_order": .15, "magnitude": .10}


def frozen_variability(dataset):
    if verify_frozen() != 0:
        raise SimulationError("Frozen rubric or variability verification failed")
    baseline = json.loads(BASELINE.read_bytes())
    if baseline["dataset_id"] != dataset or not baseline["passed"]:
        raise SimulationError(f"Matching frozen baseline unavailable for {dataset}")
    selected = {metric: baseline["variability"][metric] for metric in BENEFITS}
    for metric, row in selected.items():
        if (not isfinite(row["std_dev"]) or row["std_dev"] < 0
                or not isclose(row["flip_threshold_2sigma"], 2 * row["std_dev"], rel_tol=1e-14)):
            raise SimulationError(f"Frozen threshold disagrees with the rubric for {metric}")
    return selected


def category(value):
    return "improvement" if value > 0 else "degradation" if value < 0 else "neutral"


def detect_flips(benefits, baseline):
    groups = defaultdict(list)
    for row in benefits:
        groups[row["approach"], row["penetration"], row["metric"]].append(row)
    output = []
    for (approach, penetration, metric), rows in sorted(groups.items()):
        threshold = baseline[metric]["flip_threshold_2sigma"]
        valid = [row for row in rows if row["mean"] is not None and not row["missing_seeds"]]
        disagreements, flips = [], []
        for a, b in combinations(valid, 2):
            gap = abs(a["mean"] - b["mean"])
            if category(a["mean"]) != "neutral" and category(b["mean"]) != "neutral" and a["mean"] * b["mean"] < 0:
                pair = {"calibrations": [a["calibration"], b["calibration"]], "effects": [a["mean"], b["mean"]],
                        "ci95": [a["ci95"], b["ci95"]], "magnitude": gap}
                disagreements.append(pair)
                if gap > threshold:
                    flips.append(pair)
        sufficient = len(valid) >= 2 and len(valid) == len(rows)
        output.append({"approach": approach, "penetration": penetration, "metric": metric,
                       "threshold": threshold, "status": ("flip" if flips else "no_flip") if sufficient else "insufficient_data",
                       "complete": sufficient, "flips": flips, "disagreements": disagreements,
                       "warnings": ["Calibration profiles disagree on the direction of the AV effect."] if disagreements else [],
                       "conclusions": {row["calibration"]: category(row["mean"]) if row in valid else "insufficient_data"
                                       for row in rows}})
    return output


def stability(benefits, comparisons, baseline):
    """Score the two measured benefit metrics using the frozen component formulas."""
    if not comparisons or not all(row["complete"] for row in comparisons):
        return {"status": "insufficient_data", "score": None}
    grouped = defaultdict(list)
    ranks = defaultdict(dict)
    for row in benefits:
        grouped[row["metric"], row["penetration"]].append(row["mean"])
        ranks[row["metric"], row["calibration"]][row["penetration"]] = row["mean"]
    variance_scores, magnitude_scores, taus = [], [], []
    for (metric, _), means in grouped.items():
        seed_variance = baseline[metric]["std_dev"] ** 2
        if seed_variance:
            variance_scores.append(max(0, 100 * (1 - variance(means) / seed_variance / 3)))
        average = abs(mean(means))
        if average:
            magnitude_scores.append(max(0, 100 * (1 - stdev(means) / average / .5)))
    for metric in baseline:
        profiles = [rank for (name, _), rank in ranks.items() if name == metric]
        for left, right in combinations(profiles, 2):
            if left.keys() != right.keys():
                continue
            levels = sorted(left)
            tau = kendalltau([left[level] for level in levels], [right[level] for level in levels]).statistic
            if isfinite(tau):
                taus.append(float(tau))
    components = {
        "variance_ratio": mean(variance_scores) if variance_scores else None,
        "flip_detection": 100 * (1 - sum(row["status"] == "flip" for row in comparisons) / len(comparisons)),
        "rank_order": 100 * (mean(taus) + 1) / 2 if taus else None,
        "magnitude": mean(magnitude_scores) if magnitude_scores else None,
    }
    score = sum(components[name] * weight for name, weight in WEIGHTS.items()) if None not in components.values() else None
    return {"status": "measured_metrics_only" if score is not None else "insufficient_data",
            "score": score, "components": components, "full_rubric_score": None,
            "missing_metric": "violation rate"}
