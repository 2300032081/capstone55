import json
from types import SimpleNamespace

import pandas as pd
import pytest

from src.common.errors import SimulationError
from src.evaluation import ngsim_validation as validation


def test_agreement_needs_every_required_metric_in_a_window():
    values = dict.fromkeys(validation.METRICS, 5.0)
    intervals = {name: [4.0, 6.0] for name in values}
    observed = [{"window": 1, "observed": values, "ci95": intervals},
                {"window": 2, "observed": values, "ci95": intervals}]
    missed = {**values, "lane_6_mean_speed_m_s": 7.0}
    result = validation.agreement(observed, [[values, missed]] * 3)
    assert result["agreement_percent"] == 50
    assert result["windows"][0]["agreement"] is True
    assert result["windows"][1]["agreement"] is False


def test_agreement_is_undefined_for_incomplete_seeds_or_metrics():
    values = dict.fromkeys(validation.METRICS, 5.0)
    intervals = {name: [4.0, 6.0] for name in values}
    observed = [{"window": 1, "observed": values, "ci95": intervals}]
    assert validation.agreement(observed, [[values]] * 2)["agreement_percent"] is None
    missing = {**values, "mean_headway_seconds": None}
    assert validation.agreement(observed, [[missing]] * 3)["agreement_percent"] is None


def test_missing_interval_does_not_hide_a_measured_failure():
    values = dict.fromkeys(validation.METRICS, 5.0)
    intervals = {name: [4.0, 6.0] for name in values}
    intervals["mean_headway_seconds"] = None
    observed = [{"window": 1, "observed": values, "ci95": intervals}]
    missed = {**values, "lane_6_mean_speed_m_s": 9.0}
    result = validation.agreement(observed, [[missed]] * 3)
    assert result["agreement_percent"] == 0
    cell = result["windows"][0]["metrics"]
    assert cell["mean_headway_seconds"]["agreement"] is None
    assert cell["lane_6_mean_speed_m_s"]["agreement"] is False


def test_holdout_read_requires_saved_closure_before_loading_parquet(tmp_path, monkeypatch):
    monkeypatch.setattr(validation, "ROOT", tmp_path)

    def forbidden(*args, **kwargs):
        pytest.fail("Read observations with no saved calibration closure")

    monkeypatch.setattr(pd, "read_parquet", forbidden)
    with pytest.raises(FileNotFoundError):
        validation._read_holdout({"start_ms": 0, "end_exclusive_ms": 660000}, tmp_path / "observations.parquet")


def test_failed_calibration_cannot_open_holdout(tmp_path):
    folder = tmp_path / "boundary_calibration"
    folder.mkdir()
    report = folder / "report.json"
    report.write_text(json.dumps({"status": "FAIL", "dataset": validation.DATASET}))
    (folder / "latest_hov.json").write_text(json.dumps({"status": "FAIL", "report": str(report)}))
    with pytest.raises(SimulationError, match="confirmed"):
        validation._closed_inputs(SimpleNamespace(output_base_dir=tmp_path), "best")
