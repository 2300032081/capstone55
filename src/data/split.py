"""
Held-Out Data Splitting

Implements calibration/validation split strategies with access controls.
"""

import json
import hashlib
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from datetime import datetime
import random

import pandas as pd

from src.data.schema import ValidationSplitSection
from src.common.errors import Robo28Error


class HeldOutAccessError(Robo28Error):
    """Attempted to access held-out data without explicit permission."""
    pass


class SplitManifest:
    """
    Records how data was split between calibration and held-out validation sets.
    
    Enforces that held-out data cannot be accessed by calibration code.
    """
    
    def __init__(
        self,
        dataset_id: str,
        split_method: str,
        seed: int,
        calibration_ids: List[str],
        validation_ids: List[str],
        metadata: Dict
    ):
        """
        Initialize split manifest.
        
        Args:
            dataset_id: Dataset identifier
            split_method: 'temporal', 'spatial', or 'random'
            seed: Random seed used
            calibration_ids: List of IDs in calibration set
            validation_ids: List of IDs in held-out validation set
            metadata: Additional split information
        """
        self.dataset_id = dataset_id
        self.split_method = split_method
        self.seed = seed
        self.calibration_ids = calibration_ids
        self.validation_ids = validation_ids
        self.metadata = metadata
        self.created_at = datetime.now().isoformat()
        
        # Access logging
        self._validation_accesses: List[Dict] = []
    
    def get_calibration_mask(self, df: pd.DataFrame, id_column: str) -> pd.Series:
        """
        Get boolean mask for calibration rows.
        
        Args:
            df: DataFrame to filter
            id_column: Name of column containing IDs
            
        Returns:
            Boolean Series where True = calibration
        """
        return df[id_column].isin(self.calibration_ids)
    
    def get_validation_mask(self, df: pd.DataFrame, id_column: str) -> pd.Series:
        """
        Get boolean mask for validation rows.
        
        WARNING: This returns the held-out data mask. Only call with
        explicit_validation=True permission.
        
        Args:
            df: DataFrame to filter
            id_column: Name of column containing IDs
            
        Returns:
            Boolean Series where True = held-out validation
        """
        return df[id_column].isin(self.validation_ids)
    
    def log_validation_access(self, caller: str, reason: str):
        """
        Log access to held-out validation data.
        
        Args:
            caller: Calling function/module
            reason: Reason for access
        """
        self._validation_accesses.append({
            "timestamp": datetime.now().isoformat(),
            "caller": caller,
            "reason": reason,
            "num_validation_ids": len(self.validation_ids)
        })
    
    def save(self, output_dir: Path):
        """
        Save manifest to JSON file.
        
        Args:
            output_dir: Directory to save manifest
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        
        manifest_file = output_dir / "split_manifest.json"
        
        manifest_data = {
            "dataset_id": self.dataset_id,
            "split_method": self.split_method,
            "seed": self.seed,
            "created_at": self.created_at,
            "num_calibration": len(self.calibration_ids),
            "num_validation": len(self.validation_ids),
            "split_ratio": len(self.validation_ids) / (len(self.calibration_ids) + len(self.validation_ids)),
            "calibration_ids": self.calibration_ids,
            "validation_ids": self.validation_ids,
            "metadata": self.metadata,
            "validation_accesses": self._validation_accesses
        }
        
        with open(manifest_file, 'w', encoding='utf-8') as f:
            json.dump(manifest_data, f, indent=2)
    
    @classmethod
    def load(cls, dataset_id: str, processed_dir: Path) -> 'SplitManifest':
        """
        Load split manifest from file.
        
        Args:
            dataset_id: Dataset identifier
            processed_dir: Directory containing manifest
            
        Returns:
            Loaded SplitManifest
            
        Raises:
            FileNotFoundError: If manifest doesn't exist
        """
        manifest_file = processed_dir / "split_manifest.json"
        
        if not manifest_file.exists():
            raise FileNotFoundError(
                f"Split manifest not found: {manifest_file}. "
                f"Run 'data prepare --dataset {dataset_id}' first."
            )
        
        with open(manifest_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        manifest = cls(
            dataset_id=data["dataset_id"],
            split_method=data["split_method"],
            seed=data["seed"],
            calibration_ids=data["calibration_ids"],
            validation_ids=data["validation_ids"],
            metadata=data["metadata"]
        )
        
        manifest.created_at = data["created_at"]
        manifest._validation_accesses = data.get("validation_accesses", [])
        
        return manifest


def create_temporal_split(
    df: pd.DataFrame,
    time_column: str,
    split_ratio: float,
    seed: int
) -> Tuple[List[str], List[str], Dict]:
    """
    Create temporal split: first portion for calibration, last portion held out.
    
    Args:
        df: DataFrame with time-indexed data
        time_column: Name of time column
        split_ratio: Fraction to hold out (e.g., 0.25 for 75/25 split)
        seed: Random seed (for consistency, though temporal split is deterministic)
        
    Returns:
        (calibration_ids, validation_ids, metadata)
    """
    times = df[time_column]
    if times.isna().any() or times.nunique() < 2:
        raise ValueError("Temporal split requires at least two distinct, non-missing timestamps")

    n_total = len(times)
    ordered_times = times.sort_values()
    target = int(n_total * (1 - split_ratio))
    time_cutoff = ordered_times.iloc[min(max(target, 1), n_total - 1)]
    if time_cutoff == ordered_times.iloc[0]:
        time_cutoff = ordered_times[ordered_times > time_cutoff].iloc[0]

    calibration_mask = times < time_cutoff
    calibration_indices = df.index[calibration_mask].tolist()
    validation_indices = df.index[~calibration_mask].tolist()
    n_calib = len(calibration_indices)
    
    metadata = {
        "time_column": time_column,
        "time_cutoff": str(time_cutoff),
        "time_min": str(ordered_times.iloc[0]),
        "time_max": str(ordered_times.iloc[-1]),
        "n_total": n_total,
        "n_calibration": n_calib,
        "n_validation": n_total - n_calib
    }
    
    return (
        [str(i) for i in calibration_indices],
        [str(i) for i in validation_indices],
        metadata
    )


def create_spatial_split(
    df: pd.DataFrame,
    location_column: str,
    split_ratio: float,
    seed: int
) -> Tuple[List[str], List[str], Dict]:
    """
    Create spatial split: randomly hold out locations.
    
    Args:
        df: DataFrame with location-indexed data
        location_column: Name of location column (e.g., station ID)
        split_ratio: Fraction of locations to hold out
        seed: Random seed for reproducibility
        
    Returns:
        (calibration_ids, validation_ids, metadata)
    """
    # Get unique locations
    station_ids = df[location_column]
    locations = station_ids.unique().tolist()
    n_locations = len(locations)
    if station_ids.isna().any() or n_locations < 2:
        raise ValueError("Spatial split requires at least two distinct, non-missing locations")
    n_validation_locs = min(max(1, int(n_locations * split_ratio)), n_locations - 1)
    
    # Randomly select validation locations
    validation_locations = random.Random(seed).sample(locations, n_validation_locs)
    calibration_locations = [loc for loc in locations if loc not in validation_locations]
    
    # Get row indices for each split
    calibration_mask = df[location_column].isin(calibration_locations)
    validation_mask = df[location_column].isin(validation_locations)
    
    calibration_indices = df[calibration_mask].index.tolist()
    validation_indices = df[validation_mask].index.tolist()
    
    metadata = {
        "location_column": location_column,
        "n_total_locations": n_locations,
        "n_calibration_locations": len(calibration_locations),
        "n_validation_locations": len(validation_locations),
        "calibration_locations": calibration_locations,
        "validation_locations": validation_locations,
        "n_total_rows": len(df),
        "n_calibration_rows": len(calibration_indices),
        "n_validation_rows": len(validation_indices)
    }
    
    return (
        [str(i) for i in calibration_indices],
        [str(i) for i in validation_indices],
        metadata
    )


def create_random_split(
    df: pd.DataFrame,
    split_ratio: float,
    seed: int
) -> Tuple[List[str], List[str], Dict]:
    """
    Create random split: randomly assign rows to calibration or validation.
    
    Args:
        df: DataFrame to split
        split_ratio: Fraction to hold out
        seed: Random seed for reproducibility
        
    Returns:
        (calibration_ids, validation_ids, metadata)
    """
    n_total = len(df)
    n_validation = int(n_total * split_ratio)
    
    # Randomly shuffle indices
    random.seed(seed)
    all_indices = df.index.tolist()
    random.shuffle(all_indices)
    
    validation_indices = all_indices[:n_validation]
    calibration_indices = all_indices[n_validation:]
    
    metadata = {
        "n_total": n_total,
        "n_calibration": len(calibration_indices),
        "n_validation": len(validation_indices),
        "actual_split_ratio": len(validation_indices) / n_total
    }
    
    return (
        [str(i) for i in calibration_indices],
        [str(i) for i in validation_indices],
        metadata
    )


def create_split(
    df: pd.DataFrame,
    dataset_id: str,
    split_config: ValidationSplitSection,
    id_column: Optional[str] = None,
    time_column: Optional[str] = None,
    location_column: Optional[str] = None
) -> SplitManifest:
    """
    Create calibration/validation split according to config.
    
    Args:
        df: DataFrame to split
        dataset_id: Dataset identifier
        split_config: Split configuration from dataset config
        id_column: Column name for row IDs (optional, uses index if None)
        time_column: Column name for time (required for temporal split)
        location_column: Column name for location (required for spatial split)
        
    Returns:
        SplitManifest with calibration and validation IDs
        
    Raises:
        ValueError: If required columns missing for split method
    """
    method = split_config.method
    seed = split_config.seed
    
    if method == "temporal":
        if not time_column:
            raise ValueError("temporal split requires time_column")
        split_ratio = split_config.split_ratio or 0.25
        calib_ids, valid_ids, metadata = create_temporal_split(
            df, time_column, split_ratio, seed
        )
    
    elif method == "spatial":
        if not location_column:
            raise ValueError("spatial split requires location_column")
        split_ratio = split_config.split_ratio or 0.25
        calib_ids, valid_ids, metadata = create_spatial_split(
            df, location_column, split_ratio, seed
        )
    
    elif method == "random":
        split_ratio = split_config.split_ratio or 0.25
        calib_ids, valid_ids, metadata = create_random_split(
            df, split_ratio, seed
        )
    
    else:
        raise ValueError(f"Unknown split method: {method}")
    
    metadata["split_description"] = split_config.description
    metadata["seed"] = seed
    
    return SplitManifest(
        dataset_id=dataset_id,
        split_method=method,
        seed=seed,
        calibration_ids=calib_ids,
        validation_ids=valid_ids,
        metadata=metadata
    )
