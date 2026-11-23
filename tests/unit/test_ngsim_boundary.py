from xml.etree import ElementTree as ET

import pandas as pd

from src.calibration.ngsim_boundary import LANES, boundary_speeds, create_inputs


def test_speed_boundary_does_not_use_the_scoring_zone():
    records = pd.DataFrame(
        [{"position": y, "tick": tick, "speed": speed, "lane": lane}
         for lane in LANES for y, tick, speed in [(500, 2, 1), (501, 1, 12), (501, 6, 14), (501, 601, 16)]]
    )
    speeds = boundary_speeds(records, .5)
    assert all(lane[:2] == [13.0, 16.0] and lane[2] == 14.0 for lane in speeds.values())


def test_hov_conditions_keep_observed_departure_schedule_and_source_files(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "i80.rou.xml").write_text(
        '<routes><vType id="car" vClass="passenger"/><route id="main" edges="approach"/>'
        '<vehicle id="a" type="car" route="main" depart="0" departLane="5" departSpeed="18" departPos="3"/>'
        '<vehicle id="b" type="car" route="main" depart="5" departLane="0" departSpeed="11" departPos="2"/>'
        '</routes>', encoding="utf-8",
    )
    (source / "i80.net.xml").write_text(
        '<net><edge id="approach"><lane id="approach_5"/><lane id="approach_0"/></edge></net>', encoding="utf-8",
    )
    original = (source / "i80.rou.xml").read_bytes()
    root = tmp_path / "trial"
    root.mkdir()
    net = create_inputs(root, source, {"tau": 1.2}, {lane: [12.0] for lane in LANES}, hov=True)
    assert (source / "i80.rou.xml").read_bytes() == original
    root_routes = ET.parse(root / "routes.rou.xml")
    cars = root_routes.findall("vehicle")
    assert [(c.get("id"), c.get("depart"), c.get("departPos")) for c in cars] == [("a", "0", "3"), ("b", "5", "2")]
    assert [c.get("type") for c in cars] == ["hov_car", "car"]
    assert root_routes.find("./vType[@id='hov_car']").get("tau") == "1.2"
    assert ET.parse(net).find(".//lane[@id='approach_5']").get("allow") == "hov"
