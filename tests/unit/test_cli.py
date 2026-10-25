"""Unit tests for src/cli/main.py"""
import pytest
import subprocess


class TestCLIStubs:
    """Test CLI stub commands exit with code 2 and print NOT IMPLEMENTED"""
    
    def test_datasets_list_stub(self):
        """datasets list exits with code 2"""
        result = subprocess.run(
            ["python", "-m", "src.cli.main", "datasets", "list"],
            cwd="d:/ROBO-28-v2",
            capture_output=True,
            text=True
        )
        assert result.returncode == 2
        assert "NOT IMPLEMENTED" in result.stdout
    
    def test_datasets_info_stub(self):
        """datasets info exits with code 2"""
        result = subprocess.run(
            ["python", "-m", "src.cli.main", "datasets", "info", "ngsim_i80"],
            cwd="d:/ROBO-28-v2",
            capture_output=True,
            text=True
        )
        assert result.returncode == 2
        assert "NOT IMPLEMENTED" in result.stdout
    
    def test_simulation_run_stub(self):
        """simulation run exits with code 2"""
        result = subprocess.run(
            ["python", "-m", "src.cli.main", "simulation", "run", "--config", "test.yaml"],
            cwd="d:/ROBO-28-v2",
            capture_output=True,
            text=True
        )
        assert result.returncode == 2
        assert "NOT IMPLEMENTED" in result.stdout
    
    def test_calibration_run_stub(self):
        """calibration run exits with code 2"""
        result = subprocess.run(
            ["python", "-m", "src.cli.main", "calibration", "run", "--config", "test.yaml", "--dataset", "ngsim_i80"],
            cwd="d:/ROBO-28-v2",
            capture_output=True,
            text=True
        )
        assert result.returncode == 2
        assert "NOT IMPLEMENTED" in result.stdout
    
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
