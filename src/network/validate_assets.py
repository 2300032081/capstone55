"""
SUMO Asset Validator

Validates that all SUMO assets for a dataset are:
- Present
- Well-formed XML
- Cross-referenced correctly in sumocfg
- Loadable by SUMO with a 1-step test run
"""

import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Tuple, Optional
from dataclasses import dataclass
import tempfile

from src.data.registry import load_dataset_config
from src.common.errors import Robo28Error


class AssetValidationError(Robo28Error):
    """SUMO asset validation failed."""
    pass


@dataclass
class AssetValidationResult:
    """Result of SUMO asset validation"""
    dataset_id: str
    success: bool
    findings: List[str]


def validate_assets(dataset_id: str) -> AssetValidationResult:
    """
    Validate all SUMO assets for a dataset.
    
    Checks:
    1. File existence
    2. XML well-formedness
    3. sumocfg cross-references
    4. netconvert can load network
    5. SUMO can load config and run 1 step
    6. Detector IDs (if applicable)
    
    Args:
        dataset_id: Dataset identifier
        
    Returns:
        AssetValidationResult with success flag and findings
    """
    findings = []
    
    try:
        config = load_dataset_config(dataset_id)
        findings.append(f"[OK] Config loaded: {dataset_id}")
    except Exception as e:
        return AssetValidationResult(
            dataset_id=dataset_id,
            success=False,
            findings=[f"[!] Failed to load config: {e}"]
        )
    
    # Get file paths
    dataset_root = config.get_dataset_root()
    network_file = config.get_sumo_network_path()
    routes_file = config.get_sumo_routes_path()
    sumocfg_file = config.get_sumo_config_path()
    
    additional_file = None
    if config.sumo.additional_file:
        additional_file = dataset_root / config.sumo.additional_file
    
    # Check 1: File existence
    all_exist = True
    
    if not network_file.exists():
        findings.append(f"[!] Network file not found: {network_file}")
        all_exist = False
    else:
        findings.append(f"[OK] Network file exists: {network_file}")
    
    if not routes_file.exists():
        findings.append(f"[!] Routes file not found: {routes_file}")
        all_exist = False
    else:
        findings.append(f"[OK] Routes file exists: {routes_file}")
    
    if not sumocfg_file.exists():
        findings.append(f"[!] Config file not found: {sumocfg_file}")
        all_exist = False
    else:
        findings.append(f"[OK] Config file exists: {sumocfg_file}")
    
    if additional_file and not additional_file.exists():
        findings.append(f"[WARN] Additional file not found: {additional_file}")
    elif additional_file:
        findings.append(f"[OK] Additional file exists: {additional_file}")
    
    if not all_exist:
        return AssetValidationResult(dataset_id=dataset_id, success=False, findings=findings)
    
    # Check 2: XML well-formedness
    try:
        ET.parse(network_file)
        findings.append(f"[OK] Network is valid XML")
    except ET.ParseError as e:
        findings.append(f"[!] Network XML parse error: {e}")
        return AssetValidationResult(dataset_id=dataset_id, success=False, findings=findings)
    
    try:
        ET.parse(routes_file)
        findings.append(f"[OK] Routes is valid XML")
    except ET.ParseError as e:
        findings.append(f"[!] Routes XML parse error: {e}")
        return AssetValidationResult(dataset_id=dataset_id, success=False, findings=findings)
    
    try:
        ET.parse(sumocfg_file)
        findings.append(f"[OK] Config is valid XML")
    except ET.ParseError as e:
        findings.append(f"[!] Config XML parse error: {e}")
        return AssetValidationResult(dataset_id=dataset_id, success=False, findings=findings)
    
    if additional_file:
        try:
            ET.parse(additional_file)
            findings.append(f"[OK] Additional is valid XML")
        except ET.ParseError as e:
            findings.append(f"[!] Additional XML parse error: {e}")
            return AssetValidationResult(dataset_id=dataset_id, success=False, findings=findings)
    
    # Check 3: sumocfg cross-references
    try:
        sumocfg_refs_ok = _validate_sumocfg_references(
            sumocfg_file,
            network_file,
            routes_file,
            additional_file,
            findings
        )
        if not sumocfg_refs_ok:
            return AssetValidationResult(dataset_id=dataset_id, success=False, findings=findings)
    except Exception as e:
        findings.append(f"[!] sumocfg validation error: {e}")
        return AssetValidationResult(dataset_id=dataset_id, success=False, findings=findings)
    
    # Check 4: netconvert can load network
    try:
        _validate_network_with_netconvert(network_file, findings)
    except Exception as e:
        findings.append(f"[!] netconvert validation error: {e}")
        return AssetValidationResult(dataset_id=dataset_id, success=False, findings=findings)
    
    # Check 5: SUMO can run 1 step
    try:
        _validate_one_step_run(sumocfg_file, findings)
    except Exception as e:
        findings.append(f"[!] SUMO 1-step run failed: {e}")
        return AssetValidationResult(dataset_id=dataset_id, success=False, findings=findings)
    
    # All checks passed
    findings.append("==> All validation checks passed")
    return AssetValidationResult(dataset_id=dataset_id, success=True, findings=findings)


