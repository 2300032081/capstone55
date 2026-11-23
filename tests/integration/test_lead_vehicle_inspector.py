import csv
from pathlib import Path

import pytest

from src.simulation.dataset_runner import run_dataset_scenario
from src.simulation.sumo_env import get_tool_version
from src.visualization.inspector import Inspector


@pytest.mark.parametrize("reference,expected_type", [("first_av", "AV"), ("first_hv", "HV")])
def test_live_inspector_csv_agrees_with_direct_traci_queries(reference, expected_type):
    if get_tool_version("sumo") is None:
        pytest.skip("SUMO is unavailable")
    direct_samples = {}
    scenario = "av_a_50"

    class AuditedInspector(Inspector):
        def after_step(self, traci):
            row = super().after_step(traci)
            now = traci.simulation.getTime()
            id_ = self.selector.reference
            if id_ is None or not (now <= 15 or now % 17 == 0 or row["selection_event"]):
                return
            vehicle = traci.vehicle
            leader = vehicle.getLeader(id_)
            expected = {
                "reference_id": id_,
                "vehicle_type": vehicle.getTypeID(id_),
                "speed_kmh": 3.6 * vehicle.getSpeed(id_),
                "lane_id": vehicle.getLaneID(id_),
                "lane_index": vehicle.getLaneIndex(id_),
                "lane_position_m": vehicle.getLanePosition(id_),
                "route_distance_m": vehicle.getDistance(id_),
                "leader_status": "no leader",
                "leader_id": "",
                "leader_speed_kmh": "",
                "bumper_gap_m": "",
                "leader_gap_excluding_min_gap_m": "",
            }
            if leader and leader[0]:
                expected.update(leader_status="leader found", leader_id=leader[0],
                                leader_speed_kmh=3.6 * vehicle.getSpeed(leader[0]),
                                bumper_gap_m=leader[1] + vehicle.getMinGap(id_),
                                leader_gap_excluding_min_gap_m=leader[1])
            direct_samples[now] = expected

    result = run_dataset_scenario(
        "sumo_example", scenario, seed=1, duration_override_seconds=330,
        inspector_factory=lambda path: AuditedInspector(path, "sumo_example", scenario, reference),
    )
    assert result.success
    assert result.inspection["screenshot_status"] == "NOT RUN"
    with Path(result.inspection["csv"]).open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 330
    assert len(direct_samples) >= 15
    assert {"no leader", "leader found"} <= {sample["leader_status"] for sample in direct_samples.values()}
    assert any(row["selection_event"] == "reference_replaced" and
               row["previous_reference_id"] != row["reference_id"] for row in rows)
    for row in rows:
        if row["reference_id"]:
            assert row["vehicle_class"] == result.av["assignment"][row["reference_id"]] == expected_type
        if float(row["time_s"]) in direct_samples:
            expected = direct_samples[float(row["time_s"])]
            assert all(row[key] == str(value) for key, value in expected.items())
