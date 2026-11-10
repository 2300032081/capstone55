"""
Tests for dataset configuration schema
"""

import pytest
from pydantic import ValidationError
from src.data.schema import (
    DatasetConfig,
    DatasetCapabilities,
    SumoSection,
    SimulationSection,
    ObservationDefinition
)


class TestDatasetConfig:
    """Test dataset configuration schema validation."""
    
    def test_minimal_valid_config(self):
        """Test minimal valid dataset configuration."""
        config = DatasetConfig(
            id="test_dataset",
            description="Test dataset",
            kind="synthetic",
            sumo=SumoSection(
                network_file="test.net.xml",
                routes_file="test.rou.xml",
                sumocfg_file="test.sumocfg"
            ),
            simulation=SimulationSection(
                duration_seconds=100
            )
        )
        
        assert config.id == "test_dataset"
        assert config.kind == "synthetic"
        assert config.is_synthetic == False  # Default
        assert config.is_empirical == True  # Default
    
    def test_synthetic_empirical_consistency(self):
        """Test synthetic and empirical flags are mutually exclusive."""
        # This should work
        config = DatasetConfig(
            id="test",
            description="Test",
            kind="synthetic",
            is_synthetic=True,
            is_empirical=False,
            sumo=SumoSection(
                network_file="test.net.xml",
                routes_file="test.rou.xml",
                sumocfg_file="test.sumocfg"
            ),
            simulation=SimulationSection(duration_seconds=100)
        )
        assert config.is_synthetic
        assert not config.is_empirical
    
    def test_av_scenario_validation(self):
        """Test AV scenario levels are validated."""
        # Valid levels
        config = DatasetConfig(
            id="test",
            description="Test",
            kind="synthetic",
            av_scenarios_allowed=[0, 25, 50, 75, 100],
            sumo=SumoSection(
                network_file="test.net.xml",
                routes_file="test.rou.xml",
                sumocfg_file="test.sumocfg"
            ),
            simulation=SimulationSection(duration_seconds=100)
        )
        assert config.av_scenarios_allowed == [0, 25, 50, 75, 100]
        
        # Invalid level should fail
        with pytest.raises(ValidationError) as exc_info:
            DatasetConfig(
                id="test",
                description="Test",
                kind="synthetic",
                av_scenarios_allowed=[0, 10, 50],  # 10 is invalid
                sumo=SumoSection(
                    network_file="test.net.xml",
                    routes_file="test.rou.xml",
                    sumocfg_file="test.sumocfg"
                ),
                simulation=SimulationSection(duration_seconds=100)
            )
        
        assert "Invalid AV penetration level" in str(exc_info.value)
    
    def test_kind_validation(self):
        """Test dataset kind must be one of allowed values."""
        # Valid kinds
        for kind in ["trajectory", "aggregate_flow", "synthetic"]:
            config = DatasetConfig(
                id="test",
                description="Test",
                kind=kind,
                sumo=SumoSection(
                    network_file="test.net.xml",
                    routes_file="test.rou.xml",
                    sumocfg_file="test.sumocfg"
                ),
                simulation=SimulationSection(duration_seconds=100)
            )
            assert config.kind == kind
        
        # Invalid kind should fail
        with pytest.raises(ValidationError):
            DatasetConfig(
                id="test",
                description="Test",
                kind="invalid_kind",
                sumo=SumoSection(
                    network_file="test.net.xml",
                    routes_file="test.rou.xml",
                    sumocfg_file="test.sumocfg"
                ),
                simulation=SimulationSection(duration_seconds=100)
            )
    
    def test_get_dataset_root(self):
        """Test dataset root path construction."""
        config = DatasetConfig(
            id="test_dataset",
            description="Test",
            kind="synthetic",
            sumo=SumoSection(
                network_file="test.net.xml",
                routes_file="test.rou.xml",
                sumocfg_file="test.sumocfg"
            ),
            simulation=SimulationSection(duration_seconds=100)
        )
        
        root = config.get_dataset_root()
        assert str(root) == "datasets\\test_dataset" or str(root) == "datasets/test_dataset"
    
    def test_get_sumo_paths(self):
        """Test SUMO file path construction."""
        config = DatasetConfig(
            id="test_dataset",
            description="Test",
            kind="synthetic",
            sumo=SumoSection(
                network_file="sumo/test.net.xml",
                routes_file="sumo/test.rou.xml",
                sumocfg_file="sumo/test.sumocfg"
            ),
            simulation=SimulationSection(duration_seconds=100)
        )
        
        assert "test.net.xml" in str(config.get_sumo_network_path())
        assert "test.rou.xml" in str(config.get_sumo_routes_path())
        assert "test.sumocfg" in str(config.get_sumo_config_path())


class TestObservationDefinition:
    """Test observation definition schema."""
    
    def test_minimal_observation(self):
        """Test minimal observation definition."""
        obs = ObservationDefinition(
            name="test_obs",
            quantity="flow",
            units="veh/hour",
            location="detector"
        )
        
        assert obs.name == "test_obs"
        assert obs.quantity == "flow"
        assert obs.units == "veh/hour"
        assert obs.location == "detector"
    
    def test_observation_with_interval(self):
        """Test observation with time interval."""
        obs = ObservationDefinition(
            name="test_obs",
            quantity="flow",
            units="veh/hour",
            location="detector",
            interval_seconds=300
        )
        
        assert obs.interval_seconds == 300


class TestDatasetCapabilities:
    """Test dataset capabilities schema."""
    
    def test_default_capabilities(self):
        """Test default capabilities are all False."""
        caps = DatasetCapabilities()
        
        assert not caps.supports_trajectories
        assert not caps.supports_flow_counts
        assert not caps.supports_speed_distribution
        assert not caps.supports_headway
        assert not caps.supports_occupancy
        assert not caps.supports_lane_changes
    
    def test_custom_capabilities(self):
        """Test setting specific capabilities."""
        caps = DatasetCapabilities(
            supports_trajectories=True,
            supports_flow_counts=True
        )
        
        assert caps.supports_trajectories
        assert caps.supports_flow_counts
        assert not caps.supports_headway
