"""
ROBO-28 Exception Hierarchy

All custom exceptions carry actionable error messages for debugging and recovery.
"""


class Robo28Error(Exception):
    """Base exception for all ROBO-28 errors"""
    
    def __init__(self, message: str, details: dict = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}
    
    def __str__(self):
        if self.details:
            details_str = ", ".join(f"{k}={v}" for k, v in self.details.items())
            return f"{self.message} ({details_str})"
        return self.message


class ConfigError(Robo28Error):
    """Configuration file validation or loading error"""
    pass


class DatasetNotReadyError(Robo28Error):
    """
    Dataset not yet procured or processed.
    
    Actionable: Run dataset procurement or processing pipeline first.
    """
    pass


class SumoNotFoundError(Robo28Error):
    """
    SUMO installation not found or SUMO_HOME not set.
    
    Actionable: Install SUMO and set SUMO_HOME environment variable.
    """
    pass


class SimulationError(Robo28Error):
    """
    SUMO simulation execution error.
    
    May indicate invalid network, configuration, or runtime crash.
    """
    pass


class OutputValidationError(Robo28Error):
    """
    Simulation output validation failed.
    
    Expected output files missing or contain invalid data.
    Prevents fabrication of results.
    """
    pass


class CalibrationError(Robo28Error):
    """
    Calibration optimization error.
    
    May indicate non-convergence, invalid parameter space, or fitness function issues.
    """
    pass
