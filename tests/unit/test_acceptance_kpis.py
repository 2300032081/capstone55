from src.evaluation.kpis import calibration_fit, safe_recovery, safety_envelope, violation_reasons


def test_calibration_fit_requires_distinct_training_seeds():
    run = {"seed": 45, "status": "COMPLETE", "fit_score": 85}
    assert calibration_fit([run, run])["status"] == "BLOCKED"
    result = calibration_fit([run, {**run, "seed": 46, "fit_score": 75}])
    assert result["status"] == "PASS"
    assert result["value"] == 80


def test_safety_thresholds_are_strict_and_an_event_counts_once():
    assert violation_reasons(collision=False, ttc=1.5, acceleration=-6, speed=21, headway=.5) == []
    assert len(violation_reasons(collision=True, ttc=1.49, acceleration=-6.01, speed=21, headway=.49)) == 4
    event = {"scenario": "smoke", "vehicle": "car", "start_seconds": 30}
    result = safety_envelope([event, event], 2, complete=True)
    assert result["status"] == "FAIL"
    assert result["value"]["rate_per_1000_vehicle_km"] == 500
    assert safety_envelope([], 2, complete=False)["status"] == "BLOCKED"


def test_recovery_needs_a_full_observation_and_ttc_above_three():
    event = {"fault_type": "sensor_dropout", "penetration": 50, "collision": False, "fallback": True,
             "safe_following_distance": True, "loss_of_control": False, "minimum_ttc_seconds": 3.1,
             "observed_seconds": 10}
    baseline = [{**event, "penetration": 0, "minimum_ttc_seconds": 3}]
    assert safe_recovery(baseline, [{**event, "observed_seconds": 9.9}])["status"] == "BLOCKED"
    assert safe_recovery(baseline, [event])["value"]["gain_pp"] == 100
