"""
Unit tests for metrics computation

Tests metric calculations on deterministic hand-made inputs.
"""

import pytest
import tempfile
from pathlib import Path

import xml.etree.ElementTree as ET

from src.evaluation.metrics import (
    parse_tripinfo,
    compute_metrics,
    MetricValue,
    SimulationMetrics
)


def test_vehicle_step_metrics_exclude_warmup_and_use_elapsed_seconds(tmp_path):
    tripinfo = tmp_path / "tripinfo.xml"
    tripinfo.write_text("<tripinfos/>", encoding="utf-8")
    network = tmp_path / "network.xml"
    network.write_text('<net><edge><lane id="a" length="100"/></edge></net>', encoding="utf-8")
    (tmp_path / "fcd.xml").write_text(
        """<fcd-export>
        <timestep time="0"><vehicle id="a" speed="10" lane="a" pos="43"/></timestep>
        <timestep time="0.5"><vehicle id="a" speed="6" lane="a" pos="46"/></timestep>
        <timestep time="1"><vehicle id="a" speed="8" lane="a" pos="50"/>
          <vehicle id="b" speed="8" lane="a" pos="46"/></timestep>
        <timestep time="1.5"><vehicle id="b" speed="8" lane="a" pos="50"/></timestep>
        </fcd-export>""",
        encoding="utf-8",
    )
    (tmp_path / "collisions.xml").write_text(
        '<collisions><collision time="0"/><collision time="1"/></collisions>',
        encoding="utf-8",
    )
    metrics = compute_metrics(
        tripinfo, warmup_seconds=0.5, simulation_duration=2, network_file=network
    )
    assert metrics.mean_speed.value == 7.5
    assert metrics.speed_variance.value == 0.75
    assert metrics.collision_count.value == 1
    assert metrics.emergency_brake_count.value == 1
    assert metrics.mean_headway.value == 0.5
    assert metrics.mean_density.value == pytest.approx(40 / 3)

class TestMetricValue:
    """Test MetricValue dataclass"""
    
    def test_valid_metric(self):
        """Valid metric should have is_valid() = True"""
        metric = MetricValue(
            value=10.0,
            unit="m/s",
            definition="Speed",
            missing_reason=None
        )
        
        assert metric.is_valid() is True
        assert metric.value == 10.0
    
    def test_nan_metric(self):
        """NaN metric should have is_valid() = False"""
        metric = MetricValue(
            value=float('nan'),
            unit="m/s",
            definition="Speed",
            missing_reason="No data"
        )
        
        assert metric.is_valid() is False
        assert metric.missing_reason == "No data"


class TestParseTripinfo:
    """Test tripinfo parsing"""
    
    def test_parse_tripinfo_simple(self, tmp_path):
        """Parse simple tripinfo file"""
        # Create test tripinfo file
        tripinfo_file = tmp_path / "tripinfo.xml"
        tripinfo_content = """<?xml version="1.0"?>
<tripinfo>
    <tripinfo id="veh0" depart="0.0" arrival="100.0" duration="100.0" routeLength="1000.0" timeLoss="10.0" vType="car"/>
    <tripinfo id="veh1" depart="10.0" arrival="120.0" duration="110.0" routeLength="1200.0" timeLoss="15.0" vType="car"/>
    <tripinfo id="veh2" depart="20.0" arrival="130.0" duration="110.0" routeLength="1100.0" timeLoss="12.0" vType="car"/>
</tripinfo>"""
        tripinfo_file.write_text(tripinfo_content)
        
        # Parse
        data = parse_tripinfo(tripinfo_file, warmup_seconds=0.0)
        
        assert data['total_trips'] == 3
        assert data['measurement_trips'] == 3
        assert len(data['measurement_data']) == 3
    
    def test_parse_tripinfo_with_warmup(self, tmp_path):
        """Parse tripinfo with warm-up exclusion"""
        tripinfo_file = tmp_path / "tripinfo.xml"
        tripinfo_content = """<?xml version="1.0"?>
<tripinfo>
    <tripinfo id="veh0" depart="0.0" arrival="50.0" duration="50.0" routeLength="500.0" timeLoss="5.0" vType="car"/>
    <tripinfo id="veh1" depart="10.0" arrival="60.0" duration="50.0" routeLength="500.0" timeLoss="5.0" vType="car"/>
    <tripinfo id="veh2" depart="100.0" arrival="150.0" duration="50.0" routeLength="500.0" timeLoss="5.0" vType="car"/>
    <tripinfo id="veh3" depart="110.0" arrival="160.0" duration="50.0" routeLength="500.0" timeLoss="5.0" vType="car"/>
</tripinfo>"""
        tripinfo_file.write_text(tripinfo_content)
        
        # Parse with 100s warm-up
        data = parse_tripinfo(tripinfo_file, warmup_seconds=100.0)
        
        assert data['total_trips'] == 4
        assert data['measurement_trips'] == 2  # Only trips arriving after 100s
        assert all(t['arrival'] >= 100.0 for t in data['measurement_data'])
    
    def test_parse_tripinfo_empty(self, tmp_path):
        """Parse empty tripinfo"""
        tripinfo_file = tmp_path / "tripinfo.xml"
        tripinfo_content = """<?xml version="1.0"?>
<tripinfo>
</tripinfo>"""
        tripinfo_file.write_text(tripinfo_content)
        
        data = parse_tripinfo(tripinfo_file, warmup_seconds=0.0)
        
        assert data['total_trips'] == 0
        assert data['measurement_trips'] == 0


