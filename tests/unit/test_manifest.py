"""Unit tests for src/common/manifest.py"""
import pytest
import json
import tempfile
import os
from datetime import datetime
from pathlib import Path
from src.common.manifest import RunManifest


class TestRunManifest:
    """Tests for RunManifest dataclass"""
    
    def test_manifest_creation(self):
        """Create a RunManifest with all fields"""
        manifest = RunManifest(
            run_id="run_20261025_143022_ngsim_i80_av0",
            dataset_id="ngsim_i80",
            config_hash="abc123",
            scenario="baseline",
            calibration_id=None,
            seed=1234,
            sumo_version="1.15.0",
            traci_version="1.15.0",
            start_time="2026-10-25T14:30:22Z",
            end_time="2026-10-25T14:35:18Z",
            status="COMPLETED"
        )
        manifest.add_output_path("trajectories", Path("results/sim/traj.xml"))
        
        assert manifest.run_id == "run_20261025_143022_ngsim_i80_av0"
        assert manifest.dataset_id == "ngsim_i80"
        assert manifest.seed == 1234
        assert manifest.status == "COMPLETED"
        assert "trajectories" in manifest.output_paths
    
    def test_manifest_write_read_roundtrip(self):
        """Write manifest to JSON and read it back"""
        original = RunManifest(
            run_id="run_test_001",
            dataset_id="test_dataset",
            config_hash="def456",
            scenario="test_scenario",
            calibration_id="cal_001",
            seed=5678,
            sumo_version="1.15.0",
            traci_version="1.15.0",
            start_time="2026-10-25T10:00:00Z",
            end_time="2026-10-25T10:15:00Z",
            status="COMPLETED"
        )
        original.add_output_path("trajectories", Path("results/test/traj.xml"))
        original.add_output_path("emissions", Path("results/test/emissions.xml"))
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            temp_path = f.name
        
        try:
            # Write to file
            original.save(Path(temp_path))
            
            # Read back
            restored = RunManifest.load(Path(temp_path))
            
            # Verify all fields match
            assert restored.run_id == original.run_id
            assert restored.dataset_id == original.dataset_id
            assert restored.config_hash == original.config_hash
            assert restored.scenario == original.scenario
            assert restored.calibration_id == original.calibration_id
            assert restored.seed == original.seed
            assert restored.sumo_version == original.sumo_version
            assert restored.traci_version == original.traci_version
            assert restored.start_time == original.start_time
            assert restored.end_time == original.end_time
            assert restored.status == original.status
            assert restored.output_paths == original.output_paths
        finally:
            os.unlink(temp_path)
    
    def test_manifest_minimal_fields(self):
        """Create manifest with only required fields"""
        manifest = RunManifest(
            run_id="run_minimal",
            dataset_id="dataset_minimal",
            config_hash="hash123",
            scenario="scenario_minimal"
        )
        assert manifest.run_id == "run_minimal"
        assert manifest.status == "INITIALIZED"
        assert manifest.seed is None
