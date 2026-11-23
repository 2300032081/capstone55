"""
Tests for dataset readiness checking
"""

import pytest
from src.data.readiness import check_readiness
from src.data.status import DatasetStatus
from src.data.registry import clear_cache


class TestDatasetReadiness:
    """Test dataset readiness checks."""
    
    def setup_method(self):
        """Clear cache before each test."""
        clear_cache()
    
    def test_sumo_example_ready_for_smoke_test(self):
        """Test sumo_example dataset is ready for smoke testing."""
        result = check_readiness("sumo_example")
        
        assert result.dataset_id == "sumo_example"
        assert result.status == DatasetStatus.READY_FOR_SMOKE_TEST.value
        assert result.is_ready()
        assert not result.is_blocked()
        
        # Should have positive findings
        findings_text = " ".join(result.findings)
        assert "✓" in findings_text
        assert "SUMO network file valid" in findings_text
    
    def test_ngsim_i80_blocked_missing_network(self, tmp_path, monkeypatch):
        """Test NGSIM I-80 is blocked due to missing SUMO files."""
        from src.data.schema import DatasetConfig

        monkeypatch.setattr(DatasetConfig, "get_sumo_network_path", lambda self: tmp_path / "missing.net.xml")
        result = check_readiness("ngsim_i80")
        
        assert result.dataset_id == "ngsim_i80"
        # Should be blocked due to missing network or data
        assert result.is_blocked()
        assert not result.is_ready()
        
        # Should report missing files
        findings_text = " ".join(result.findings)
        assert "✗" in findings_text
        assert ("not found" in findings_text.lower() or 
                "does not exist" in findings_text.lower())
    
    def test_pems_blocked_missing_network(self):
        """Test PeMS is blocked due to missing SUMO files."""
        result = check_readiness("pems")
        
        assert result.dataset_id == "pems"
        assert result.is_blocked()
        assert not result.is_ready()
        
        # Should report missing files
        findings_text = " ".join(result.findings)
        assert "✗" in findings_text
    
    def test_unknown_dataset_blocked_invalid_config(self):
        """Test unknown dataset returns BLOCKED_INVALID_CONFIG."""
        result = check_readiness("does_not_exist")
        
        assert result.dataset_id == "does_not_exist"
        assert result.status == DatasetStatus.BLOCKED_INVALID_CONFIG.value
        assert result.is_blocked()
        
        # Should report config error
        findings_text = " ".join(result.findings)
        assert "✗" in findings_text
        assert "not found" in findings_text.lower()
    
    def test_readiness_result_has_timestamp(self):
        """Test readiness result includes timestamp."""
        result = check_readiness("sumo_example")
        
        assert result.checked_at is not None
        assert len(result.checked_at) > 0
        # Should be ISO format timestamp
        assert "T" in result.checked_at or "-" in result.checked_at
    
    def test_readiness_checks_are_real(self):
        """Test readiness performs real file existence checks."""
        result = check_readiness("sumo_example")
        
        # Should have specific file checks
        findings = result.findings
        
        # Should check network file
        network_checks = [f for f in findings if "network" in f.lower()]
        assert len(network_checks) > 0
        
        # Should check routes file
        route_checks = [f for f in findings if "routes" in f.lower()]
        assert len(route_checks) > 0
        
        # Should check config file
        config_checks = [f for f in findings if "config" in f.lower() or "sumocfg" in f.lower()]
        assert len(config_checks) > 0
