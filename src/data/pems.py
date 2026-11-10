"""
PeMS Dataset Adapter

Handles PeMS aggregate detector data ingestion and processing.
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
MPH_TO_M_PER_SEC = 0.44704


class PemsAdapter(DatasetAdapter):
    """
    Adapter for PeMS aggregate detector data.
    
    Handles:
    - CSV parsing with schema detection
    - Station metadata and time series data
    - Unit conversion (mph → m/s)
    - Quality checks (missing intervals, low % observed)
    - Held-out split (spatial - by station)
    
    IMPORTANT: PeMS is AGGREGATE ONLY.
    - supports_trajectories = False
    - Cannot calibrate car-following or lane-changing models
    """
    
    # Expected column patterns (may vary by export type)
    EXPECTED_COLUMNS = {
        "timestamp": ["Timestamp", "Time", "DateTime"],
        "station": ["Station", "Station_ID", "VDS"],
        "flow": ["Total_Flow", "Flow", "Flow_Total"],
        "occupancy": ["Avg_Occ", "Occupancy", "Occ_Percent"],
        "speed": ["Avg_Speed", "Speed", "Speed_MPH"],
        "observed": ["Pct_Observed", "Percent_Observed", "Samples"]
    }
    
    # Quality thresholds
    MIN_PCT_OBSERVED = 80.0  # Minimum acceptable data quality
    MAX_SPEED_MPH = 90.0  # ~145 km/h
    
    def validate_raw(self) -> Tuple[bool, List[str]]:
        """
        Validate raw PeMS data files.
        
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
        
        # Try to detect schema from first file
        try:
            df = pd.read_csv(data_files[0], nrows=10)
            detected = self._detect_schema(df.columns)
            
            if not detected["timestamp"]:
                issues.append("Could not detect timestamp column")
                return (False, issues)
            
            if not detected["station"]:
                issues.append("Could not detect station column")
                return (False, issues)
            
            issues.append(f"Schema detected: {detected}")
            return (True, issues)
        
        except Exception as e:
            issues.append(f"Error reading file: {e}")
            return (False, issues)
    
    def prepare(self, force: bool = False) -> Path:
        """
        Process raw PeMS data.
        
        Steps:
        1. Read CSV files with schema detection
        2. Parse timestamps
        3. Convert speed units (mph → m/s)
        4. Quality checks (missing intervals, low % observed)
        5. Create spatial split (by station)
        6. Write processed data and provenance
        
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
        print("Reading raw PeMS data...")
        df_raw, schema_mapping = self._read_raw_files()
        
        print(f"Loaded {len(df_raw):,} observation rows")
        print(f"Unique stations: {df_raw[schema_mapping['station']].nunique():,}")
        
        # Parse timestamps
        print("Parsing timestamps...")
        df_parsed = self._parse_timestamps(df_raw, schema_mapping)
        
        # Convert units
        print("Converting units to SI...")
        df_si = self._convert_units(df_parsed, schema_mapping)
        
        # Detect properties
        print("Detecting data properties...")
        properties = self._detect_properties(df_si, schema_mapping)
        
        # Quality checks
        print("Running quality checks...")
        quality_report = self._run_quality_checks(df_si, schema_mapping)
        
        # Create split
        print("Creating calibration/validation split (spatial)...")
        split_manifest = self._create_split(df_si, schema_mapping)
        
        # Write outputs
        print("Writing processed data...")
        self._write_processed_data(df_si, processed_path)
        
        # Write provenance
        print("Writing provenance...")
        self._write_provenance(
            processed_path,
            schema_mapping,
            properties,
            quality_report,
            split_manifest
        )
        
        print(f"✓ Processing complete: {processed_path}")
        return processed_path
    
    def _detect_schema(self, columns: List[str]) -> Dict[str, Optional[str]]:
        """
        Detect PeMS schema from column names.
        
        Returns:
            Dict mapping semantic names to actual column names
        """
        mapping = {}
        
        for semantic_name, possible_names in self.EXPECTED_COLUMNS.items():
            found = None
            for col in columns:
                if any(pattern.lower() in col.lower() for pattern in possible_names):
                    found = col
                    break
            mapping[semantic_name] = found
        
        return mapping
    
    def _read_raw_files(self) -> Tuple[pd.DataFrame, Dict]:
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
        
        # Read first file to detect schema
        df_first = pd.read_csv(data_files[0])
        schema_mapping = self._detect_schema(df_first.columns)
        
        # Verify required columns detected
        if not schema_mapping["timestamp"] or not schema_mapping["station"]:
            raise ValueError(
                f"Could not detect required columns. Detected: {schema_mapping}"
            )
        
        print(f"  Detected schema: {schema_mapping}")
        
        # Read all files
        dfs = []
        for file_path in data_files:
            print(f"  Reading {file_path.name}...")
            df = pd.read_csv(file_path)
            dfs.append(df)
        
        return pd.concat(dfs, ignore_index=True), schema_mapping
    
    def _parse_timestamps(self, df: pd.DataFrame, schema: Dict) -> pd.DataFrame:
        """Parse timestamp column to datetime."""
        df = df.copy()
        time_col = schema["timestamp"]
        
        df["timestamp_parsed"] = pd.to_datetime(df[time_col], errors="coerce")
        
        # Check for parsing failures
        num_failed = df["timestamp_parsed"].isna().sum()
        if num_failed > 0:
            warnings.warn(f"Failed to parse {num_failed} timestamps")
        
        return df
    
    def _convert_units(self, df: pd.DataFrame, schema: Dict) -> pd.DataFrame:
        """
        Convert units to SI.
        
        Converts:
        - Speed (mph → m/s)
        """
        df = df.copy()
        
        # Speed conversion
        speed_col = schema.get("speed")
        if speed_col and speed_col in df.columns:
            df["speed_m_s"] = df[speed_col] * MPH_TO_M_PER_SEC
        
        return df
    
    def _detect_properties(self, df: pd.DataFrame, schema: Dict) -> Dict:
        """Detect dataset properties from data."""
        properties = {}
        
        # Time range
        if "timestamp_parsed" in df.columns:
            valid_times = df["timestamp_parsed"].dropna()
            if len(valid_times) > 0:
                properties["time_min"] = str(valid_times.min())
                properties["time_max"] = str(valid_times.max())
                properties["duration_hours"] = (valid_times.max() - valid_times.min()).total_seconds() / 3600
        
        # Station information
        station_col = schema["station"]
        if station_col:
            stations = df[station_col].unique()
            properties["num_stations"] = int(len(stations))
            properties["station_ids"] = sorted([int(s) for s in stations if pd.notna(s)])
        
        # Interval detection (from timestamp gaps)
        if "timestamp_parsed" in df.columns:
            # Group by station and compute time differences
            time_diffs = df.groupby(station_col)["timestamp_parsed"].diff()
            time_diffs_seconds = time_diffs.dt.total_seconds()
            mode_interval = time_diffs_seconds.mode()
            if len(mode_interval) > 0:
                properties["interval_seconds"] = float(mode_interval.iloc[0])
        
        # Data quality
        obs_col = schema.get("observed")
        if obs_col and obs_col in df.columns:
            properties["mean_pct_observed"] = float(df[obs_col].mean())
            properties["min_pct_observed"] = float(df[obs_col].min())
        
        # Coverage
        properties["num_observations"] = len(df)
        
        return properties
    
    def _run_quality_checks(self, df: pd.DataFrame, schema: Dict) -> Dict:
        """Run data quality checks and return report."""
        report = {}
        
        station_col = schema["station"]
        time_col = "timestamp_parsed"
        
        # Check for missing timestamps
        missing_time = df[time_col].isna().sum()
        report["num_missing_timestamps"] = int(missing_time)
        
        # Check for missing intervals (gaps in time series per station)
        missing_intervals = 0
        for station, group in df.groupby(station_col):
            time_sorted = group[time_col].sort_values()
            time_diffs = time_sorted.diff()
            expected_interval = time_diffs.median()
            # Count gaps larger than 1.5x expected interval
            gaps = (time_diffs > expected_interval * 1.5).sum()
            missing_intervals += gaps
        report["num_missing_intervals"] = int(missing_intervals)
        
        # Check for low % observed
        obs_col = schema.get("observed")
        if obs_col and obs_col in df.columns:
            low_quality = (df[obs_col] < self.MIN_PCT_OBSERVED).sum()
            report["num_low_quality_intervals"] = int(low_quality)
            report["pct_low_quality"] = float(low_quality / len(df) * 100)
        
        # Check for impossible speeds
        speed_col = schema.get("speed")
        if speed_col and speed_col in df.columns:
            high_speed = (df[speed_col] > self.MAX_SPEED_MPH).sum()
            report["num_impossible_speeds"] = int(high_speed)
        
        # Check for impossible flows (negative or extremely high)
        flow_col = schema.get("flow")
        if flow_col and flow_col in df.columns:
            negative_flow = (df[flow_col] < 0).sum()
            very_high_flow = (df[flow_col] > 1000).sum()  # >1000 veh per 5min is unusual
            report["num_negative_flows"] = int(negative_flow)
            report["num_very_high_flows"] = int(very_high_flow)
        
        return report
    
    def _create_split(self, df: pd.DataFrame, schema: Dict) -> SplitManifest:
        """Create spatial split (by station)."""
        if not self.config.validation_split:
            raise ValueError("No validation split configuration")
        
        station_col = schema["station"]
        
        return create_split(
            df,
            self.dataset_id,
            self.config.validation_split,
            location_column=station_col
        )
    
    def _write_processed_data(self, df: pd.DataFrame, output_dir: Path):
        """Write processed data to files."""
        # Write aggregates (all PeMS data is already aggregate)
        agg_file = output_dir / "aggregates.csv"
        df.to_csv(agg_file, index=False)
        print(f"  Wrote {agg_file.name} ({len(df):,} rows)")
    
    def _write_provenance(
        self,
        output_dir: Path,
        schema_mapping: Dict,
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
                file_hash = hashlib.sha256(f.read()).hexdigest()
            file_hashes[file_path.name] = file_hash
        
        provenance = {
            "dataset_id": self.dataset_id,
            "dataset_type": "AGGREGATE_ONLY",
            "source_files": {
                "count": len(raw_files),
                "names": [f.name for f in raw_files],
                "sha256_hashes": file_hashes
            },
            "schema_mapping": schema_mapping,
            "transformations": [
                {
                    "step": "schema_detection",
                    "description": "Detected column mapping from file headers",
                    "mapping": schema_mapping
                },
                {
                    "step": "unit_conversion",
                    "description": "Converted speed to SI units",
                    "conversions": {
                        "speed": "mph → m/s (×0.44704)"
                    }
                },
                {
                    "step": "quality_checks",
                    "description": "Identified data quality issues",
                    "report": quality_report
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
            "measurement_types": {
                "flow": "MEASURED (loop detector counts)",
                "occupancy": "MEASURED (loop detector occupancy)",
                "speed": "DERIVED (estimated via g-factor from flow/occupancy)"
            },
            "units": {
                "flow": "vehicles per interval (typically 5 minutes)",
                "occupancy": "percent",
                "speed": "m/s (converted from mph)",
                "time": "datetime"
            },
            "limitations": [
                "AGGREGATE ONLY: No individual vehicle trajectories available",
                "Cannot calibrate car-following or lane-changing models",
                "Speed is estimated via g-factor, not directly measured",
                "Missing data common during detector malfunctions",
                "Detector spacing typically 0.3-0.8 miles apart"
            ],
            "capabilities": {
                "supports_trajectories": False,
                "supports_flow_counts": True,
                "supports_speed_distribution": False,
                "supports_aggregate_validation": True
            }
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
        Load aggregate observations.
        
        Args:
            time_range: Optional (start_time, end_time) to filter
            locations: Optional list of station IDs to filter
            split: 'calibration' or 'validation'
            
        Returns:
            DataFrame with aggregate data
        """
        processed_path = Path(self.config.processed_data_path)
        agg_file = processed_path / "aggregates.csv"
        
        if not agg_file.exists():
            raise DatasetNotReadyError(
                f"Processed data not found. Run 'data prepare --dataset {self.dataset_id}' first."
            )
        
        df = pd.read_csv(agg_file)
        
        # Parse timestamp if needed
        if "timestamp_parsed" in df.columns:
            df["timestamp_parsed"] = pd.to_datetime(df["timestamp_parsed"])
        
        # Apply split filter
        manifest = SplitManifest.load(self.dataset_id, processed_path)
        
        if split == "validation":
            manifest.log_validation_access("observations()", "Explicit validation request")
            mask = df.index.isin([int(i) for i in manifest.validation_ids])
            df = df[mask]
        elif split == "calibration":
            mask = df.index.isin([int(i) for i in manifest.calibration_ids])
            df = df[mask]
        
        # Apply filters
        if time_range and "timestamp_parsed" in df.columns:
            start_time, end_time = time_range
            df = df[(df["timestamp_parsed"] >= start_time) & (df["timestamp_parsed"] <= end_time)]
        
        if locations:
            # Need to identify station column from provenance
            prov_file = processed_path / "provenance.json"
            with open(prov_file, 'r') as f:
                prov = json.load(f)
            station_col = prov["schema_mapping"]["station"]
            df = df[df[station_col].astype(str).isin(locations)]
        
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
            "dataset_type": "AGGREGATE_ONLY",
            "properties": provenance["properties"],
            "quality_report": provenance["transformations"][2]["report"],
            "capabilities": provenance["capabilities"],
            "limitations": provenance["limitations"]
        }
