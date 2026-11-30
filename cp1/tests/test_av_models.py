from xml.etree.ElementTree import fromstring

import pytest

from src.common.errors import SimulationError
from src.simulation.av.approach_b import ACC
from src.simulation.av.assignment import assign_vehicles, scheduled_vehicle_ids


@pytest.mark.parametrize("size", (0, 1, 2, 7, 40))
@pytest.mark.parametrize("percent", (0, 25, 50, 75, 100))
def test_assignment_exact_counts_and_reproducibility(size, percent):
    ids = [f"car.{i}" for i in range(size)]
    assignment = assign_vehicles(ids, percent, 17)
    assert set(assignment) == set(ids)
    assert list(assignment.values()).count("AV") == (size * percent + 50) // 100
    assert assign_vehicles(reversed(ids), percent, 17) == assignment


def test_assignment_changes_with_seed():
    ids = [str(i) for i in range(40)]
    assert assign_vehicles(ids, 50, 1) != assign_vehicles(ids, 50, 2)


def test_deterministic_flow_ids_and_schedule():
    routes = fromstring('<routes><trip id="v"/><flow id="f" begin="0" end="3" period="2"/></routes>')
    assert scheduled_vehicle_ids(routes) == ["v", "f.0", "f.1"]
    assert routes.find("flow").attrib["period"] == "2"
    with pytest.raises(SimulationError):
        scheduled_vehicle_ids(fromstring('<routes><flow id="f" end="3" probability="0.5"/></routes>'))


def test_acc_no_leader_standstill_and_large_gap():
    acc = ACC(1.5, 3.0, 0.6, 0.3, 0.6, 1.5, 3.0, 100)
    assert acc.target_speed(10, 20, 0.5) == 10.75
    assert acc.target_speed(0, 20, 1, leader_speed=0, gap=3) == 0
    assert acc.target_speed(10, 20, 1, leader_speed=10, gap=100) == 11.5
    assert acc.target_speed(10, 20, 1, leader_speed=0, gap=1) == 7
