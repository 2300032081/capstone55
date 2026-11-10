"""
Dataset Configuration Schema

Pydantic models for dataset metadata, capabilities, and configuration.
"""

from typing import List, Optional, Dict, Any, Literal
from pathlib import Path
from pydantic import BaseModel, Field, field_validator


class ObservationDefinition(BaseModel):
    """Definition of a single observation type in the dataset."""
    
    name: str = Field(..., description="Observation identifier (e.g., 'flow_veh_per_hour')")
    quantity: str = Field(..., description="Physical quantity measured (e.g., 'traffic_flow', 'speed', 'occupancy')")
    units: str = Field(..., description="Measurement units (e.g., 'veh/hour', 'm/s', 'percent')")
    location: str = Field(..., description="Where measured (e.g., 'detector_station', 'trajectory', 'loop')")
    interval_seconds: Optional[float] = Field(None, description="Measurement interval in seconds")
    description: Optional[str] = Field(None, description="Human-readable description")


class DatasetCapabilities(BaseModel):
    """Capabilities indicating what analyses this dataset supports."""
    
    supports_trajectories: bool = Field(default=False, description="Individual vehicle trajectories available")
    supports_flow_counts: bool = Field(default=False, description="Aggregate flow counts available")
    supports_speed_distribution: bool = Field(default=False, description="Speed distribution data available")
    supports_headway: bool = Field(default=False, description="Time/space headway measurements available")
    supports_occupancy: bool = Field(default=False, description="Lane occupancy data available")
    supports_lane_changes: bool = Field(default=False, description="Lane change events available")


class SumoSection(BaseModel):
    """SUMO-specific file paths and configuration."""
    
    network_file: str = Field(..., description="Path to .net.xml relative to dataset root")
    routes_file: str = Field(..., description="Path to .rou.xml relative to dataset root")
    additional_file: Optional[str] = Field(None, description="Path to .add.xml (detectors, etc.)")
    sumocfg_file: str = Field(..., description="Path to .sumocfg relative to dataset root")


class SimulationSection(BaseModel):
    """Simulation execution parameters."""
    
    duration_seconds: float = Field(..., description="Total simulation duration")
    warmup_seconds: float = Field(default=0.0, description="Warm-up period to discard")
    step_length: float = Field(default=1.0, description="Simulation step size in seconds")


class CalibrationSection(BaseModel):
    """Calibration-specific settings."""
    
    objective_id: str = Field(..., description="ID of objective function (e.g., 'rmse_flow_speed')")
    metrics: List[str] = Field(..., description="List of metric IDs to compute")
    parameter_bounds_file: str = Field(..., description="Path to parameter bounds YAML")
    min_observations: int = Field(default=10, description="Minimum observations required")


class ValidationSplitSection(BaseModel):
    """Held-out validation data split definition."""
    
    method: Literal["temporal", "spatial", "random"] = Field(..., description="How held-out data is selected")
    split_ratio: Optional[float] = Field(None, description="Fraction held out (for random split)")
    temporal_cutoff: Optional[str] = Field(None, description="ISO timestamp cutoff (for temporal split)")
    spatial_holdout: Optional[List[str]] = Field(None, description="Location IDs held out (for spatial split)")
    seed: int = Field(default=42, description="Random seed for reproducible splits")
    description: str = Field(..., description="Human-readable split description")


class TimeCoverage(BaseModel):
    """Temporal coverage of dataset observations."""
    
    start_time: Optional[str] = Field(None, description="Start time (ISO format or 'to_be_discovered')")
    end_time: Optional[str] = Field(None, description="End time (ISO format or 'to_be_discovered')")
    total_duration_seconds: Optional[float] = Field(None, description="Total time span covered")


class SpatialCoverage(BaseModel):
    """Spatial coverage of dataset observations."""
    
    corridor_name: Optional[str] = Field(None, description="Name of corridor/route")
    length_meters: Optional[float] = Field(None, description="Total length of observed corridor")
    num_lanes: Optional[int] = Field(None, description="Number of lanes")
    num_sensors: Optional[int] = Field(None, description="Number of detector/observation points")
    sensor_ids: Optional[List[str]] = Field(None, description="List of sensor IDs or 'to_be_discovered'")


