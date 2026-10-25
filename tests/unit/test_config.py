"""Unit tests for src/common/config.py"""
import pytest
import yaml
import tempfile
import os
from pathlib import Path
from pydantic import BaseModel, Field
from src.common.config import load_yaml, validate_config, compute_config_hash
from src.common.errors import ConfigError


class SampleConfig(BaseModel):
    """Sample Pydantic model for testing"""
    name: str
    value: int = Field(ge=0, le=100)
    enabled: bool = True


class TestLoadYaml:
    """Tests for load_yaml function"""
    
    def test_load_valid_yaml(self):
        """Load a valid YAML file"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("name: test\nvalue: 42\nenabled: true\n")
            temp_path = f.name
        
        try:
            data = load_yaml(temp_path)
            assert data == {"name": "test", "value": 42, "enabled": True}
        finally:
            os.unlink(temp_path)
    
    def test_load_nonexistent_file(self):
        """Loading nonexistent file raises ConfigError"""
        with pytest.raises(ConfigError, match="Configuration file not found"):
            load_yaml("nonexistent.yaml")
    
    def test_load_invalid_yaml(self):
        """Loading invalid YAML raises ConfigError"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            # Create truly invalid YAML with tab character
            f.write("name: test\n\tinvalid\nvalue: 42\n")
            temp_path = f.name
        
        try:
            with pytest.raises(ConfigError, match="Failed to parse YAML"):
                load_yaml(temp_path)
        finally:
            os.unlink(temp_path)


class TestValidateConfig:
    """Tests for validate_config function"""
    
    def test_validate_valid_config(self):
        """Validate a valid configuration"""
        data = {"name": "test", "value": 50, "enabled": False}
        config = validate_config(data, SampleConfig)
        assert config.name == "test"
        assert config.value == 50
        assert config.enabled is False
    
    def test_validate_missing_required_field(self):
        """Missing required field raises ConfigError"""
        data = {"value": 50}
        with pytest.raises(ConfigError, match="Configuration validation failed"):
            validate_config(data, SampleConfig)
    
    def test_validate_invalid_type(self):
        """Invalid field type raises ConfigError"""
        data = {"name": "test", "value": "not_an_int"}
        with pytest.raises(ConfigError, match="Configuration validation failed"):
            validate_config(data, SampleConfig)
    
    def test_validate_out_of_range(self):
        """Value out of range raises ConfigError"""
        data = {"name": "test", "value": 150}
        with pytest.raises(ConfigError, match="Configuration validation failed"):
            validate_config(data, SampleConfig)


class TestComputeConfigHash:
    """Tests for compute_config_hash function"""
    
    def test_hash_determinism(self):
        """Same config produces same hash"""
        config = {"name": "test", "value": 42, "enabled": True}
        hash1 = compute_config_hash(config)
        hash2 = compute_config_hash(config)
        assert hash1 == hash2
    
    def test_hash_sensitivity_value_change(self):
        """Changing a value produces different hash"""
        config1 = {"name": "test", "value": 42, "enabled": True}
        config2 = {"name": "test", "value": 43, "enabled": True}
        hash1 = compute_config_hash(config1)
        hash2 = compute_config_hash(config2)
        assert hash1 != hash2
    
    def test_hash_sensitivity_key_change(self):
        """Changing a key produces different hash"""
        config1 = {"name": "test", "value": 42}
        config2 = {"name": "test", "count": 42}
        hash1 = compute_config_hash(config1)
        hash2 = compute_config_hash(config2)
        assert hash1 != hash2
    
    def test_hash_sensitivity_order_invariant(self):
        """Key order does not affect hash (JSON serialization sorts keys)"""
        config1 = {"name": "test", "value": 42, "enabled": True}
        config2 = {"enabled": True, "value": 42, "name": "test"}
        hash1 = compute_config_hash(config1)
        hash2 = compute_config_hash(config2)
        assert hash1 == hash2
    
    def test_hash_is_sha256(self):
        """Hash is 64-character hex string (SHA-256)"""
        config = {"name": "test"}
        hash_val = compute_config_hash(config)
        assert len(hash_val) == 64
        assert all(c in "0123456789abcdef" for c in hash_val)
