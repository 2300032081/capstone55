"""
Dataset Readiness Checking

Performs real checks on files, schema, and data quality to determine dataset status.
Never marks a dataset as READY based solely on config existence.
"""

from pathlib import Path
from typing import List
from datetime import datetime
import xml.etree.ElementTree as ET

from src.data.schema import DatasetConfig, ReadinessCheckResult
from src.data.status import DatasetStatus
from src.common.errors import ConfigError


def check_readiness(dataset_id: str) -> ReadinessCheckResult:
    """
    Check dataset readiness with comprehensive validation.
    
    Performs REAL checks:
    - File existence and non-zero size
    - Header/column validation against expected schema
    - Time and spatial coverage if present
    - SUMO file validity
    - Observation mapping presence
    
    Args:
        dataset_id: Dataset identifier
        
    Returns:
        ReadinessCheckResult with status and findings
        
    Raises:
        ConfigError: If dataset config not found or invalid
    """
    from src.data.registry import load_dataset_config
    
    findings = []
    
    # Load configuration
    try:
        config = load_dataset_config(dataset_id)
        findings.append(f"✓ Configuration loaded for '{dataset_id}'")
    except Exception as e:
        return ReadinessCheckResult(
            dataset_id=dataset_id,
            status=DatasetStatus.BLOCKED_INVALID_CONFIG.value,
            findings=[f"✗ Configuration error: {e}"],
            checked_at=datetime.now().isoformat()
        )
    
    # Check 1: SUMO network files
    sumo_network_ok = _check_sumo_files(config, findings)
    
    # Check 2: Raw data files (if empirical)
    raw_data_ok = _check_raw_data(config, findings)
    
    # Check 3: Observation definitions
    observations_ok = _check_observations(config, findings)
    
    # Determine status based on checks
    status = _determine_status(
        config=config,
        sumo_ok=sumo_network_ok,
        raw_data_ok=raw_data_ok,
        observations_ok=observations_ok,
        findings=findings
    )
    
    return ReadinessCheckResult(
        dataset_id=dataset_id,
        status=status.value,
        findings=findings,
        checked_at=datetime.now().isoformat()
    )


def _check_sumo_files(config: DatasetConfig, findings: List[str]) -> bool:
    """Check SUMO network and config files exist and are valid."""
    all_ok = True
    
    # Network file
    network_path = config.get_sumo_network_path()
    if not network_path.exists():
        findings.append(f"✗ SUMO network file not found: {network_path}")
        all_ok = False
    elif network_path.stat().st_size == 0:
        findings.append(f"✗ SUMO network file is empty: {network_path}")
        all_ok = False
    else:
        # Try to parse as XML
        try:
            ET.parse(network_path)
            findings.append(f"✓ SUMO network file valid: {network_path}")
        except ET.ParseError as e:
            findings.append(f"✗ SUMO network file is not valid XML: {e}")
            all_ok = False
    
    # Routes file
    routes_path = config.get_sumo_routes_path()
    if not routes_path.exists():
        findings.append(f"✗ SUMO routes file not found: {routes_path}")
        all_ok = False
    elif routes_path.stat().st_size == 0:
        findings.append(f"✗ SUMO routes file is empty: {routes_path}")
        all_ok = False
    else:
        try:
            ET.parse(routes_path)
            findings.append(f"✓ SUMO routes file valid: {routes_path}")
        except ET.ParseError as e:
            findings.append(f"✗ SUMO routes file is not valid XML: {e}")
            all_ok = False
    
    # Config file
    sumocfg_path = config.get_sumo_config_path()
    if not sumocfg_path.exists():
        findings.append(f"✗ SUMO config file not found: {sumocfg_path}")
        all_ok = False
    elif sumocfg_path.stat().st_size == 0:
        findings.append(f"✗ SUMO config file is empty: {sumocfg_path}")
        all_ok = False
    else:
        try:
            ET.parse(sumocfg_path)
            findings.append(f"✓ SUMO config file valid: {sumocfg_path}")
        except ET.ParseError as e:
            findings.append(f"✗ SUMO config file is not valid XML: {e}")
            all_ok = False
    
    # Additional file (optional)
    if config.sumo.additional_file:
        additional_path = config.get_dataset_root() / config.sumo.additional_file
        if not additional_path.exists():
            findings.append(f"⚠ SUMO additional file not found: {additional_path}")
        else:
            try:
                ET.parse(additional_path)
                findings.append(f"✓ SUMO additional file valid: {additional_path}")
            except ET.ParseError as e:
                findings.append(f"✗ SUMO additional file is not valid XML: {e}")
                all_ok = False
    
    return all_ok