class DatasetConfig(BaseModel):
    """
    Complete dataset configuration.
    
    Defines all metadata, paths, capabilities, and requirements for a dataset.
    """
    
    # Core identity
    id: str = Field(..., description="Unique dataset identifier (e.g., 'ngsim_i80')")
    description: str = Field(..., description="Human-readable description")
    kind: Literal["trajectory", "aggregate_flow", "synthetic"] = Field(
        ..., 
        description="Dataset type: trajectory (vehicle-level), aggregate_flow (detector), or synthetic"
    )
    
    # Data source flags
    is_synthetic: bool = Field(default=False, description="True if data is generated, not empirical")
    is_empirical: bool = Field(default=True, description="True if data is from real-world measurements")
    
    # File paths
    raw_data_path: Optional[str] = Field(None, description="Path to raw data files relative to workspace")
    processed_data_path: Optional[str] = Field(None, description="Path to processed data directory")
    
    # Expected data schema
    expected_columns: Optional[List[str]] = Field(None, description="Required columns in data files or 'to_be_discovered'")
    expected_units: Optional[Dict[str, str]] = Field(None, description="Units for each column")
    
    # Coverage
    time_coverage: Optional[TimeCoverage] = Field(None, description="Temporal extent of observations")
    spatial_coverage: Optional[SpatialCoverage] = Field(None, description="Spatial extent of observations")
    
    # Observations and capabilities
    observations: List[ObservationDefinition] = Field(default_factory=list, description="Available observations")
    capabilities: DatasetCapabilities = Field(default_factory=DatasetCapabilities, description="Dataset capabilities")
    
    # SUMO configuration
    sumo: SumoSection = Field(..., description="SUMO simulation files")
    simulation: SimulationSection = Field(..., description="Simulation parameters")
    
    # Calibration and validation
    calibration: Optional[CalibrationSection] = Field(None, description="Calibration settings")
    validation_split: Optional[ValidationSplitSection] = Field(None, description="Held-out data split")
    
    # Scenario support
    av_scenarios_allowed: List[int] = Field(
        default_factory=lambda: [0, 25, 50, 75, 100],
        description="Allowed AV penetration levels (0, 25, 50, 75, 100)"
    )
    
    # Output directories
    output_base_dir: str = Field(default="results", description="Base directory for outputs")
    
    # Additional metadata
    citation: Optional[str] = Field(None, description="Citation for dataset source")
    license: Optional[str] = Field(None, description="Data license")
    version: Optional[str] = Field(None, description="Dataset version")
    notes: Optional[str] = Field(None, description="Additional notes or limitations")
    
    @field_validator("is_synthetic", "is_empirical")
    @classmethod
    def validate_synthetic_empirical_consistency(cls, v, info):
        """Ensure synthetic and empirical flags are mutually exclusive."""
        if info.field_name == "is_empirical" and "is_synthetic" in info.data:
            if info.data["is_synthetic"] and v:
                raise ValueError("Dataset cannot be both synthetic and empirical")
        return v
    
    @field_validator("av_scenarios_allowed")
    @classmethod
    def validate_av_scenarios(cls, v):
        """Ensure AV scenarios are from valid set."""
        valid_levels = {0, 25, 50, 75, 100}
        for level in v:
            if level not in valid_levels:
                raise ValueError(f"Invalid AV penetration level: {level}. Must be one of {valid_levels}")
        return v
    
    def get_dataset_root(self) -> Path:
        """Returns the dataset root directory path."""
        return Path("datasets") / self.id
    
    def get_sumo_network_path(self) -> Path:
        """Returns absolute path to SUMO network file."""
        return self.get_dataset_root() / self.sumo.network_file
    
    def get_sumo_routes_path(self) -> Path:
        """Returns absolute path to SUMO routes file."""
        return self.get_dataset_root() / self.sumo.routes_file
    
    def get_sumo_config_path(self) -> Path:
        """Returns absolute path to SUMO config file."""
        return self.get_dataset_root() / self.sumo.sumocfg_file
    
    def get_raw_data_path(self) -> Optional[Path]:
        """Returns absolute path to raw data directory if specified."""
        if self.raw_data_path:
            return Path(self.raw_data_path)
        return None
    
    def requires_empirical_data(self) -> bool:
        """Returns True if dataset claims to be empirical."""
        return self.is_empirical and not self.is_synthetic


class ReadinessCheckResult(BaseModel):
    """Result of a dataset readiness check."""
    
    dataset_id: str
    status: str  # DatasetStatus value
    findings: List[str] = Field(default_factory=list, description="List of check results/issues")
    checked_at: str = Field(..., description="ISO timestamp of check")
    
    def is_ready(self) -> bool:
        """Returns True if status indicates ready for some usage."""
        return self.status.startswith("READY_")
    
    def is_blocked(self) -> bool:
        """Returns True if status indicates blocked."""
        return self.status.startswith("BLOCKED_")
