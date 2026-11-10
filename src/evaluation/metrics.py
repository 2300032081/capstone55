"""
Simulation Metrics Computation

Computes traffic metrics from SUMO outputs with warm-up exclusion.
All metrics document units and definitions. Missing metrics are NaN with reason.
"""

import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Optional, List
from dataclasses import dataclass
import math


@dataclass
class MetricValue:
    """A computed metric with metadata"""
    value: float  # NaN if missing
    unit: str
    definition: str
    missing_reason: Optional[str] = None
    
    def is_valid(self) -> bool:
        """Check if metric has a valid value"""
        return not math.isnan(self.value)


@dataclass
class SimulationMetrics:
    """Collection of traffic metrics from a simulation run"""
    # Throughput metrics
    throughput_completed_trips: MetricValue
    throughput_veh_per_hour: MetricValue
    
    # Travel time metrics
    mean_travel_time: MetricValue
    total_travel_time: MetricValue
    
    # Speed metrics
    mean_speed: MetricValue
    speed_variance: MetricValue
    speed_std_dev: MetricValue
    
    # Density metrics (if available)
    mean_density: MetricValue
    
    # Safety metrics
    collision_count: MetricValue
    emergency_brake_count: MetricValue
    
    # Headway distribution (if detectors support it)
    mean_headway: MetricValue
    headway_variance: MetricValue
    
    # Metadata
    warmup_seconds: float
    measurement_start: float
    measurement_end: float
    total_duration: float


def parse_tripinfo(
    tripinfo_file: Path,
    warmup_seconds: float = 0.0
) -> Dict[str, any]:
    """
    Parse SUMO tripinfo.xml file and extract trip data.
    
    Args:
        tripinfo_file: Path to tripinfo.xml
        warmup_seconds: Warm-up period to exclude (seconds)
        
    Returns:
        Dictionary with trip data
    """
    if not tripinfo_file.exists():
        return {
            'trips': [],
            'total_trips': 0,
            'measurement_trips': 0
        }
    
    tree = ET.parse(tripinfo_file)
    root = tree.getroot()
    
    trips = []
    measurement_trips = []
    
    for trip_elem in root.findall('.//tripinfo'):
        trip = {
            'id': trip_elem.get('id'),
            'depart': float(trip_elem.get('depart', 0)),
            'arrival': float(trip_elem.get('arrival', 0)),
            'duration': float(trip_elem.get('duration', 0)),
            'routeLength': float(trip_elem.get('routeLength', 0)),
            'timeLoss': float(trip_elem.get('timeLoss', 0)),
            'vType': trip_elem.get('vType', 'unknown')
        }
        
        # Compute average speed
        if trip['duration'] > 0:
            trip['avgSpeed'] = trip['routeLength'] / trip['duration']
        else:
            trip['avgSpeed'] = 0.0
        
        trips.append(trip)
        
        # Include in measurement window if arrival after warmup
        if trip['arrival'] >= warmup_seconds:
            measurement_trips.append(trip)
    
    return {
        'trips': trips,
        'total_trips': len(trips),
        'measurement_trips': len(measurement_trips),
        'measurement_data': measurement_trips
    }


