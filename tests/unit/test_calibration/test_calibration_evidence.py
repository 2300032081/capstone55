from unittest.mock import Mock

import numpy as np
import pandas as pd
import pytest

from src.calibration.mapping import MappingConfig, ObservationMapping, validate_units_consistency
from src.calibration.objectives import calibration_fit_score, multi_metric_objective
from src.calibration.observations import load_calibration_observations
from src.data.split import HeldOutAccessError


def test_calibration_guard_rejects_validation_before_reading():
    adapter = Mock()
    adapter.observations.return_value = pd.DataFrame({"flow": [12]})
    for split in ("validation", "held-out", "all"):
        with pytest.raises(HeldOutAccessError):
            load_calibration_observations(adapter, split=split)
    adapter.observations.assert_not_called()
    assert load_calibration_observations(adapter)["flow"].tolist() == [12]
    adapter.observations.assert_called_once_with(split="calibration")


def test_known_units_for_a_different_quantity_are_rejected():
    observation = ObservationMapping(
        name="count", observed_quantity="traffic_flow", units="m/s", location="lane",
        detector_id="loop", interval_seconds=300, aggregation="count",
        simulated_counterpart="detector_flow", measurement_type="MEASURED", description="Count",
    )
    assert validate_units_consistency(MappingConfig("fixture", "SYNTHETIC", [observation]))


def test_frozen_rubric_weights_and_missing_component():
    observed = {
        "flow": np.array([20, 30, 26, 17]),
        "flow_series": np.array([20, 30, 26, 17]),
        "lane_speeds": {"lane": np.array([4, 5, 6])},
        "lane_change_rate": 10.0,
        "headway": np.array([2, 3, 4, 9]),
    }
    simulated = dict(observed, lane_change_rate=5.0)
    score, components = calibration_fit_score(observed, simulated)
    assert components["lane_change_frequency"] == 50
    assert score == pytest.approx(92.5)
    missing, _ = calibration_fit_score(observed, dict(simulated, headway=np.array([9])))
    assert np.isnan(missing)


def test_invalid_objective_component_cannot_produce_false_perfect_fit():
    missing = np.array([np.nan])
    score, _ = multi_metric_objective({"flow": missing}, {"flow": missing})
    assert np.isnan(score)
