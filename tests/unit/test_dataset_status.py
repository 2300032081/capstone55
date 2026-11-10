"""
Tests for dataset status enumeration
"""

import pytest
from src.data.status import DatasetStatus


class TestDatasetStatus:
    """Test dataset status enum and methods."""
    
    def test_ready_statuses_identified(self):
        """Test is_ready() identifies all READY statuses."""
        ready_statuses = [
            DatasetStatus.READY_FOR_SMOKE_TEST,
            DatasetStatus.READY_FOR_CALIBRATION,
            DatasetStatus.READY_FOR_VALIDATION
        ]
        
        for status in ready_statuses:
            assert status.is_ready(), f"{status} should be identified as ready"
            assert not status.is_blocked(), f"{status} should not be blocked"
    
    def test_blocked_statuses_identified(self):
        """Test is_blocked() identifies all BLOCKED statuses."""
        blocked_statuses = [
            DatasetStatus.BLOCKED_MISSING_DATA,
            DatasetStatus.BLOCKED_MISSING_NETWORK,
            DatasetStatus.BLOCKED_INSUFFICIENT_OBSERVATIONS,
            DatasetStatus.BLOCKED_INVALID_CONFIG
        ]
        
        for status in blocked_statuses:
            assert status.is_blocked(), f"{status} should be identified as blocked"
            assert not status.is_ready(), f"{status} should not be ready"
    
    def test_allows_simulation(self):
        """Test allows_simulation() for different statuses."""
        # Should allow simulation
        assert DatasetStatus.READY_FOR_SMOKE_TEST.allows_simulation()
        assert DatasetStatus.READY_FOR_CALIBRATION.allows_simulation()
        assert DatasetStatus.READY_FOR_VALIDATION.allows_simulation()
        
        # Should not allow simulation
        assert not DatasetStatus.BLOCKED_MISSING_DATA.allows_simulation()
        assert not DatasetStatus.BLOCKED_MISSING_NETWORK.allows_simulation()
    
    def test_allows_calibration(self):
        """Test allows_calibration() for different statuses."""
        # Should allow calibration
        assert DatasetStatus.READY_FOR_CALIBRATION.allows_calibration()
        assert DatasetStatus.READY_FOR_VALIDATION.allows_calibration()
        
        # Should not allow calibration
        assert not DatasetStatus.READY_FOR_SMOKE_TEST.allows_calibration()
        assert not DatasetStatus.BLOCKED_MISSING_DATA.allows_calibration()
    
    def test_allows_validation(self):
        """Test allows_validation() for different statuses."""
        # Only validation-ready allows validation
        assert DatasetStatus.READY_FOR_VALIDATION.allows_validation()
        
        # Others should not
        assert not DatasetStatus.READY_FOR_SMOKE_TEST.allows_validation()
        assert not DatasetStatus.READY_FOR_CALIBRATION.allows_validation()
        assert not DatasetStatus.BLOCKED_MISSING_DATA.allows_validation()