def compute_metrics(
    tripinfo_file: Path,
    summary_file: Optional[Path] = None,
    warmup_seconds: float = 0.0,
    simulation_duration: float = 3600.0
) -> SimulationMetrics:
    """
    Compute all traffic metrics from SUMO outputs.
    
    Args:
        tripinfo_file: Path to tripinfo.xml
        summary_file: Path to summary.xml (optional)
        warmup_seconds: Warm-up period to exclude
        simulation_duration: Total simulation duration
        
    Returns:
        SimulationMetrics object
    """
    # Parse tripinfo
    trip_data = parse_tripinfo(tripinfo_file, warmup_seconds)
    measurement_trips = trip_data['measurement_data']
    
    # Measurement window
    measurement_start = warmup_seconds
    measurement_end = simulation_duration
    measurement_duration = measurement_end - measurement_start
    
    # --- Throughput Metrics ---
    
    if len(measurement_trips) > 0:
        completed_trips = len(measurement_trips)
        # Convert to vehicles per hour
        veh_per_hour = (completed_trips / measurement_duration) * 3600 if measurement_duration > 0 else 0.0
        
        throughput_completed_trips = MetricValue(
            value=float(completed_trips),
            unit="trips",
            definition="Number of completed trips during measurement window (excludes warm-up)",
            missing_reason=None
        )
        
        throughput_veh_per_hour = MetricValue(
            value=veh_per_hour,
            unit="veh/hour",
            definition="Throughput: completed trips per hour during measurement window",
            missing_reason=None
        )
    else:
        throughput_completed_trips = MetricValue(
            value=float('nan'),
            unit="trips",
            definition="Number of completed trips during measurement window (excludes warm-up)",
            missing_reason="No trips completed during measurement window"
        )
        
        throughput_veh_per_hour = MetricValue(
            value=float('nan'),
            unit="veh/hour",
            definition="Throughput: completed trips per hour during measurement window",
            missing_reason="No trips completed during measurement window"
        )
    
    # --- Travel Time Metrics ---
    
    if len(measurement_trips) > 0:
        travel_times = [t['duration'] for t in measurement_trips]
        mean_tt = sum(travel_times) / len(travel_times)
        total_tt = sum(travel_times)
        
        mean_travel_time = MetricValue(
            value=mean_tt,
            unit="seconds",
            definition="Mean travel time per trip during measurement window",
            missing_reason=None
        )
        
        total_travel_time = MetricValue(
            value=total_tt,
            unit="vehicle-seconds",
            definition="Total travel time (sum of all trip durations) during measurement window",
            missing_reason=None
        )
    else:
        mean_travel_time = MetricValue(
            value=float('nan'),
            unit="seconds",
            definition="Mean travel time per trip during measurement window",
            missing_reason="No trips to measure"
        )
        
        total_travel_time = MetricValue(
            value=float('nan'),
            unit="vehicle-seconds",
            definition="Total travel time (sum of all trip durations) during measurement window",
            missing_reason="No trips to measure"
        )
    
    # --- Speed Metrics ---
    
    if len(measurement_trips) > 0:
        speeds = [t['avgSpeed'] for t in measurement_trips]
        mean_spd = sum(speeds) / len(speeds)
        
        # Variance and std dev
        if len(speeds) > 1:
            variance = sum((s - mean_spd) ** 2 for s in speeds) / (len(speeds) - 1)
            std_dev = math.sqrt(variance)
        else:
            variance = 0.0
            std_dev = 0.0
        
        mean_speed = MetricValue(
            value=mean_spd,
            unit="m/s",
            definition="Mean speed: average of trip-average speeds during measurement window",
            missing_reason=None
        )
        
        speed_variance = MetricValue(
            value=variance,
            unit="(m/s)^2",
            definition="Variance of trip-average speeds during measurement window",
            missing_reason=None
        )
        
        speed_std_dev = MetricValue(
            value=std_dev,
            unit="m/s",
            definition="Standard deviation of trip-average speeds during measurement window",
            missing_reason=None
        )
    else:
        mean_speed = MetricValue(
            value=float('nan'),
            unit="m/s",
            definition="Mean speed: average of trip-average speeds during measurement window",
            missing_reason="No trips to measure"
        )
        
        speed_variance = MetricValue(
            value=float('nan'),
            unit="(m/s)^2",
            definition="Variance of trip-average speeds during measurement window",
            missing_reason="No trips to measure"
        )
        
        speed_std_dev = MetricValue(
            value=float('nan'),
            unit="m/s",
            definition="Standard deviation of trip-average speeds during measurement window",
            missing_reason="No trips to measure"
        )
    
    # --- Density Metrics ---
    # Requires network length and time-series vehicle counts
    # Not available from tripinfo alone
    
    mean_density = MetricValue(
        value=float('nan'),
        unit="veh/km",
        definition="Mean traffic density during measurement window",
        missing_reason="Density computation requires detector data or network length (not implemented)"
    )
    
    # --- Safety Metrics ---
    # Collision and emergency brake detection requires additional instrumentation
    # or collision output files (not in tripinfo)
    
    collision_count = MetricValue(
        value=float('nan'),
        unit="events",
        definition="Number of collision events during measurement window",
        missing_reason="Collision detection requires collision output file (not implemented)"
    )
    
    emergency_brake_count = MetricValue(
        value=float('nan'),
        unit="events",
        definition="Number of emergency braking events (decel > 6 m/s^2) during measurement window",
        missing_reason="Emergency brake detection requires per-step acceleration data (not implemented)"
    )
    
    # --- Headway Metrics ---
    # Requires detector data or per-step vehicle pair tracking
    
    mean_headway = MetricValue(
        value=float('nan'),
        unit="seconds",
        definition="Mean time headway between consecutive vehicles",
        missing_reason="Headway computation requires detector data (not implemented)"
    )
    
    headway_variance = MetricValue(
        value=float('nan'),
        unit="seconds^2",
        definition="Variance of time headways",
        missing_reason="Headway computation requires detector data (not implemented)"
    )
    
    # Create metrics object
    metrics = SimulationMetrics(
        throughput_completed_trips=throughput_completed_trips,
        throughput_veh_per_hour=throughput_veh_per_hour,
        mean_travel_time=mean_travel_time,
        total_travel_time=total_travel_time,
        mean_speed=mean_speed,
        speed_variance=speed_variance,
        speed_std_dev=speed_std_dev,
        mean_density=mean_density,
        collision_count=collision_count,
        emergency_brake_count=emergency_brake_count,
        mean_headway=mean_headway,
        headway_variance=headway_variance,
        warmup_seconds=warmup_seconds,
        measurement_start=measurement_start,
        measurement_end=measurement_end,
        total_duration=simulation_duration
    )
    
    return metrics


