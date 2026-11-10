"""
Dataset Registry

Discovers and loads dataset configurations from YAML files.
Provides dataset adapter instances and handles unknown dataset errors.
"""

from pathlib import Path
from typing import Dict, List, Optional
import yaml

from src.data.schema import DatasetConfig
from src.data.adapter import DatasetAdapter
from src.common.errors import ConfigError, DatasetNotReadyError


# Registry cache
_config_cache: Dict[str, DatasetConfig] = {}
_adapter_cache: Dict[str, DatasetAdapter] = {}


def discover_datasets() -> List[str]:
    """
    Discover all dataset IDs from configs/datasets/*.yaml files.
    
    Returns:
        List of dataset IDs (sorted alphabetically)
    """
    config_dir = Path("configs/datasets")
    
    if not config_dir.exists():
        return []
    
    dataset_ids = []
    for yaml_file in config_dir.glob("*.yaml"):
        if yaml_file.stem != "example" and not yaml_file.stem.startswith("_"):
            dataset_ids.append(yaml_file.stem)
    
    return sorted(dataset_ids)


def load_dataset_config(dataset_id: str, force_reload: bool = False) -> DatasetConfig:
    """
    Load and validate dataset configuration from YAML.
    
    Args:
        dataset_id: Dataset identifier (e.g., 'ngsim_i80')
        force_reload: If True, bypass cache and reload from file
        
    Returns:
        Validated DatasetConfig instance
        
    Raises:
        ConfigError: If dataset not found or config invalid
    """
    # Check cache
    if not force_reload and dataset_id in _config_cache:
        return _config_cache[dataset_id]
    
    config_file = Path("configs/datasets") / f"{dataset_id}.yaml"
    
    if not config_file.exists():
        available = discover_datasets()
        if available:
            available_str = ", ".join(f"'{d}'" for d in available)
            raise ConfigError(
                f"Dataset '{dataset_id}' not found. Available datasets: {available_str}",
                details={"dataset_id": dataset_id, "config_file": str(config_file)}
            )
        else:
            raise ConfigError(
                f"Dataset '{dataset_id}' not found and no datasets are configured.",
                details={"dataset_id": dataset_id, "config_file": str(config_file)}
            )
    
    # Load YAML
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config_dict = yaml.safe_load(f)
    except yaml.YAMLError as e:
        raise ConfigError(
            f"Failed to parse dataset config '{dataset_id}': {e}",
            details={"dataset_id": dataset_id, "config_file": str(config_file)}
        )
    except Exception as e:
        raise ConfigError(
            f"Failed to load dataset config '{dataset_id}': {e}",
            details={"dataset_id": dataset_id, "config_file": str(config_file)}
        )
    
    # Validate with Pydantic
    try:
        config = DatasetConfig(**config_dict)
    except Exception as e:
        raise ConfigError(
            f"Dataset config '{dataset_id}' has validation errors: {e}",
            details={"dataset_id": dataset_id, "config_file": str(config_file)}
        )
    
    # Verify ID matches filename
    if config.id != dataset_id:
        raise ConfigError(
            f"Dataset ID mismatch: file is '{dataset_id}.yaml' but config.id is '{config.id}'",
            details={"dataset_id": dataset_id, "config_id": config.id}
        )
    
    # Cache and return
    _config_cache[dataset_id] = config
    return config


def get_dataset_adapter(dataset_id: str) -> DatasetAdapter:
    """
    Get dataset adapter instance for a dataset.
    
    Args:
        dataset_id: Dataset identifier
        
    Returns:
        DatasetAdapter instance (specific subclass based on dataset kind)
        
    Raises:
        ConfigError: If dataset not found or config invalid
        DatasetNotReadyError: If dataset exists but is not ready for use
    """
    # Check cache
    if dataset_id in _adapter_cache:
        return _adapter_cache[dataset_id]
    
    # Load config
    config = load_dataset_config(dataset_id)
    
    # Create adapter based on dataset kind
    if config.kind == "trajectory":
        from src.data.ngsim import NgsimAdapter
        adapter = NgsimAdapter(config)
    elif config.kind == "aggregate_flow":
        from src.data.pems import PemsAdapter
        adapter = PemsAdapter(config)
    else:
        # Fallback to generic adapter
        adapter = GenericDatasetAdapter(config)
    
    # Cache and return
    _adapter_cache[dataset_id] = adapter
    return adapter


def list_datasets_with_status() -> List[Dict[str, str]]:
    """
    List all datasets with their current status.
    
    Returns:
        List of dicts with keys: id, kind, status, description
    """
    from src.data.readiness import check_readiness
    
    dataset_ids = discover_datasets()
    results = []
    
    for dataset_id in dataset_ids:
        try:
            config = load_dataset_config(dataset_id)
            check_result = check_readiness(dataset_id)
            
            results.append({
                "id": dataset_id,
                "kind": config.kind,
                "status": check_result.status,
                "description": config.description
            })
        except Exception as e:
            results.append({
                "id": dataset_id,
                "kind": "unknown",
                "status": "BLOCKED_INVALID_CONFIG",
                "description": f"Error: {e}"
            })
    
    return results


class GenericDatasetAdapter(DatasetAdapter):
    """
    Generic dataset adapter implementation.
    
    Provides basic functionality. Dataset-specific adapters can override methods.
    """
    
    def validate_raw(self) -> tuple[bool, List[str]]:
        """Validate raw data files exist and meet minimum requirements."""
        issues = []
        
        if self.config.is_synthetic:
            return (True, ["Synthetic dataset, no raw data validation needed"])
        
        raw_path = self.config.get_raw_data_path()
        if not raw_path:
            issues.append("No raw data path specified")
            return (False, issues)
        
        if not raw_path.exists():
            issues.append(f"Raw data path does not exist: {raw_path}")
            return (False, issues)
        
        return (True, ["Raw data path exists"])
    
    def prepare(self, force: bool = False) -> Path:
        """Prepare/process raw data into standardized format."""
        processed_path = Path(self.config.processed_data_path) if self.config.processed_data_path else None
        
        if not processed_path:
            raise DatasetNotReadyError(
                f"Dataset '{self.dataset_id}' has no processed data path configured",
                details={"dataset_id": self.dataset_id}
            )
        
        # For now, just ensure directory exists
        processed_path.mkdir(parents=True, exist_ok=True)
        return processed_path
    
    def observations(self, time_range: tuple = None, locations: List[str] = None):
        """Load observations matching criteria."""
        raise NotImplementedError(
            f"observations() not yet implemented for dataset '{self.dataset_id}'. "
            "This will be implemented in later prompts when data processing is added."
        )
    
    def describe(self) -> Dict:
        """Return summary statistics and metadata."""
        return {
            "dataset_id": self.dataset_id,
            "kind": self.config.kind,
            "is_synthetic": self.config.is_synthetic,
            "capabilities": {
                "trajectories": self.config.capabilities.supports_trajectories,
                "flow": self.config.capabilities.supports_flow_counts,
                "speed": self.config.capabilities.supports_speed_distribution,
                "headway": self.config.capabilities.supports_headway,
            },
            "num_observations": "not_yet_implemented",
            "time_range": "not_yet_implemented",
            "locations": "not_yet_implemented"
        }


def clear_cache():
    """Clear the config and adapter caches. Useful for testing."""
    global _config_cache, _adapter_cache
    _config_cache.clear()
    _adapter_cache.clear()
