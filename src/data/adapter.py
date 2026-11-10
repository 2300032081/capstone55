"""
Dataset Adapter Interface

Abstract base class for dataset-specific operations.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List
from pathlib import Path
import pandas as pd

from src.data.schema import DatasetConfig
from src.data.status import DatasetStatus


class DatasetAdapter(ABC):
    """
    Abstract adapter for dataset-specific operations.
    
    Each dataset type (NGSIM, PeMS, synthetic) implements this interface
    to provide uniform access to heterogeneous data sources.
    """
    
    def __init__(self, config: DatasetConfig):
        """
        Initialize adapter with dataset configuration.
        
        Args:
            config: Validated dataset configuration
        """
        self.config = config
        self.dataset_id = config.id
    
    @abstractmethod
    def validate_raw(self) -> tuple[bool, List[str]]:
        """
        Validate raw data files exist and meet minimum requirements.
        
        Returns:
            (is_valid, issues): Tuple of validation status and list of issues found
        """
        pass
    
    @abstractmethod
    def prepare(self, force: bool = False) -> Path:
        """
        Prepare/process raw data into standardized format.
        
        Args:
            force: If True, reprocess even if processed data exists
            
        Returns:
            Path to processed data directory
        """
        pass
    
    @abstractmethod
    def observations(self, time_range: tuple = None, locations: List[str] = None) -> pd.DataFrame:
        """
        Load observations matching criteria.
        
        Args:
            time_range: Optional (start_time, end_time) tuple to filter
            locations: Optional list of location IDs to filter
            
        Returns:
            DataFrame with standardized observation schema
        """
        pass
    
    @abstractmethod
    def describe(self) -> Dict[str, Any]:
        """
        Return summary statistics and metadata.
        
        Returns:
            Dict with keys:
                - num_observations: Total observation count
                - time_range: (min, max) timestamp
                - locations: List of unique location IDs
                - data_quality: Quality metrics (completeness, etc.)
        """
        pass
    
    def get_status(self) -> DatasetStatus:
        """
        Determine current readiness status.
        
        This is a convenience wrapper around the readiness check.
        Subclasses can override for dataset-specific logic.
        
        Returns:
            Current DatasetStatus
        """
        from src.data.readiness import check_readiness
        result = check_readiness(self.dataset_id)
        return DatasetStatus(result.status)
    
    def supports_analysis(self, analysis_type: str) -> bool:
        """
        Check if dataset supports a specific analysis type.
        
        Args:
            analysis_type: One of 'smoke_test', 'flow_calibration', 
                          'speed_calibration', 'trajectory_calibration',
                          'validation', 'av_experiments'
        
        Returns:
            True if analysis is supported
        """
        caps = self.config.capabilities
        status = self.get_status()
        
        if analysis_type == "smoke_test":
            return status.allows_simulation()
        elif analysis_type == "flow_calibration":
            return status.allows_calibration() and caps.supports_flow_counts
        elif analysis_type == "speed_calibration":
            return status.allows_calibration() and caps.supports_speed_distribution
        elif analysis_type == "headway_calibration":
            return status.allows_calibration() and caps.supports_headway
        elif analysis_type == "trajectory_calibration":
            return status.allows_calibration() and caps.supports_trajectories
        elif analysis_type == "validation":
            return status.allows_validation()
        elif analysis_type == "av_experiments":
            return status.allows_simulation() and len(self.config.av_scenarios_allowed) > 1
        else:
            return False
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(dataset_id='{self.dataset_id}')"