class TestComputeMetrics:
    """Test metrics computation"""
    
    def test_compute_metrics_simple(self, tmp_path):
        """Compute metrics from simple tripinfo"""
        tripinfo_file = tmp_path / "tripinfo.xml"
        tripinfo_content = """<?xml version="1.0"?>
<tripinfo>
    <tripinfo id="veh0" depart="0.0" arrival="100.0" duration="100.0" routeLength="1000.0" timeLoss="10.0" vType="car"/>
    <tripinfo id="veh1" depart="10.0" arrival="120.0" duration="110.0" routeLength="1100.0" timeLoss="15.0" vType="car"/>
    <tripinfo id="veh2" depart="20.0" arrival="130.0" duration="110.0" routeLength="1100.0" timeLoss="12.0" vType="car"/>
</tripinfo>"""
        tripinfo_file.write_text(tripinfo_content)
        
        # Compute metrics
        metrics = compute_metrics(
            tripinfo_file=tripinfo_file,
            warmup_seconds=0.0,
            simulation_duration=200.0
        )
        
        # Check throughput
        assert metrics.throughput_completed_trips.is_valid()
        assert metrics.throughput_completed_trips.value == 3.0
        
        # Check travel time
        assert metrics.mean_travel_time.is_valid()
        assert metrics.mean_travel_time.value == pytest.approx(106.67, abs=0.1)
        
        # Check speed
        assert metrics.mean_speed.is_valid()
        assert metrics.mean_speed.value > 0
    
    def test_compute_metrics_no_trips(self, tmp_path):
        """Compute metrics when no trips completed"""
        tripinfo_file = tmp_path / "tripinfo.xml"
        tripinfo_content = """<?xml version="1.0"?>
<tripinfo>
</tripinfo>"""
        tripinfo_file.write_text(tripinfo_content)
        
        metrics = compute_metrics(
            tripinfo_file=tripinfo_file,
            warmup_seconds=0.0,
            simulation_duration=200.0
        )
        
        # Metrics should be NaN with reason
        assert not metrics.throughput_completed_trips.is_valid()
        assert metrics.throughput_completed_trips.missing_reason is not None
        
        assert not metrics.mean_travel_time.is_valid()
        assert not metrics.mean_speed.is_valid()
    
    def test_compute_metrics_with_warmup(self, tmp_path):
        """Compute metrics excluding warm-up period"""
        tripinfo_file = tmp_path / "tripinfo.xml"
        tripinfo_content = """<?xml version="1.0"?>
<tripinfo>
    <tripinfo id="veh0" depart="0.0" arrival="50.0" duration="50.0" routeLength="500.0" timeLoss="5.0" vType="car"/>
    <tripinfo id="veh1" depart="10.0" arrival="60.0" duration="50.0" routeLength="500.0" timeLoss="5.0" vType="car"/>
    <tripinfo id="veh2" depart="100.0" arrival="150.0" duration="50.0" routeLength="500.0" timeLoss="5.0" vType="car"/>
    <tripinfo id="veh3" depart="110.0" arrival="160.0" duration="50.0" routeLength="500.0" timeLoss="5.0" vType="car"/>
</tripinfo>"""
        tripinfo_file.write_text(tripinfo_content)
        
        metrics = compute_metrics(
            tripinfo_file=tripinfo_file,
            warmup_seconds=100.0,
            simulation_duration=200.0
        )
        
        # Only 2 trips after warm-up
        assert metrics.throughput_completed_trips.value == 2.0
        assert metrics.warmup_seconds == 100.0
        assert metrics.measurement_start == 100.0
    
    def test_throughput_not_safety_metric(self, tmp_path):
        """Throughput should be documented as non-safety metric"""
        tripinfo_file = tmp_path / "tripinfo.xml"
        tripinfo_content = """<?xml version="1.0"?>
<tripinfo>
    <tripinfo id="veh0" depart="0.0" arrival="100.0" duration="100.0" routeLength="1000.0" timeLoss="10.0" vType="car"/>
</tripinfo>"""
        tripinfo_file.write_text(tripinfo_content)
        
        metrics = compute_metrics(tripinfo_file, 0.0, 200.0)
        
        # Throughput definition should not mention safety
        assert "safety" not in metrics.throughput_veh_per_hour.definition.lower()
    
    def test_missing_metrics_not_zero(self, tmp_path):
        """Missing metrics should be NaN, not zero"""
        tripinfo_file = tmp_path / "tripinfo.xml"
        tripinfo_content = """<?xml version="1.0"?>
<tripinfo>
</tripinfo>"""
        tripinfo_file.write_text(tripinfo_content)
        
        metrics = compute_metrics(tripinfo_file, 0.0, 200.0)
        
        # Check that missing metrics are NaN
        import math
        assert math.isnan(metrics.throughput_completed_trips.value)
        assert math.isnan(metrics.mean_travel_time.value)
        assert math.isnan(metrics.mean_speed.value)
        
        # NOT zero
        assert metrics.throughput_completed_trips.value != 0.0
        assert metrics.mean_travel_time.value != 0.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
