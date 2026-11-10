"""
Tests for dataset registry
"""

import pytest
from pathlib import Path
from src.data.registry import discover_datasets, load_dataset_config, clear_cache
from src.common.errors import ConfigError


class TestDatasetRegistry:
    """Test dataset registry discovery and loading."""
    
    def setup_method(self):
        """Clear cache before each test."""
        clear_cache()
    
    def test_discover_datasets(self):
        """Test dataset discovery from configs/datasets/."""
        datasets = discover_datasets()
        
        # Should find all configured datasets
        assert isinstance(datasets, list)
        assert len(datasets) >= 3  # At least sumo_example, ngsim_i80, pems
        assert "sumo_example" in datasets
        assert "ngsim_i80" in datasets
        assert "pems" in datasets
        
        # Should be sorted
        assert datasets == sorted(datasets)
    
    def test_load_valid_dataset_config(self):
        """Test loading a valid dataset configuration."""
        config = load_dataset_config("sumo_example")
        
        assert config.id == "sumo_example"
        assert config.kind == "synthetic"
        assert config.is_synthetic == True
        assert config.description is not None
    
    def test_load_unknown_dataset(self):
        """Test loading unknown dataset raises ConfigError."""
        with pytest.raises(ConfigError) as exc_info:
            load_dataset_config("does_not_exist")
        
        assert "not found" in str(exc_info.value).lower()
        assert "available datasets" in str(exc_info.value).lower()
    
    def test_config_caching(self):
        """Test configs are cached after first load."""
        # First load
        config1 = load_dataset_config("sumo_example")
        
        # Second load should return same instance (cached)
        config2 = load_dataset_config("sumo_example")
        
        assert config1 is config2
    
    def test_force_reload_bypasses_cache(self):
        """Test force_reload bypasses cache."""
        # First load
        config1 = load_dataset_config("sumo_example")
        
        # Force reload
        config2 = load_dataset_config("sumo_example", force_reload=True)
        
        # Should be different instances
        assert config1 is not config2
        # But should have same content
        assert config1.id == config2.id
    
    def test_load_ngsim_config(self):
        """Test loading NGSIM I-80 config."""
        config = load_dataset_config("ngsim_i80")
        
        assert config.id == "ngsim_i80"
        assert config.kind == "trajectory"
        assert config.is_empirical == True
        assert config.capabilities.supports_trajectories == True
    
    def test_load_pems_config(self):
        """Test loading PeMS config."""
        config = load_dataset_config("pems")
        
        assert config.id == "pems"
        assert config.kind == "aggregate_flow"
        assert config.is_empirical == True
        assert config.capabilities.supports_trajectories == False  # PeMS is aggregate only
        assert config.capabilities.supports_flow_counts == True
