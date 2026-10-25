"""Unit tests for src/common/errors.py"""
import pytest
from src.common.errors import (
    Robo28Error,
    ConfigError,
    DatasetNotReadyError,
    SumoNotFoundError,
    SimulationError,
    OutputValidationError,
    CalibrationError
)


class TestExceptionMessages:
    """Test that each exception carries an actionable message"""
    
    def test_robo28_error_base(self):
        """Robo28Error base exception with message"""
        error = Robo28Error("Something went wrong in ROBO-28")
        assert "Something went wrong in ROBO-28" in str(error)
    
    def test_config_error_actionable(self):
        """ConfigError provides actionable message"""
        error = ConfigError("Invalid configuration: missing required field 'dataset_id'. Check configs/datasets/registry.yaml")
        assert "missing required field" in str(error)
        assert "configs/datasets/registry.yaml" in str(error)
    
    def test_dataset_not_ready_error_actionable(self):
        """DatasetNotReadyError provides actionable message"""
        error = DatasetNotReadyError("Dataset 'ngsim_i80' not prepared. Run: robo28 datasets prepare --dataset-id ngsim_i80")
        assert "not prepared" in str(error)
        assert "robo28 datasets prepare" in str(error)
    
    def test_sumo_not_found_error_actionable(self):
        """SumoNotFoundError provides actionable message"""
        error = SumoNotFoundError("SUMO_HOME environment variable not set. Install SUMO and set SUMO_HOME to installation directory")
        assert "SUMO_HOME" in str(error)
        assert "Install SUMO" in str(error)
    
    def test_simulation_error_actionable(self):
        """SimulationError provides actionable message"""
        error = SimulationError("SUMO simulation crashed with exit code 1. Check logs/robo28.log for details")
        assert "crashed" in str(error)
        assert "logs/robo28.log" in str(error)
    
    def test_output_validation_error_actionable(self):
        """OutputValidationError provides actionable message"""
        error = OutputValidationError("Expected output file 'trajectories.xml' not found in results/simulation/run_001/")
        assert "not found" in str(error)
        assert "results/simulation/run_001/" in str(error)
    
    def test_calibration_error_actionable(self):
        """CalibrationError provides actionable message"""
        error = CalibrationError("Calibration failed after 100 trials. Objective did not converge. Try increasing n_trials or adjusting parameter bounds")
        assert "failed" in str(error)
        assert "100 trials" in str(error)
        assert "increasing n_trials" in str(error)
    
    def test_exception_inheritance(self):
        """All custom exceptions inherit from Robo28Error"""
        assert issubclass(ConfigError, Robo28Error)
        assert issubclass(DatasetNotReadyError, Robo28Error)
        assert issubclass(SumoNotFoundError, Robo28Error)
        assert issubclass(SimulationError, Robo28Error)
        assert issubclass(OutputValidationError, Robo28Error)
        assert issubclass(CalibrationError, Robo28Error)
    
    def test_exceptions_are_catchable_as_robo28_error(self):
        """Can catch all custom exceptions as Robo28Error"""
        try:
            raise ConfigError("test error")
        except Robo28Error as e:
            assert "test error" in str(e)
