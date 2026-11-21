"""Unit tests for src/cli/main.py"""
import pytest
import subprocess


class TestCLIStubs:
    """Test CLI stub commands exit with code 2 and print NOT IMPLEMENTED"""
    
    def test_datasets_list_implemented(self):
        """datasets list is now implemented (Prompt 3)"""
        result = subprocess.run(
            [r"venv\Scripts\python.exe", "-m", "src.cli.main", "datasets", "list"],
            cwd="d:/ROBO-28-v2",
            capture_output=True,
            text=True,
            encoding='utf-8'
        )
        assert result.returncode == 0
        assert "sumo_example" in result.stdout or "sumo_example" in result.stderr
    
    def test_datasets_info_requires_arg(self):
        """datasets info requires dataset ID (Prompt 3)"""
        # Test with missing argument (should show help or error)
        result = subprocess.run(
            [r"venv\Scripts\python.exe", "-m", "src.cli.main", "datasets", "info"],
            cwd="d:/ROBO-28-v2",
            capture_output=True,
            text=True
        )
        # Should fail due to missing required argument
        assert result.returncode != 0
    
    def test_simulation_run_requires_args(self):
        """simulation run requires dataset, scenario, and seed"""
        result = subprocess.run(
            ["python", "-m", "src.cli.main", "simulation", "run", "--dataset", "sumo_example"],
            cwd="d:/ROBO-28-v2",
            capture_output=True,
            text=True
        )
        assert result.returncode == 2
        assert "required" in result.stderr.lower() or "error" in result.stderr.lower()
    
    def test_calibration_run_requires_trial_arguments(self):
        """Calibration rejects a run with missing trial arguments."""
        result = subprocess.run(
            ["python", "-m", "src.cli.main", "calibration", "run", "--config", "test.yaml", "--dataset", "ngsim_i80"],
            cwd="d:/ROBO-28-v2",
            capture_output=True,
            text=True
        )
        assert result.returncode == 2
        assert "--objective, --bounds, --seed, --budget" in result.stderr
    
    def test_experiments_run_stub(self):
        """experiments run exits with code 2"""
        result = subprocess.run(
            ["python", "-m", "src.cli.main", "experiments", "run", "--config", "test.yaml"],
            cwd="d:/ROBO-28-v2",
            capture_output=True,
            text=True
        )
        assert result.returncode == 2
        assert "NOT IMPLEMENTED" in result.stdout
    
    def test_evaluation_stability_stub(self):
        """evaluation stability exits with code 2"""
        result = subprocess.run(
            ["python", "-m", "src.cli.main", "evaluation", "stability", "exp_001"],
            cwd="d:/ROBO-28-v2",
            capture_output=True,
            text=True
        )
        assert result.returncode == 2
        assert "NOT IMPLEMENTED" in result.stdout
    
    def test_pipeline_full_stub(self):
        """pipeline full exits with code 2"""
        result = subprocess.run(
            ["python", "-m", "src.cli.main", "pipeline", "full", "--config", "test.yaml"],
            cwd="d:/ROBO-28-v2",
            capture_output=True,
            text=True
        )
        assert result.returncode == 2
        assert "NOT IMPLEMENTED" in result.stdout
