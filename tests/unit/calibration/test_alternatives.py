"""Boundary cases for approved alternative-selection rules and diagnostic probes."""

from copy import deepcopy
from dataclasses import replace
import itertools
import json
from pathlib import Path
from types import SimpleNamespace

import optuna
import pytest
import yaml

from src.calibration.alternative_engine import AlternativeConfig, AlternativeEngine
from src.calibration.analysis import analyze_profiles, objective_direction_probe, select_profiles
from src.calibration.sensitivity_check import DEFAULT_BOUNDS


BOUNDS = {"x": (0, 4), "y": (-1, 1)}
GATE = {"parameters": {
    "x": {"status": "IDENTIFIABLE", "metric_spans": {"flow": 12.0}},
    "y": {"status": "NON_IDENTIFIABLE", "metric_spans": {"flow": 0.0}},
}}


def candidate(study, trial, score, x, y=0, status="COMPLETE"):
    return {"calibration_id": study, "trial": trial, "status": status,
            "params": {"x": x, "y": y}, "fit_score": score}


def test_selection_boundaries_and_exclusion_reasons():
    rows = [
        candidate("s1", 0, 85, 0), candidate("s2", 0, 85, 0),
        candidate("s1", 1, 80, 1), candidate("s1", 2, 80, 2),
        candidate("s1", 3, 79.99999, 3), candidate("s1", 4, None, 4, status="FAIL"),
        candidate("s1", 5, 83, 0.999999), candidate("s1", 6, float("nan"), 3),
    ]
    selected, rejected = select_profiles(rows, BOUNDS)
    assert [row["trial"] for row in selected] == [0, 1, 2]
    assert all(row["calibration_id"] == "s1" for row in selected)
    assert [row["reason"] for row in rejected] == [
        "below fit cutoff", "evaluation incomplete, failed, or undefined", "too close to selected profile",
        "evaluation incomplete, failed, or undefined", "too close to selected profile",
    ]


def test_similarity_is_anchored_to_best_and_distance_is_pairwise():
    rows = [
        candidate("s1", 0, 95, 0), candidate("s1", 1, 92, 2),
        candidate("s1", 2, 91, 2.1), candidate("s1", 3, 90, 2.6, 0.4),
        candidate("s1", 4, 89.999, 4),
    ]
    report = analyze_profiles(rows, BOUNDS, GATE)
    assert [row["trial"] for row in report["accepted"]] == [0, 1, 3]
    assert [row["reason"] for row in report["rejected"]] == [
        "too close to selected profile", "outside similar-fit band",
    ]
    assert len(report["pairwise"]) == 3
    assert min(pair["distance"] for pair in report["pairwise"]) >= 0.25
    assert max(pair["fit_gap"] for pair in report["pairwise"]) == 5
    assert report["spread"]["x"]["normalized_range"] == pytest.approx(0.65)
    assert len(report["accepted_parameter_correlations"]) == 1
    assert report["ofat_sensitivity"]["y"]["status"] == "NON_IDENTIFIABLE"


@pytest.mark.parametrize(("nt1", "count", "flag", "target"), [
    (False, 3, False, True), (True, 3, True, True), (True, 2, True, False),
    (True, 1, False, False), (True, 0, False, False),
])
def test_nt1_flag_and_three_profile_target(nt1, count, flag, target):
    rows = [candidate("s", i, 93, i) for i in range(count)]
    report = analyze_profiles(rows, BOUNDS, GATE, nt1=nt1)
    assert report["underdetermined"] is flag
    assert report["target_met"] is target
    assert report["accepted_parameter_correlations"] == []


def test_selection_and_report_reproduce_under_input_permutation():
    rows = [candidate("b", 1, 92, 0), candidate("a", 2, 92, 0), candidate("a", 0, 92, 0),
            candidate("a", 3, 90, 1)]
    oracle = analyze_profiles(rows, BOUNDS, GATE, nt1=True)
    for permutation in itertools.permutations(rows):
        assert analyze_profiles(permutation, BOUNDS, GATE, nt1=True) == oracle
    assert [(row["calibration_id"], row["trial"]) for row in oracle["accepted"]] == [("a", 0), ("a", 3)]


class ProbeEvaluator:
    """Record evaluations and verify the probe holds the seed and other inputs fixed."""

    bounds = BOUNDS
    calibration_id = "original_study"
    config = SimpleNamespace(objective_id="flow_only")

    def __init__(self, directory, fail):
        self.storage_dir = directory
        self.fail = fail
        self.calls = []

    def _load_reference(self, study, timeout):
        assert study.user_attrs["reference_manifest"]

    def _measure_trial(self, params, seed, timeout):
        self.calls.append((deepcopy(params), seed))
        success = not (self.fail and params["x"] == 3)
        return SimpleNamespace(success=success, error_message="SUMO failed", output_dir=self.storage_dir)

    def _score_trial(self, manifest):
        return 0.14, 91.0, {}


@pytest.mark.parametrize("fail", [False, True])
def test_direction_probe_records_same_seed_and_reuses_completed_evidence(tmp_path, fail):
    engine = ProbeEvaluator(tmp_path, fail)
    reference = tmp_path / "reference.json"
    reference.write_text(json.dumps({"seed": 42}), encoding="utf-8")
    args = (engine, reference, {"x": 2, "y": 0}, "x", [1, 3], 555)
    first = objective_direction_probe(*args)
    assert objective_direction_probe(*args) == first
    assert engine.calls == [({"x": 1, "y": 0}, 555), ({"x": 3, "y": 0}, 555)]
    assert engine.calibration_id == "original_study"
    if fail:
        assert first["objective_span"] is None
        assert first["identical_loss_at_sampled_values"] is None
        assert first["runs"][1]["error"] == "SUMO failed"
    else:
        assert first["objective_span"] == 0.0
        assert first["identical_loss_at_sampled_values"] is True


def test_alternative_starts_resumed_trials_and_ids(tmp_path):
    defaults = {row["name"]: row["default"] for row in yaml.safe_load(Path(DEFAULT_BOUNDS).read_bytes())["parameters"]}
    starts = (defaults, dict(defaults, tau=1.25))
    config = AlternativeConfig("sumo_example", "flow_only", DEFAULT_BOUNDS, 77, 7, starting_points=starts)
    calls = []

    class ControlledEngine(AlternativeEngine):
        def require_gate(self):
            return {}

        def _load_reference(self, study, timeout):
            pass

        def _measure_trial(self, params, sim_seed, timeout):
            calls.append(sim_seed)
            return SimpleNamespace(success=True, run_id=str(sim_seed), params=params)

        def _score_trial(self, manifest):
            return manifest.params["tau"], 91.0, {"fit_components": {}}

    def run(engine):
        engine.optimize()
        trials = optuna.load_study(study_name=engine.calibration_id, storage=engine.storage_url).trials
        return [(t.params, t.value, t.user_attrs["sim_seed"]) for t in trials]

    uninterrupted = run(ControlledEngine(config, tmp_path / "uninterrupted"))
    first = run(ControlledEngine(replace(config, budget=3), tmp_path / "resumed"))
    repeated = run(ControlledEngine(config, tmp_path / "resumed"))
    assert len(calls) == 14
    assert repeated == uninterrupted
    assert first == repeated[:3]
    assert [row[0] for row in first[:2]] == list(starts)
    assert len({config.compute_id(), replace(config, starting_points=tuple(reversed(starts))).compute_id(),
                replace(config, seed=78).compute_id(), replace(config, synthetic_reference=defaults).compute_id()}) == 4
