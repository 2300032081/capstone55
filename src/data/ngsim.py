"""
NGSIM Dataset Adapter

Handles NGSIM I-80 trajectory data ingestion, validation, and processing.
"""

import hashlib
import json
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import warnings

import pandas as pd
import numpy as np

from src.data.adapter import DatasetAdapter
from src.data.schema import DatasetConfig
from src.data.split import create_split, SplitManifest
from src.common.errors import Robo28Error, DatasetNotReadyError


# Unit conversion constants
FEET_TO_METERS = 0.3048
FT_PER_SEC_TO_M_PER_SEC = 0.3048
FT_PER_SEC2_TO_M_PER_SEC2 = 0.3048


class NgsimAdapter(DatasetAdapter):
    """
    Adapter for NGSIM trajectory data.
    
    Handles:
    - CSV parsing with header detection
    - Unit conversion (feet → meters, ft/s → m/s)
    - Sampling interval detection
    - Quality checks (duplicates, monotonicity, impossible values)
    - Aggregate computation (flow, speed, density by lane and interval)
    - Held-out split (temporal)
    """
    
    # Required columns (standard NGSIM format)
    REQUIRED_COLUMNS = [
        "Vehicle_ID", "Frame_ID", "Local_X", "Local_Y",
        "v_Vel", "Lane_ID"
    ]
    
    # Optional but expected columns
    OPTIONAL_COLUMNS = [
        "Global_Time", "v_Acc", "v_Length", "v_Width", "v_Class",
        "Preceding", "Following", "Space_Headway", "Time_Headway"
    ]
    
    # Quality thresholds (configurable)
    MAX_SPEED_M_S = 50.0  # ~180 km/h, ~112 mph
    MAX_ACCEL_M_S2 = 10.0  # ~1g
    MAX_DECEL_M_S2 = 15.0  # Emergency braking
    
    def validate_raw(self) -> Tuple[bool, List[str]]:
        """
        Validate raw NGSIM data files.
        
        Returns:
            (is_valid, issues): Validation result and list of issues
        """
        issues = []
        
        raw_path = self.config.get_raw_data_path()
        
        if not raw_path or not raw_path.exists():
            issues.append(f"Raw data path does not exist: {raw_path}")
            return (False, issues)
        
        # Find CSV/TXT files
        data_files = list(raw_path.glob("*.txt")) + list(raw_path.glob("*.csv"))
        
        if not data_files:
            issues.append(f"No .txt or .csv files found in {raw_path}")
            return (False, issues)
        
        issues.append(f"Found {len(data_files)} data file(s)")
        
        # Check first file for required columns
        try:
            df = pd.read_csv(data_files[0], nrows=10)
            missing = [col for col in self.REQUIRED_COLUMNS if col not in df.columns]
            
            if missing:
                issues.append(f"Missing required columns: {missing}")
                issues.append(f"Available columns: {list(df.columns)}")
                return (False, issues)
            
            issues.append(f"All required columns present")
            return (True, issues)
        
        except Exception as e:
            issues.append(f"Error reading file: {e}")
            return (False, issues)
    
    def prepare(self, force: bool = False) -> Path:
        """
        Process raw NGSIM data.
        
        Steps:
        1. Read CSV files
        2. Convert units to SI
        3. Detect sampling interval
        4. Quality checks
        5. Compute aggregates
        6. Create held-out split
        7. Write processed data and provenance
        
        Args:
            force: If True, reprocess even if processed data exists
            
        Returns:
            Path to processed data directory
        """
        processed_path = Path(self.config.processed_data_path)
        
        # Check if already processed
        if not force and (processed_path / "provenance.json").exists():
            print(f"Processed data already exists. Use force=True to reprocess.")
            return processed_path
        
        processed_path.mkdir(parents=True, exist_ok=True)
        
        # Read raw data
        print("Reading raw trajectory data...")
        df_raw = self._read_raw_files()
        
        print(f"Loaded {len(df_raw):,} trajectory rows")
        print(f"Unique vehicles: {df_raw['Vehicle_ID'].nunique():,}")
        
        # Convert units
        print("Converting units to SI...")
        df_si = self._convert_units(df_raw)
        
        # Detect properties
        print("Detecting data properties...")
        properties = self._detect_properties(df_si)
        
        # Quality checks
        print("Running quality checks...")
        quality_report = self._run_quality_checks(df_si)
        
        # Compute aggregates
        print("Computing aggregates...")
        aggregates = self._compute_aggregates(df_si, interval_seconds=300)
        
        # Create split
        print("Creating calibration/validation split...")
        split_manifest = self._create_split(df_si)
        
        # Write outputs
        print("Writing processed data...")
        self._write_processed_data(df_si, aggregates, processed_path)
        
        # Write provenance
        print("Writing provenance...")
        self._write_provenance(
            processed_path,
            properties,
            quality_report,
            split_manifest
        )
        
        print(f"[OK] Processing complete: {processed_path}")
        return processed_path
    
    def _read_raw_files(self) -> pd.DataFrame:
        """Read and concatenate all raw CSV/TXT files."""
        raw_path = self.config.get_raw_data_path()
        
        if not raw_path or not raw_path.exists():
            raise DatasetNotReadyError(
                f"Raw data path does not exist: {raw_path}",
                details={"dataset_id": self.dataset_id}
            )
        
        data_files = sorted(list(raw_path.glob("*.txt")) + list(raw_path.glob("*.csv")))
        
        if not data_files:
            raise DatasetNotReadyError(
                f"No data files found in {raw_path}",
                details={"dataset_id": self.dataset_id}
            )
        
        dfs = []
        for file_path in data_files:
            print(f"  Reading {file_path.name}...")
            df = pd.read_csv(file_path)
            
            # Check required columns
            missing = [col for col in self.REQUIRED_COLUMNS if col not in df.columns]
            if missing:
                raise ValueError(
                    f"File {file_path.name} missing required columns: {missing}"
                )
            
            dfs.append(df)
        
        return pd.concat(dfs, ignore_index=True)
    
    def _convert_units(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Convert US customary units to SI.
        
        Converts:
        - Positions (feet → meters)
        - Velocity (ft/s → m/s)
        - Acceleration (ft/s² → m/s²)
        - Headway distances (feet → meters)
        """
        df = df.copy()
        
        # Position columns
        for col in ["Local_X", "Local_Y", "Global_X", "Global_Y"]:
            if col in df.columns:
                df[col] = df[col] * FEET_TO_METERS
        
        # Velocity
        if "v_Vel" in df.columns:
            df["v_Vel"] = df["v_Vel"] * FT_PER_SEC_TO_M_PER_SEC
        
        # Acceleration
        if "v_Acc" in df.columns:
            df["v_Acc"] = df["v_Acc"] * FT_PER_SEC2_TO_M_PER_SEC2
        
        # Vehicle dimensions
        for col in ["v_Length", "v_Width"]:
            if col in df.columns:
                df[col] = df[col] * FEET_TO_METERS
        
        # Space headway
        if "Space_Headway" in df.columns:
            df["Space_Headway"] = df["Space_Headway"] * FEET_TO_METERS
        
        return df
    
    def _detect_properties(self, df: pd.DataFrame) -> Dict:
        """Detect dataset properties from data."""
        properties = {}
        
        # Time range
        if "Global_Time" in df.columns:
            # Global_Time is in milliseconds
            time_ms = df["Global_Time"]
            properties["time_min_ms"] = int(time_ms.min())
            properties["time_max_ms"] = int(time_ms.max())
            properties["duration_seconds"] = (time_ms.max() - time_ms.min()) / 1000.0
            
            # Detect sampling interval
            time_diffs = df.groupby("Vehicle_ID")["Global_Time"].diff()
            properties["sampling_interval_ms"] = float(time_diffs.mode().iloc[0])
            properties["sampling_rate_hz"] = 1000.0 / properties["sampling_interval_ms"]
        
        # Spatial extent
        if "Local_X" in df.columns:
            properties["x_min_m"] = float(df["Local_X"].min())
            properties["x_max_m"] = float(df["Local_X"].max())
        
        if "Local_Y" in df.columns:
            properties["y_min_m"] = float(df["Local_Y"].min())
            properties["y_max_m"] = float(df["Local_Y"].max())
            properties["corridor_length_m"] = properties["y_max_m"] - properties["y_min_m"]
        
        # Lane information
        if "Lane_ID" in df.columns:
            properties["num_lanes"] = int(df["Lane_ID"].nunique())
            properties["lane_ids"] = sorted(df["Lane_ID"].unique().tolist())
        
        # Vehicle counts
        properties["num_vehicles"] = int(df["Vehicle_ID"].nunique())
        properties["num_trajectory_points"] = len(df)
        
        # Vehicle classes
        if "v_Class" in df.columns:
            class_counts = df.groupby("v_Class")["Vehicle_ID"].nunique().to_dict()
            properties["vehicle_class_counts"] = {int(k): int(v) for k, v in class_counts.items()}
        
        return properties
    
    def _run_quality_checks(self, df: pd.DataFrame) -> Dict:
        """Run data quality checks and return report."""
        report = {}
        
        # Check for duplicate vehicle-frame pairs
        duplicates = df.duplicated(subset=["Vehicle_ID", "Frame_ID"], keep=False)
        report["num_duplicate_vehicle_frame"] = int(duplicates.sum())
        
        if report["num_duplicate_vehicle_frame"] > 0:
            warnings.warn(f"Found {report['num_duplicate_vehicle_frame']} duplicate vehicle-frame pairs")
        
        # Check time monotonicity within vehicles
        time_decreases = 0
        if "Global_Time" in df.columns:
            for veh_id, group in df.groupby("Vehicle_ID"):
                time_diff = group["Global_Time"].diff()
                time_decreases += (time_diff < 0).sum()
        report["num_time_decreases"] = int(time_decreases)
        
        # Check for impossible speeds
        if "v_Vel" in df.columns:
            high_speed = (df["v_Vel"].abs() > self.MAX_SPEED_M_S).sum()
            report["num_impossible_speeds"] = int(high_speed)
            report["max_speed_m_s"] = float(df["v_Vel"].abs().max())
        
        # Check for impossible accelerations
        if "v_Acc" in df.columns:
            high_accel = (df["v_Acc"] > self.MAX_ACCEL_M_S2).sum()
            high_decel = (df["v_Acc"] < -self.MAX_DECEL_M_S2).sum()
            report["num_impossible_accelerations"] = int(high_accel)
            report["num_impossible_decelerations"] = int(high_decel)
            report["max_accel_m_s2"] = float(df["v_Acc"].max())
            report["min_accel_m_s2"] = float(df["v_Acc"].min())
        
        # Check for position jumps (large changes between consecutive frames)
        position_jumps = 0
        if "Local_Y" in df.columns and "v_Vel" in df.columns:
            for veh_id, group in df.groupby("Vehicle_ID"):
                pos_diff = group["Local_Y"].diff().abs()
                vel_max = group["v_Vel"].abs().max()
                # Allow for 2x expected displacement (generous threshold)
                expected_max_displacement = vel_max * 0.2  # 0.2s at max speed
                position_jumps += (pos_diff > 2 * expected_max_displacement).sum()
        report["num_position_jumps"] = int(position_jumps)
        
        # Missing leader references
        if "Preceding" in df.columns:
            # 0 or negative means no leader
            valid_leaders = (df["Preceding"] > 0).sum()
            report["num_with_leader"] = int(valid_leaders)
            report["pct_with_leader"] = float(valid_leaders / len(df) * 100)
        
        return report
    
    def _compute_aggregates(self, df: pd.DataFrame, interval_seconds: float = 300) -> pd.DataFrame:
        """
        Compute aggregate statistics by lane and time interval.
        
        Args:
            df: Trajectory data
            interval_seconds: Aggregation interval (default 5 minutes)
            
        Returns:
            DataFrame with aggregates
        """
        if "Global_Time" not in df.columns:
            return pd.DataFrame()
        
        # Create time bins
        df = df.copy()
        df["time_bin"] = (df["Global_Time"] / 1000 / interval_seconds).astype(int)
        
        # Group by lane and time bin
        aggregates = []
        
        for (lane, time_bin), group in df.groupby(["Lane_ID", "time_bin"]):
            # Count unique vehicles in this interval (flow)
            flow = group["Vehicle_ID"].nunique()
            
            # Mean speed
            mean_speed = group["v_Vel"].mean()
            std_speed = group["v_Vel"].std()
            
            # Mean headway (for vehicles with leaders)
            if "Space_Headway" in group.columns:
                leader_mask = group["Space_Headway"] > 0
                mean_headway = group.loc[leader_mask, "Space_Headway"].mean() if leader_mask.any() else np.nan
            else:
                mean_headway = np.nan
            
            aggregates.append({
                "lane_id": lane,
                "time_bin": time_bin,
                "time_start_s": time_bin * interval_seconds,
                "interval_s": interval_seconds,
                "flow_veh": flow,
                "mean_speed_m_s": mean_speed,
                "std_speed_m_s": std_speed,
                "mean_space_headway_m": mean_headway,
                "num_observations": len(group)
            })
        
        return pd.DataFrame(aggregates)
    
    def _create_split(self, df: pd.DataFrame) -> SplitManifest:
        """Create calibration/validation split."""
        if not self.config.validation_split:
            raise ValueError("No validation split configuration")
        
        return create_split(
            df,
            self.dataset_id,
            self.config.validation_split,
            time_column="Global_Time" if "Global_Time" in df.columns else None
        )
    
    def _write_processed_data(
        self,
        trajectories: pd.DataFrame,
        aggregates: pd.DataFrame,
        output_dir: Path
    ):
        """Write processed data to files."""
        # Write trajectories (parquet for efficiency)
        traj_file = output_dir / "trajectories.parquet"
        trajectories.to_parquet(traj_file, index=False)
        print(f"  Wrote {traj_file.name} ({len(trajectories):,} rows)")
        
        # Write aggregates
        if not aggregates.empty:
            agg_file = output_dir / "aggregates.csv"
            aggregates.to_csv(agg_file, index=False)
            print(f"  Wrote {agg_file.name} ({len(aggregates):,} rows)")
    
    def _write_provenance(
        self,
        output_dir: Path,
        properties: Dict,
        quality_report: Dict,
        split_manifest: SplitManifest
    ):
        """Write provenance JSON documenting transformations."""
        raw_path = self.config.get_raw_data_path()
        raw_files = sorted(list(raw_path.glob("*.txt")) + list(raw_path.glob("*.csv")))
        
        # Compute file hashes
        file_hashes = {}
        for file_path in raw_files:
            with open(file_path, 'rb') as f:
                file_hash = hashlib.file_digest(f, "sha256").hexdigest()
            file_hashes[file_path.name] = file_hash
        
        provenance = {
            "dataset_id": self.dataset_id,
            "source_files": {
                "count": len(raw_files),
                "names": [f.name for f in raw_files],
                "sha256_hashes": file_hashes
            },
            "transformations": [
                {
                    "step": "unit_conversion",
                    "description": "Converted US customary units to SI",
                    "conversions": {
                        "position": "feet → meters (×0.3048)",
                        "velocity": "ft/s → m/s (×0.3048)",
                        "acceleration": "ft/s² → m/s² (×0.3048)"
                    }
                },
                {
                    "step": "quality_checks",
                    "description": "Identified data quality issues",
                    "report": quality_report
                },
                {
                    "step": "aggregation",
                    "description": "Computed lane-level aggregates",
                    "interval_seconds": 300
                },
                {
                    "step": "split",
                    "description": f"Created {split_manifest.split_method} split",
                    "method": split_manifest.split_method,
                    "seed": split_manifest.seed,
                    "calibration_count": len(split_manifest.calibration_ids),
                    "validation_count": len(split_manifest.validation_ids)
                }
            ],
            "properties": properties,
            "units": {
                "position": "meters",
                "velocity": "m/s",
                "acceleration": "m/s²",
                "time": "seconds (or milliseconds where noted)",
                "headway": "meters"
            },
            "limitations": [
                "Some trajectories have reconstruction artifacts from video processing",
                "Lane change timing may have ~0.1s uncertainty",
                "Acceleration computed by numerical differentiation (can be noisy)"
            ]
        }
        
        prov_file = output_dir / "provenance.json"
        with open(prov_file, 'w', encoding='utf-8') as f:
            json.dump(provenance, f, indent=2)
        
        print(f"  Wrote {prov_file.name}")
        
        # Save split manifest
        split_manifest.save(output_dir)
        print(f"  Wrote split_manifest.json")
    
    def observations(
        self,
        time_range: Tuple = None,
        locations: List[str] = None,
        split: str = "calibration"
    ) -> pd.DataFrame:
        """
        Load trajectory observations.
        
        Args:
            time_range: Optional (start_ms, end_ms) to filter
            locations: Optional list of lane IDs to filter
            split: 'calibration' or 'validation' (validation requires explicit permission)
            
        Returns:
            DataFrame with trajectory data
        """
        processed_path = Path(self.config.processed_data_path)
        traj_file = processed_path / "trajectories.parquet"
        
        if not traj_file.exists():
            raise DatasetNotReadyError(
                f"Processed data not found. Run 'data prepare --dataset {self.dataset_id}' first."
            )
        
        df = pd.read_parquet(traj_file)
        
        # Apply split filter
        if split == "validation":
            # This would require explicit permission in production
            # For now, just load the manifest
            manifest = SplitManifest.load(self.dataset_id, processed_path)
            manifest.log_validation_access("observations()", "Explicit validation request")
            mask = df.index.isin([int(i) for i in manifest.validation_ids])
            df = df[mask]
        elif split == "calibration":
            manifest = SplitManifest.load(self.dataset_id, processed_path)
            mask = df.index.isin([int(i) for i in manifest.calibration_ids])
            df = df[mask]
        
        # Apply filters
        if time_range:
            start_ms, end_ms = time_range
            df = df[(df["Global_Time"] >= start_ms) & (df["Global_Time"] <= end_ms)]
        
        if locations:
            df = df[df["Lane_ID"].isin(locations)]
        
        return df
    
    def describe(self) -> Dict:
        """Return summary statistics from provenance."""
        processed_path = Path(self.config.processed_data_path)
        prov_file = processed_path / "provenance.json"
        
        if not prov_file.exists():
            return {
                "status": "not_processed",
                "message": f"Run 'data prepare --dataset {self.dataset_id}' first"
            }
        
        with open(prov_file, 'r', encoding='utf-8') as f:
            provenance = json.load(f)
        
        return {
            "dataset_id": self.dataset_id,
            "properties": provenance["properties"],
            "quality_report": provenance["transformations"][1]["report"],
            "units": provenance["units"]
        }
