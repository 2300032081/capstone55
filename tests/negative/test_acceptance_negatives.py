"""Scripted examples of conditions Prompt 15 must detect."""

from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import pandas as pd
import pytest

from src.calibration.analysis import analyze_profiles
from src.calibration.objectives import calibration_fit_score, is_acceptable_fit
from src.common.errors import SumoNotFoundError
from src.evaluation.flip_detector import detect_flips
from src.evaluation.kpis import violation_reasons
from src.evaluation.ngsim_validation import observed_intervals
from src.evaluation.validation import observation_confidence
from src.simulation.runner import run_sumo
from src.simulation.sumo_env import check_sumo_environment


def equal_fit_profiles():
    return [
        {"calibration_id": name, "trial": 0, "status": "COMPLETE", "fit_score": 85, "params": {"tau": tau}}
        for name, tau in (("a", .6), ("b", 1.4))
    ]


def test_nt1_unconstrained_calibration():
    report = analyze_profiles(equal_fit_profiles(), {"tau": (.5, 1.5)}, {"parameters": {}}, nt1=True)
    assert report["underdetermined"] is True
    assert len(report["accepted"]) == 2


def test_nt2_equal_fit_av_disagreement():
    metric = "throughput_veh_per_hour"
    rows = [{"calibration": profile["calibration_id"], "approach": "a", "penetration": 50,
             "metric": metric, "mean": effect, "missing_seeds": [], "ci95": [effect - 1, effect + 1]}
            for profile, effect in zip(equal_fit_profiles(), (7, -6))]
    comparison, = detect_flips(rows, {metric: {"flip_threshold_2sigma": 10}})
    assert comparison["status"] == "flip"
    assert comparison["warnings"] and len(comparison["disagreements"]) == 1


def test_nt3_matching_flow_bad_speed():
    observed = {"lane_speeds": {1: np.array([7, 8, 9])}, "flow": np.array([400, 450, 410]),
                "headway": np.array([1, 2, 3]), "lane_change_rate": .2, "flow_series": np.array([400, 450, 410])}
    wrong = {**observed, "lane_speeds": {1: np.array([23, 24, 25])}}
    score, details = calibration_fit_score(observed, wrong)
    assert details["flow_accuracy"] == 100
    assert details["speed_distribution"] == 0
    assert not is_acceptable_fit(score)


def test_nt4_observation_dropout():
    rows = []
    for minute in range(1, 11):
        for lane in range(1, 7):
            if minute == 5 and lane == 1:
                continue
            for crossing in (1, 21):
                tick = minute * 600 + crossing
                vehicle = f"{minute}_{lane}_{crossing}"
                rows.extend([(vehicle, tick - 1, lane, 349, 10), (vehicle, tick, lane, 351, 10)])
    intervals = observed_intervals(pd.DataFrame(rows, columns=["id", "tick", "lane", "position", "speed"]))
    confidence = observation_confidence(intervals)
    assert intervals[0]["ci95"]["lane_1_mean_speed_m_s"] is None
    assert intervals[0]["ci95"]["flow_veh_per_hour"] is not None
    assert confidence["status"] == "REDUCED"
    assert confidence["warnings"] == ["Window 1 has no interval for lane_1_mean_speed_m_s."]


def test_nt5_disabled_dynamics_detected(tmp_path):
    try:
        check_sumo_environment()
    except SumoNotFoundError:
        pytest.skip("SUMO is required for the live dynamics fixture")
    net = Path("datasets/sumo_example/sumo/example.net.xml")
    network = ET.parse(net)
    edge = next(edge for edge in network.getroot().findall("edge") if not edge.get("function"))
    route_file = tmp_path / "fixture.rou.xml"
    route_file.write_text(
        f'<routes><vType id="bad" carFollowModel="Krauss" length="5" minGap="0.1" tau="0.01"/>'
        f'<route id="r" edges="{edge.get("id")}"/>'
        '<vehicle id="leader" type="bad" route="r" depart="0" departPos="80" departSpeed="0"/>'
        '<vehicle id="follower" type="bad" route="r" depart="0" departPos="73" departSpeed="0"/></routes>',
        encoding="utf-8",
    )
    config = tmp_path / "fixture.sumocfg"
    config.write_text(
        f'<configuration><input><net-file value="{net.resolve().as_posix()}"/>'
        '<route-files value="fixture.rou.xml"/></input><time><step-length value="0.1"/></time></configuration>',
        encoding="utf-8",
    )
    reasons = set()

    def after_step(connection):
        cars = connection.vehicle
        if {"leader", "follower"}.issubset(cars.getIDList()):
            # Disable controller checks in the test fixture to expose an unphysical operating point.
            for name in ("leader", "follower"):
                cars.setSpeedMode(name, 0)
                cars.setSpeed(name, 25)
            speed = cars.getSpeed("follower")
            gap = cars.getLanePosition("leader") - cars.getLanePosition("follower") - cars.getLength("leader")
            reasons.update(violation_reasons(collision=gap < 0, ttc=None, acceleration=None,
                                             headway=gap / speed if speed > 0 else None, speed=speed))

    result = run_sumo(config, seed=45, end_time=.8, output_dir=tmp_path, after_step=after_step)
    assert result.success
    assert "unsafe_headway" in reasons
