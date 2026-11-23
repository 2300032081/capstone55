"""AV benefit relative to the paired 0% run."""

from itertools import product
from math import isfinite, sqrt
from statistics import mean, stdev

from scipy.stats import t

from src.simulation.av.assignment import PENETRATION_LEVELS

# Express both metrics in benefit units, so positive means improvement.
BENEFITS = {
    "throughput_veh_per_hour": ("throughput", "veh_per_hour", 1),
    "mean_travel_time": ("travel_time", "mean", -1),
}


def effects(rows, calibration_ids, seeds, *, metrics=None):
    cells = {(r["calibration"], r["approach"], r["penetration"], r["seed"]): r for r in rows}
    results = []
    for calibration, approach, level, (metric, (group, name, direction)) in product(
        calibration_ids, ("a", "b"), PENETRATION_LEVELS[1:], (BENEFITS if metrics is None else metrics).items()
    ):
        pairs, missing = [], []
        for seed in seeds:
            paired = [cells.get((calibration, approach, p, seed)) for p in (0, level)]
            if any(row is None or row["status"] != "COMPLETE" for row in paired):
                missing.append(seed)
                continue
            baseline, experiment = (row["metrics"].get(group, {}).get(name, {}).get("value") for row in paired)
            if any(value is None or not isfinite(value) for value in (baseline, experiment)):
                missing.append(seed)
                continue
            pairs.append({"seed": seed, "effect": direction * (experiment - baseline),
                          "baseline_cell": paired[0]["id"], "av_cell": paired[1]["id"]})
        values = [pair["effect"] for pair in pairs]
        center = mean(values) if values else None
        half = float(t.ppf(0.975, len(values) - 1)) * stdev(values) / sqrt(len(values)) if len(values) > 1 else None
        results.append({"calibration": calibration, "approach": approach, "penetration": level,
                        "metric": metric, "mean": center, "n_pairs": len(values), "missing_seeds": missing,
                        "ci95": [center - half, center + half] if half is not None else None, "pairs": pairs})
    return results