def metrics_to_dict(metrics: SimulationMetrics) -> Dict:
    """
    Convert metrics object to dictionary for JSON serialization.
    
    Args:
        metrics: SimulationMetrics object
        
    Returns:
        Dictionary representation
    """
    def metric_to_dict(m: MetricValue) -> Dict:
        return {
            'value': m.value if not math.isnan(m.value) else None,
            'unit': m.unit,
            'definition': m.definition,
            'missing_reason': m.missing_reason,
            'is_valid': m.is_valid()
        }
    
    return {
        'throughput': {
            'completed_trips': metric_to_dict(metrics.throughput_completed_trips),
            'veh_per_hour': metric_to_dict(metrics.throughput_veh_per_hour)
        },
        'travel_time': {
            'mean': metric_to_dict(metrics.mean_travel_time),
            'total': metric_to_dict(metrics.total_travel_time)
        },
        'speed': {
            'mean': metric_to_dict(metrics.mean_speed),
            'variance': metric_to_dict(metrics.speed_variance),
            'std_dev': metric_to_dict(metrics.speed_std_dev)
        },
        'density': {
            'mean': metric_to_dict(metrics.mean_density)
        },
        'safety': {
            'collision_count': metric_to_dict(metrics.collision_count),
            'emergency_brake_count': metric_to_dict(metrics.emergency_brake_count)
        },
        'headway': {
            'mean': metric_to_dict(metrics.mean_headway),
            'variance': metric_to_dict(metrics.headway_variance)
        },
        'metadata': {
            'warmup_seconds': metrics.warmup_seconds,
            'measurement_start': metrics.measurement_start,
            'measurement_end': metrics.measurement_end,
            'total_duration': metrics.total_duration
        }
    }


def format_metrics_report(metrics: SimulationMetrics, dataset_id: str, run_id: str) -> str:
    """
    Format metrics as a human-readable report.
    
    Args:
        metrics: SimulationMetrics object
        dataset_id: Dataset identifier
        run_id: Run identifier
        
    Returns:
        Formatted markdown report
    """
    lines = []
    lines.append(f"# Simulation Metrics Report")
    lines.append(f"")
    lines.append(f"**Dataset:** {dataset_id}")
    lines.append(f"**Run ID:** {run_id}")
    lines.append(f"")
    lines.append(f"## Measurement Window")
    lines.append(f"")
    lines.append(f"- Warm-up period: {metrics.warmup_seconds}s")
    lines.append(f"- Measurement start: {metrics.measurement_start}s")
    lines.append(f"- Measurement end: {metrics.measurement_end}s")
    lines.append(f"- Total duration: {metrics.total_duration}s")
    lines.append(f"")
    
    def format_metric(name: str, metric: MetricValue) -> str:
        if metric.is_valid():
            return f"- **{name}:** {metric.value:.3f} {metric.unit}"
        else:
            return f"- **{name}:** N/A ({metric.missing_reason})"
    
    lines.append(f"## Throughput Metrics")
    lines.append(f"")
    lines.append(format_metric("Completed Trips", metrics.throughput_completed_trips))
    lines.append(format_metric("Throughput", metrics.throughput_veh_per_hour))
    lines.append(f"")
    lines.append(f"_Note: Throughput is a performance metric, not a safety metric._")
    lines.append(f"")
    
    lines.append(f"## Travel Time Metrics")
    lines.append(f"")
    lines.append(format_metric("Mean Travel Time", metrics.mean_travel_time))
    lines.append(format_metric("Total Travel Time", metrics.total_travel_time))
    lines.append(f"")
    
    lines.append(f"## Speed Metrics")
    lines.append(f"")
    lines.append(format_metric("Mean Speed", metrics.mean_speed))
    lines.append(format_metric("Speed Variance", metrics.speed_variance))
    lines.append(format_metric("Speed Std Dev", metrics.speed_std_dev))
    lines.append(f"")
    
    lines.append(f"## Density Metrics")
    lines.append(f"")
    lines.append(format_metric("Mean Density", metrics.mean_density))
    lines.append(f"")
    
    lines.append(f"## Safety Metrics")
    lines.append(f"")
    lines.append(format_metric("Collision Count", metrics.collision_count))
    lines.append(format_metric("Emergency Brake Count", metrics.emergency_brake_count))
    lines.append(f"")
    
    lines.append(f"## Headway Metrics")
    lines.append(f"")
    lines.append(format_metric("Mean Headway", metrics.mean_headway))
    lines.append(format_metric("Headway Variance", metrics.headway_variance))
    lines.append(f"")
    
    return "\n".join(lines)
