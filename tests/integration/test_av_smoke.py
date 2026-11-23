from pathlib import Path
from statistics import mean
from xml.etree import ElementTree as ET

import pytest

from src.evaluation.metrics import compute_metrics, metrics_to_dict
from src.simulation.dataset_runner import run_dataset_scenario
from src.simulation.sumo_env import get_tool_version

pytestmark = pytest.mark.skipif(get_tool_version("sumo") is None, reason="SUMO unavailable")


def run(scenario):
    result = run_dataset_scenario("sumo_example", scenario, seed=1, duration_override_seconds=450,
                                  vehicle_parameters={"lcStrategic": 0.6})
    assert result.success, result.error_message
    return result


def trips(manifest):
    return [row.attrib for row in ET.parse(manifest.tripinfo_file).getroot().iter("tripinfo")]


def test_zero_percent_matches_calibrated_baseline():
    baseline = run("baseline")
    for scenario in ("av_a_0", "av_b_0"):
        manifest = run(scenario)
        assert manifest.av["applied_av_ids"] == []
        assert set(manifest.av["assignment"].values()) == {"HV"}
        assert trips(manifest) == trips(baseline)
        def metrics(result):
            return metrics_to_dict(compute_metrics(
                Path(result.tripinfo_file), warmup_seconds=result.warmup_sim_seconds,
                simulation_duration=result.duration_sim_seconds,
            ))
        assert metrics(manifest) == metrics(baseline)


def test_mixed_and_all_av_real_runs():
    mixed = [run("av_a_50"), run("av_b_50")]
    assert mixed[0].av["assignment"] == mixed[1].av["assignment"]
    assert mixed[0].av["demand_sha256"] == mixed[1].av["demand_sha256"]
    for manifest in mixed:
        durations = {"AV": [], "HV": []}
        for row in trips(manifest):
            actual_type = "AV" if row["vType"] == "av_car" else "HV"
            assert actual_type == manifest.av["assignment"][row["id"]]
            durations[actual_type].append(float(row["duration"]))
        assert mean(durations["AV"]) != mean(durations["HV"])
    assert mixed[0].av["speed_commands"] == 0
    assert mixed[1].av["speed_commands"] > 0
    all_av = run("av_a_100")
    assert set(all_av.av["assignment"].values()) == {"AV"}
    assert all_av.av["human_departed"] == 0
    assert {row["vType"] for row in trips(all_av)} == {"av_car"}