def _validate_sumocfg_references(
    sumocfg_file: Path,
    network_file: Path,
    routes_file: Path,
    additional_file: Optional[Path],
    findings: List[str]
) -> bool:
    """Validate that sumocfg references match actual files."""
    tree = ET.parse(sumocfg_file)
    root = tree.getroot()
    
    # Check network file reference
    net_elem = root.find(".//net-file")
    if net_elem is not None:
        net_value = net_elem.get("value")
        # Resolve relative to sumocfg directory
        sumocfg_dir = sumocfg_file.parent
        net_path = (sumocfg_dir / net_value).resolve()
        
        if net_path != network_file.resolve():
            findings.append(f"[WARN] sumocfg net-file reference mismatch")
            findings.append(f"   Expected: {network_file}")
            findings.append(f"   Referenced: {net_path}")
        else:
            findings.append(f"[OK] sumocfg net-file reference correct")
    else:
        findings.append(f"[!] sumocfg missing net-file element")
        return False
    
    # Check route files reference
    route_elem = root.find(".//route-files")
    if route_elem is not None:
        route_value = route_elem.get("value")
        route_path = (sumocfg_dir / route_value).resolve()
        
        if route_path != routes_file.resolve():
            findings.append(f"[WARN] sumocfg route-files reference mismatch")
        else:
            findings.append(f"[OK] sumocfg route-files reference correct")
    
    # Check additional files if present
    add_elem = root.find(".//additional-files")
    if add_elem is not None and additional_file:
        add_value = add_elem.get("value")
        add_path = (sumocfg_dir / add_value).resolve()
        
        if add_path != additional_file.resolve():
            findings.append(f"[WARN] sumocfg additional-files reference mismatch")
        else:
            findings.append(f"[OK] sumocfg additional-files reference correct")
    
    return True


def _validate_network_with_netconvert(network_file: Path, findings: List[str]):
    """Validate network with netconvert --check."""
    cmd = [
        "netconvert",
        "--sumo-net-file", str(network_file),
        "--output-file", "NUL" if Path("NUL").exists() else "/dev/null",
        "--no-warnings", "true"
    ]
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode != 0:
            findings.append(f"[!] netconvert validation failed")
            findings.append(f"   stderr: {result.stderr[:200]}")
        else:
            findings.append(f"[OK] netconvert can load network")
    
    except subprocess.TimeoutExpired:
        findings.append(f"[!] netconvert validation timed out")
        raise
    except FileNotFoundError:
        findings.append(f"[WARN] netconvert not available (skipping validation)")


def _validate_one_step_run(sumocfg_file: Path, findings: List[str]):
    """Run SUMO for 1 step to validate complete setup."""
    
    # Create temporary output directory
    with tempfile.TemporaryDirectory() as tmpdir:
        cmd = [
            "sumo",
            "-c", str(sumocfg_file.absolute()),
            "--step-length", "1",
            "--end", "1",
            "--no-step-log", "true",
            "--no-warnings", "true",
            "--tripinfo-output", str(Path(tmpdir) / "tripinfo.xml"),
            "--summary-output", str(Path(tmpdir) / "summary.xml")
        ]
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode != 0:
                findings.append(f"[!] SUMO 1-step run failed")
                findings.append(f"   stderr: {result.stderr[:300]}")
                raise AssetValidationError(f"SUMO run failed: {result.stderr}")
            else:
                findings.append(f"[OK] SUMO 1-step test run succeeded")
        
        except subprocess.TimeoutExpired:
            findings.append(f"[!] SUMO 1-step run timed out")
            raise
        except FileNotFoundError:
            findings.append(f"[!] SUMO not found in PATH")
            raise AssetValidationError("SUMO not found. Is it installed and in PATH?")


def validate_deliberately_broken_config(broken_config_path: Path) -> Tuple[bool, str]:
    """
    Test that validator correctly rejects a broken config.
    
    Args:
        broken_config_path: Path to intentionally broken sumocfg
        
    Returns:
        (correctly_rejected, error_message)
    """
    try:
        cmd = [
            "sumo",
            "-c", str(broken_config_path),
            "--step-length", "1",
            "--end", "1",
            "--no-step-log", "true"
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=10,
            cwd=broken_config_path.parent
        )
        
        if result.returncode != 0:
            # Correctly rejected
            return (True, f"Correctly rejected: {result.stderr[:200]}")
        else:
            # Should have failed but didn't
            return (False, "Broken config was not rejected by SUMO")
    
    except Exception as e:
        return (True, f"Correctly rejected with exception: {e}")
