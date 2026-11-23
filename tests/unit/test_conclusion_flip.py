from hashlib import sha256

import pytest

from src.evaluation.av_benefit import effects
from src.evaluation.explorer import _plot_benefits
from src.evaluation.flip_detector import detect_flips, stability

THROUGHPUT = "throughput_veh_per_hour"
BASELINE = {THROUGHPUT: {"flip_threshold_2sigma": 10, "std_dev": 5}}


def benefit(calibration, penetration, value, missing=()):
    return {"calibration": calibration, "approach": "a", "penetration": penetration, "metric": THROUGHPUT,
            "mean": value, "ci95": [value - 1, value + 1] if value is not None else None,
            "missing_seeds": list(missing)}


@pytest.mark.parametrize("a,b,expected", [(7, -4, "flip"), (6, -4, "no_flip"), (15, 5, "no_flip"),
                                         (20, 0, "no_flip"), (-5, None, "insufficient_data")])
def test_frozen_flip_uses_strict_pairwise_gap_and_nonzero_opposite_signs(a, b, expected):
    comparison, = detect_flips([benefit("a", 25, a), benefit("b", 25, b)], BASELINE)
    assert comparison["status"] == expected
    assert len(comparison["flips"]) == (expected == "flip")


def test_partial_pair_estimates_cannot_be_reported_as_no_flip():
    values = [benefit("a", 25, 20, (3,)), benefit("b", 25, 15)]
    comparison, = detect_flips(values, BASELINE)
    assert comparison["status"] == "insufficient_data"
    assert not comparison["complete"]


def test_stability_for_identical_nonflat_benefits():
    values = [benefit(cal, p, m) for cal in ("a", "b") for p, m in ((25, 10), (50, 20))]
    result = stability(values, detect_flips(values, BASELINE), BASELINE)
    assert result["score"] == pytest.approx(100)
    assert result["full_rubric_score"] is None


def test_benefits_pair_by_seed_and_use_positive_travel_time_savings():
    rows = [
        {"calibration": "a", "approach": "a", "penetration": level, "seed": seed,
         "id": f"{level}_{seed}", "status": "COMPLETE",
         "metrics": {"travel_time": {"mean": {"value": value}}}}
        for level, seed, value in [(0, 1, 30), (0, 2, 50), (25, 1, 25), (25, 2, 47)]
    ]
    result = next(row for row in effects(rows, ["a"], [1, 2, 3])
                  if (row["approach"], row["penetration"], row["metric"]) == ("a", 25, "mean_travel_time"))
    assert result["mean"] == 4
    assert result["missing_seeds"] == [3]
    assert [pair["effect"] for pair in result["pairs"]] == [5, 3]


def test_plot_exports_both_formats_reproducibly(tmp_path):
    report = {"calibrations": ["a"], "benefits": [benefit("a", 25, 20), benefit("a", 50, 10)]}
    def hashes():
        return {p.suffix: sha256(p.read_bytes()).hexdigest() for p in tmp_path.glob("*")}
    _plot_benefits(tmp_path, report)
    previous = hashes()
    assert previous.keys() == {".png", ".pdf"}
    _plot_benefits(tmp_path, report)
    assert hashes() == previous
