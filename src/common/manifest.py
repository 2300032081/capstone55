"""
ROBO-28 Run Manifest

Tracks all metadata for simulation runs to ensure full reproducibility.
"""

import json
import sys
import platform
from dataclasses import dataclass, asdict, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


@dataclass
class RunManifest:
    """
    Complete metadata for a simulation run.
    
    Includes dataset, configuration, scenario, seed, software versions,
    timestamps, output paths, and execution status.
    """
    
    # Identifiers
    run_id: str
    dataset_id: str
    config_hash: str
    scenario: str
    calibration_id: Optional[str] = None
    seed: Optional[int] = None
    
    # Software versions
    python_version: str = field(default_factory=lambda: platform.python_version())
    sumo_version: Optional[str] = None
    traci_version: Optional[str] = None
    package_versions: Dict[str, str] = field(default_factory=dict)
    
    # Timestamps (UTC)
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    
    # Paths
    output_paths: Dict[str, str] = field(default_factory=dict)
    
    # Status
    status: str = "INITIALIZED"  # INITIALIZED, RUNNING, COMPLETED, FAILED
    error_message: Optional[str] = None
    
    def mark_started(self):
        """Mark run as started"""
        self.start_time = datetime.utcnow().isoformat() + "Z"
        self.status = "RUNNING"
    
    def mark_completed(self):
        """Mark run as successfully completed"""
        self.end_time = datetime.utcnow().isoformat() + "Z"
        self.status = "COMPLETED"
    
    def mark_failed(self, error_message: str):
        """Mark run as failed with error message"""
        self.end_time = datetime.utcnow().isoformat() + "Z"
        self.status = "FAILED"
        self.error_message = error_message
    
    def set_sumo_version(self, version: str):
        """Set SUMO version"""
        self.sumo_version = version
    
    def set_traci_version(self, version: str):
        """Set TraCI version"""
        self.traci_version = version
    
    def add_package_version(self, package: str, version: str):
        """Add package version"""
        self.package_versions[package] = version
    
    def add_output_path(self, key: str, path: Path):
        """Add output file path"""
        self.output_paths[key] = str(path.absolute())
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return asdict(self)
    
    def to_json(self, indent: int = 2) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict(), indent=indent)
    
    def save(self, output_path: Path):
        """
        Save manifest to JSON file.
        
        Args:
            output_path: Path to save manifest
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(self.to_json())
    
    @classmethod
    def load(cls, manifest_path: Path) -> 'RunManifest':
        """
        Load manifest from JSON file.
        
        Args:
            manifest_path: Path to manifest file
        
        Returns:
            RunManifest instance
        """
        with open(manifest_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return cls(**data)


def collect_package_versions(packages: List[str]) -> Dict[str, str]:
    """
    Collect versions of installed packages.
    
    Args:
        packages: List of package names
    
    Returns:
        Dictionary of package:version
    """
    versions = {}
    for package in packages:
        try:
            # Try to import and get version
            mod = __import__(package)
            version = getattr(mod, '__version__', 'unknown')
            versions[package] = version
        except ImportError:
            versions[package] = 'not_installed'
    
    return versions
