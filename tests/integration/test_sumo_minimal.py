"""
Integration test for minimal SUMO scenario

Tests real SUMO execution via TraCI with the mini_sumo fixture.
"""

import pytest
from pathlib import Path
import subprocess

from src.simulation.runner import run_sumo
from src.simulation.output_validation import validate_outputs_simple
from src.common.errors import SimulationError, SumoNotFoundError, OutputValidationError


# Check if SUMO is available
def is_sumo_available() -> bool:
    """Check if SUMO is installed and available"""
    try:
        result = subprocess.run(
            ["sumo", "--version"],
            capture_output=True,
            timeout=5
        )
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


# Skip marker if SUMO not available
requires_sumo = pytest.mark.skipif(
    not is_sumo_available(),
    reason="SUMO not installed or not available on PATH"
)


@requires_sumo
class TestSumoMinimal:
    """Integration tests for minimal SUMO scenario"""
    
    def test_mini_sumo_completes(self, tmp_path):
        """Test that mini SUMO scenario runs to completion"""
        # Locate mini_sumo fixture
        repo_root = Path(__file__).parent.parent.parent
        sumocfg = repo_root / "tests" / "fixtures" / "mini_sumo" / "mini.sumocfg"
        
        assert sumocfg.exists(), f"Mini SUMO config not found: {sumocfg}"
        
        # Record fixture directory state before run
        fixture_dir = sumocfg.parent
        files_before = set(fixture_dir.glob("*.xml"))
        
        # Run simulation
        result = run_sumo(
            sumocfg=sumocfg,
            seed=42,
            duration=200,
            use_gui=False,
            timeout_s=60,
            output_dir=tmp_path
        )
        
        # Verify execution
        assert result.success, f"Simulation failed: {result.error_message}"
        assert result.steps_completed > 0, "No steps completed"
        assert result.departed_vehicles > 0, "No vehicles departed"
        
        # Log file should exist in output_dir
        assert result.log_file.exists(), f"Log file not created: {result.log_file}"
        assert result.log_file.parent == tmp_path, "Log file not in output_dir"
        
        # Outputs should be in output_dir, not fixture directory
        tripinfo_in_output = tmp_path / f"{result.run_id}_tripinfo.xml"
        summary_in_output = tmp_path / f"{result.run_id}_summary.xml"
        assert tripinfo_in_output.exists(), f"tripinfo not in output_dir: {tripinfo_in_output}"
        assert summary_in_output.exists(), f"summary not in output_dir: {summary_in_output}"
        
        # Fixture directory should not have new files
        files_after = set(fixture_dir.glob("*.xml"))
        new_files = files_after - files_before
        assert len(new_files) == 0, f"Fixture directory was modified: {new_files}"
    
    @requires_sumo
    def test_mini_sumo_outputs_valid(self, tmp_path):
        """Test that mini SUMO scenario produces valid outputs"""
        # Locate mini_sumo fixture
        repo_root = Path(__file__).parent.parent.parent
        sumocfg = repo_root / "tests" / "fixtures" / "mini_sumo" / "mini.sumocfg"
        
        # Run simulation
        result = run_sumo(
            sumocfg=sumocfg,
            seed=42,
            duration=200,
            use_gui=False,
            timeout_s=60,
            output_dir=tmp_path
        )
        
        # Outputs should be in tmp_path
        tripinfo_file = tmp_path / f"{result.run_id}_tripinfo.xml"
        assert tripinfo_file.exists(), f"tripinfo not found: {tripinfo_file}"
        
        # Validate tripinfo.xml
        validation = validate_outputs_simple(tmp_path)
        
        assert validation.valid, f"Output validation failed: {validation.error_messages}"
        assert validation.trip_count > 0, f"No trips completed: {validation.trip_count}"
    
    @requires_sumo
    def test_missing_sumocfg_raises_error(self, tmp_path):
        """Test that missing config file raises SimulationError"""
        nonexistent = tmp_path / "nonexistent.sumocfg"
        
        with pytest.raises(SimulationError, match="not found"):
            run_sumo(
                sumocfg=nonexistent,
                seed=42,
                duration=10,
                use_gui=False,
                timeout_s=10,
                output_dir=tmp_path
            )
    
    @requires_sumo
    def test_invalid_sumocfg_content(self, tmp_path):
        """Test that invalid sumocfg content raises SimulationError"""
        # Create invalid sumocfg (references non-existent network)
        invalid_cfg = tmp_path / "invalid.sumocfg"
        invalid_cfg.write_text("""<?xml version="1.0"?>
<configuration>
    <input>
        <net-file value="nonexistent.net.xml"/>
        <route-files value="nonexistent.rou.xml"/>
    </input>
</configuration>""")
        
        with pytest.raises(SimulationError):
            run_sumo(
                sumocfg=invalid_cfg,
                seed=42,
                duration=10,
                use_gui=False,
                timeout_s=10,
                output_dir=tmp_path
            )
    
    @requires_sumo
    def test_timeout_raises_error(self, tmp_path):
        """Test that timeout raises SimulationError"""
        # Create a longer-running scenario by using higher duration
        repo_root = Path(__file__).parent.parent.parent
        sumocfg = repo_root / "tests" / "fixtures" / "mini_sumo" / "mini.sumocfg"
        
        # Use very small timeout (0.1 seconds) - should timeout during startup/early steps
        with pytest.raises(SimulationError, match="timeout"):
            run_sumo(
                sumocfg=sumocfg,
                seed=42,
                duration=1000,  # Long duration
                use_gui=False,
                timeout_s=0.1,  # Tiny timeout
                output_dir=tmp_path
            )
    
    @requires_sumo
    def test_empty_tripinfo_fails_validation(self, tmp_path):
        """Test that empty tripinfo file fails validation"""
        # Create empty tripinfo file
        tripinfo_file = tmp_path / "run_test_tripinfo.xml"
        tripinfo_file.write_text("")
        
        with pytest.raises(OutputValidationError, match="empty"):
            validate_outputs_simple(tmp_path)
    
    @requires_sumo
    def test_corrupt_tripinfo_fails_validation(self, tmp_path):
        """Test that corrupt tripinfo file fails validation"""
        # Create corrupt (invalid XML) tripinfo file
        tripinfo_file = tmp_path / "run_test_tripinfo.xml"
        tripinfo_file.write_text("<invalid xml<>")
        
        with pytest.raises(OutputValidationError, match="not valid XML"):
            validate_outputs_simple(tmp_path)
