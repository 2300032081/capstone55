"""Run the deterministic single-lane capacity fixture against the analytical oracle."""

from pathlib import Path
from statistics import mean
import subprocess

from src.evaluation.metrics import parse_tripinfo
from src.evaluation.oracle import CarFollowingParams, compare_with_sumo, steady_state_capacity_per_lane
from src.simulation.runner import run_sumo


def check_capacity_fixture(output_dir: Path):
    """Compare saturated SUMO departures with equilibrium capacity on one lane."""
    output_dir.mkdir(parents=True, exist_ok=True)
    fixtures = {
        "nodes.xml": '<nodes><node id="start" x="0" y="0"/><node id="end" x="1000" y="0"/></nodes>',
        "edges.xml": '<edges><edge id="lane" from="start" to="end" numLanes="1" speed="15"/></edges>',
        "routes.xml": """<routes>
<vType id="car" carFollowModel="Krauss" accel="2.6" decel="4.5" length="5"
       minGap="2.5" tau="1" sigma="0" speedFactor="1" speedDev="0" maxSpeed="15"/>
<flow id="traffic" type="car" begin="0" end="420" period="1"
      from="lane" to="lane" departSpeed="max" departPos="base"/>
</routes>""",
        "fixture.sumocfg": """<configuration>
<input><net-file value="net.xml"/><route-files value="routes.xml"/></input>
<time><end value="420"/><step-length value="0.1"/></time>
<report><no-step-log value="true"/></report>
</configuration>""",
    }
    for name, xml in fixtures.items():
        (output_dir / name).write_text(xml, encoding="utf-8")
    subprocess.run(
        ["netconvert", "--node-files", "nodes.xml", "--edge-files", "edges.xml", "--output-file", "net.xml"],
        cwd=output_dir, capture_output=True, check=True, timeout=30,
    )
    run = run_sumo(output_dir / "fixture.sumocfg", seed=1, end_time=420, output_dir=output_dir)
    tripinfo = output_dir / f"{run.run_id}_tripinfo.xml"
    trips = parse_tripinfo(tripinfo, warmup_seconds=120)["measurement_data"]
    observed = len(trips) * 3600 / 300
    parameters = CarFollowingParams(
        tau=1.0, v_max=15.0, accel=2.6, decel=4.5, min_gap=2.5, vehicle_length=5.0, sigma=0.0,
    )
    predicted = steady_state_capacity_per_lane(parameters).value
    matched, difference, explanation = compare_with_sumo(predicted, observed, tolerance_percent=15)
    return {
        "is_synthetic": True,
        "oracle_veh_per_hour": predicted,
        "sumo_veh_per_hour": observed,
        "difference_percent": difference,
        "tolerance_percent": 15,
        "matched": matched,
        "interpretation": explanation,
        "trip_count": len(trips),
        "mean_departure_delay_s": mean(trip["departDelay"] for trip in trips) if trips else None,
        "log": str(run.log_file),
        "tripinfo": str(tripinfo),
    }