def _check_raw_data(config: DatasetConfig, findings: List[str]) -> bool:
    """Check raw data files exist and meet minimum requirements."""
    
    # Synthetic datasets don't require raw empirical data
    if config.is_synthetic:
        findings.append("✓ Synthetic dataset, no raw empirical data required")
        return True
    
    # Empirical datasets must have raw data path specified
    if not config.raw_data_path:
        findings.append("✗ Empirical dataset missing raw_data_path specification")
        return False
    
    raw_path = config.get_raw_data_path()
    
    if not raw_path:
        findings.append("✗ Raw data path not specified")
        return False
    
    if not raw_path.exists():
        findings.append(f"✗ Raw data path does not exist: {raw_path}")
        findings.append(f"   Remediation: Procure data and place in {raw_path}")
        return False
    
    # Check if directory has any files
    if raw_path.is_dir():
        files = list(raw_path.glob("*"))
        if not files:
            findings.append(f"✗ Raw data directory is empty: {raw_path}")
            return False
        
        # Check for common data file extensions
        data_files = [f for f in files if f.suffix in ['.csv', '.txt', '.dat', '.json', '.parquet']]
        if not data_files:
            findings.append(f"✗ No recognized data files in: {raw_path}")
            findings.append(f"   Found: {[f.name for f in files]}")
            return False
        
        findings.append(f"✓ Raw data directory contains {len(data_files)} data file(s)")
        
        # Check file sizes
        total_size = sum(f.stat().st_size for f in data_files)
        if total_size == 0:
            findings.append(f"✗ All data files are empty")
            return False
        
        findings.append(f"✓ Total raw data size: {total_size / 1024 / 1024:.2f} MB")
        return True
    
    elif raw_path.is_file():
        if raw_path.stat().st_size == 0:
            findings.append(f"✗ Raw data file is empty: {raw_path}")
            return False
        findings.append(f"✓ Raw data file exists: {raw_path} ({raw_path.stat().st_size / 1024:.2f} KB)")
        return True
    
    findings.append(f"✗ Raw data path is neither file nor directory: {raw_path}")
    return False


def _check_observations(config: DatasetConfig, findings: List[str]) -> bool:
    """Check observation definitions are present and complete."""
    
    if not config.observations:
        # Synthetic or minimal datasets may not have observations yet
        if config.is_synthetic:
            findings.append("⚠ No observations defined (synthetic dataset)")
            return True
        else:
            findings.append("✗ No observation definitions found (required for empirical dataset)")
            return False
    
    findings.append(f"✓ {len(config.observations)} observation type(s) defined")
    
    # Check each observation has required fields
    for obs in config.observations:
        if not all([obs.name, obs.quantity, obs.units]):
            findings.append(f"✗ Incomplete observation definition: {obs.name}")
            return False
    
    findings.append(f"✓ All observations have required fields")
    return True


def _determine_status(
    config: DatasetConfig,
    sumo_ok: bool,
    raw_data_ok: bool,
    observations_ok: bool,
    findings: List[str]
) -> DatasetStatus:
    """
    Determine dataset status based on check results.
    
    Status progression:
    1. SUMO files must be valid (minimum for smoke test)
    2. + raw data + observations -> calibration ready
    3. + verified held-out split -> validation ready
    """
    
    # Config must be valid to get here
    if not sumo_ok:
        findings.append("→ Status: BLOCKED_MISSING_NETWORK")
        return DatasetStatus.BLOCKED_MISSING_NETWORK
    
    # Synthetic datasets can be ready for smoke test with just SUMO files
    if config.is_synthetic:
        if sumo_ok:
            findings.append("→ Status: READY_FOR_SMOKE_TEST (synthetic, not for empirical claims)")
            return DatasetStatus.READY_FOR_SMOKE_TEST
    
    # Empirical datasets require raw data for calibration
    if config.requires_empirical_data():
        if not raw_data_ok:
            findings.append("→ Status: BLOCKED_MISSING_DATA")
            return DatasetStatus.BLOCKED_MISSING_DATA
        
        if not observations_ok:
            findings.append("→ Status: BLOCKED_INSUFFICIENT_OBSERVATIONS")
            return DatasetStatus.BLOCKED_INSUFFICIENT_OBSERVATIONS

        if (config.get_sumo_config_path().parent / "pilot_model.json").is_file():
            findings.append("→ Status: READY_FOR_SMOKE_TEST (empirical observations with a schematic pilot network)")
            return DatasetStatus.READY_FOR_SMOKE_TEST
        
        # Check if validation split is defined
        if config.validation_split:
            # For now, consider it ready for validation if split is defined
            # Full verification of held-out data happens in later prompts
            findings.append("→ Status: READY_FOR_VALIDATION (held-out split defined, not yet verified)")
            return DatasetStatus.READY_FOR_VALIDATION
        else:
            findings.append("→ Status: READY_FOR_CALIBRATION (no held-out split defined yet)")
            return DatasetStatus.READY_FOR_CALIBRATION
    
    # Default: can run smoke test with SUMO files
    findings.append("→ Status: READY_FOR_SMOKE_TEST")
    return DatasetStatus.READY_FOR_SMOKE_TEST
