"""
Dataset Status Enumeration

Defines dataset readiness states with explicit prerequisite checks.
"""

from enum import Enum


class DatasetStatus(Enum):
    """
    Dataset readiness status with clear progression and blocking conditions.
    
    Status values indicate what level of usage the dataset is ready for.
    All statuses require explicit verification; a config file alone never grants READY status.
    """
    
    # READY statuses (green light for specific use cases)
    READY_FOR_SMOKE_TEST = "READY_FOR_SMOKE_TEST"
    """
    Dataset has minimum viable SUMO network and can run a basic simulation.
    
    Prerequisites:
    - SUMO network file exists and is valid
    - SUMO config file exists and references valid files
    - Routes file exists (even if minimal/synthetic)
    - Can execute one simulation step without crashing
    
    Limitations:
    - May use synthetic/placeholder demand
    - May not have real observation data
    - NOT suitable for calibration or validation claims
    """
    
    READY_FOR_CALIBRATION = "READY_FOR_CALIBRATION"
    """
    Dataset has real observation data suitable for parameter calibration.
    
    Prerequisites:
    - All READY_FOR_SMOKE_TEST prerequisites
    - Raw observation data files exist and are non-empty
    - Observations have required columns (time, location, measurements)
    - At least minimum number of observations (dataset-specific threshold)
    - Observation time range and spatial coverage documented
    - Held-out validation split defined (but not yet verified)
    
    Limitations:
    - Held-out data may not yet be separated
    - Full validation checks not yet performed
    """
    
    READY_FOR_VALIDATION = "READY_FOR_VALIDATION"
    """
    Dataset has verified held-out data never used in calibration.
    
    Prerequisites:
    - All READY_FOR_CALIBRATION prerequisites
    - Held-out split is physically separated or unambiguously marked
    - Held-out data has sufficient observations for independent validation
    - Validation observations match expected schema
    - No overlap between calibration and held-out data (verified)
    
    Use case:
    - Independent validation of calibrated models
    - KPI3 (independent data agreement) measurement
    """
    
    # BLOCKED statuses (red light with specific remediation)
    BLOCKED_MISSING_DATA = "BLOCKED_MISSING_DATA"
    """
    Raw observation data files do not exist or are empty.
    
    Remediation:
    - For NGSIM: Download from FHWA NGSIM repository
    - For PeMS: Fetch from Caltrans PeMS system (requires credentials)
    - For custom datasets: Place raw files in specified paths
    
    Check: File existence and non-zero size
    """
    
    BLOCKED_MISSING_NETWORK = "BLOCKED_MISSING_NETWORK"
    """
    SUMO network or route files do not exist or are invalid.
    
    Remediation:
    - Run network generation script (e.g., scripts/generate_network.py)
    - Run demand generation script (e.g., scripts/generate_demand.py)
    - Verify with: sumo --check-routes or netconvert --check
    
    Check: SUMO files exist, parse without error, referenced files resolve
    """
    
    BLOCKED_INSUFFICIENT_OBSERVATIONS = "BLOCKED_INSUFFICIENT_OBSERVATIONS"
    """
    Data exists but does not meet minimum observation count or coverage requirements.
    
    Remediation:
    - Extend time range of data collection
    - Include additional sensors/locations
    - Relax minimum observation threshold (document justification)
    
    Check: Row count, unique time periods, spatial coverage against config thresholds
    """
    
    BLOCKED_INVALID_CONFIG = "BLOCKED_INVALID_CONFIG"
    """
    Dataset configuration file has schema validation errors or inconsistencies.
    
    Remediation:
    - Fix YAML syntax errors
    - Add missing required fields
    - Correct invalid enum values or field types
    - Ensure referenced paths follow expected structure
    
    Check: Pydantic schema validation
    """
    
    def is_ready(self) -> bool:
        """Returns True if status allows any level of usage."""
        return self.name.startswith("READY_")
    
    def is_blocked(self) -> bool:
        """Returns True if status blocks usage and requires remediation."""
        return self.name.startswith("BLOCKED_")
    
    def allows_simulation(self) -> bool:
        """Returns True if dataset can run SUMO simulations."""
        return self in [
            DatasetStatus.READY_FOR_SMOKE_TEST,
            DatasetStatus.READY_FOR_CALIBRATION,
            DatasetStatus.READY_FOR_VALIDATION
        ]
    
    def allows_calibration(self) -> bool:
        """Returns True if dataset has observation data for calibration."""
        return self in [
            DatasetStatus.READY_FOR_CALIBRATION,
            DatasetStatus.READY_FOR_VALIDATION
        ]
    
    def allows_validation(self) -> bool:
        """Returns True if dataset has verified held-out data."""
        return self == DatasetStatus.READY_FOR_VALIDATION
