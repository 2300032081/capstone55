"""
ROBO-28 Configuration Management

YAML config loading with pydantic validation, SHA-256 hashing, and immutable snapshots.
"""

import json
import hashlib
import yaml
from pathlib import Path
from typing import Any, Dict
from pydantic import BaseModel, ValidationError

from .errors import ConfigError


def load_yaml(config_path: Path) -> Dict[str, Any]:
    """
    Load YAML configuration file.
    
    Args:
        config_path: Path to YAML file
    
    Returns:
        Configuration dictionary
    
    Raises:
        ConfigError: If file not found or invalid YAML
    """
    if not config_path.exists():
        raise ConfigError(
            f"Configuration file not found: {config_path}",
            details={"path": str(config_path)}
        )
    
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        return config or {}
    except yaml.YAMLError as e:
        raise ConfigError(
            f"Invalid YAML in configuration file",
            details={"path": str(config_path), "error": str(e)}
        )
    except Exception as e:
        raise ConfigError(
            f"Failed to load configuration",
            details={"path": str(config_path), "error": str(e)}
        )


def validate_config(config: Dict[str, Any], schema: type[BaseModel]) -> BaseModel:
    """
    Validate configuration against pydantic schema.
    
    Args:
        config: Configuration dictionary
        schema: Pydantic model class
    
    Returns:
        Validated configuration object
    
    Raises:
        ConfigError: If validation fails
    """
    try:
        return schema(**config)
    except ValidationError as e:
        raise ConfigError(
            "Configuration validation failed",
            details={"errors": e.errors()}
        )


def compute_config_hash(config: Dict[str, Any]) -> str:
    """
    Compute SHA-256 hash of configuration.
    
    Uses canonical JSON representation (sorted keys) for reproducibility.
    
    Args:
        config: Configuration dictionary
    
    Returns:
        SHA-256 hash (hex string)
    """
    # Convert to canonical JSON (sorted keys, no whitespace)
    canonical = json.dumps(config, sort_keys=True, separators=(',', ':'))
    
    # Compute hash
    sha256 = hashlib.sha256(canonical.encode('utf-8'))
    return sha256.hexdigest()


def save_config_snapshot(
    config: Dict[str, Any],
    output_path: Path,
    config_hash: str = None
) -> str:
    """
    Save immutable configuration snapshot with hash.
    
    Args:
        config: Configuration dictionary
        output_path: Path to save snapshot
        config_hash: Pre-computed hash (optional, will compute if not provided)
    
    Returns:
        Configuration hash
    """
    if config_hash is None:
        config_hash = compute_config_hash(config)
    
    snapshot = {
        "config_hash": config_hash,
        "config": config
    }
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(snapshot, f, indent=2, sort_keys=True)
    
    return config_hash


def load_config_snapshot(snapshot_path: Path) -> tuple[Dict[str, Any], str]:
    """
    Load and verify configuration snapshot.
    
    Args:
        snapshot_path: Path to snapshot file
    
    Returns:
        Tuple of (config dict, hash)
    
    Raises:
        ConfigError: If snapshot invalid or hash mismatch
    """
    if not snapshot_path.exists():
        raise ConfigError(
            f"Configuration snapshot not found: {snapshot_path}",
            details={"path": str(snapshot_path)}
        )
    
    try:
        with open(snapshot_path, 'r', encoding='utf-8') as f:
            snapshot = json.load(f)
    except Exception as e:
        raise ConfigError(
            "Failed to load configuration snapshot",
            details={"path": str(snapshot_path), "error": str(e)}
        )
    
    stored_hash = snapshot.get("config_hash")
    config = snapshot.get("config")
    
    if not stored_hash or not config:
        raise ConfigError(
            "Invalid configuration snapshot format",
            details={"path": str(snapshot_path)}
        )
    
    # Verify hash
    computed_hash = compute_config_hash(config)
    if computed_hash != stored_hash:
        raise ConfigError(
            "Configuration snapshot hash mismatch (file may be corrupted)",
            details={
                "path": str(snapshot_path),
                "stored_hash": stored_hash,
                "computed_hash": computed_hash
            }
        )
    
    return config, stored_hash
