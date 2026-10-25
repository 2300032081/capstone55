"""
SUMO Output Validation

Validates SUMO simulation outputs for completeness and correctness.
"""

import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Dict
from dataclasses import dataclass

from src.common.errors import OutputValidationError


@dataclass
class OutputValidation:
    """Validation result for SUMO outputs"""
    valid: bool
    files_checked: Dict[str, bool]
    trip_count: int
    error_messages: List[str]


def validate_xml_file(file_path: Path) -> bool:
    """
    Check if a file exists, is non-empty, and is well-formed XML.
    
    Args:
        file_path: Path to XML file
    
    Returns:
        True if valid, False otherwise
    """
    if not file_path.exists():
        return False
    
    if file_path.stat().st_size == 0:
        return False
    
    try:
        ET.parse(file_path)
        return True
    except ET.ParseError:
        return False


def count_trips(tripinfo_file: Path) -> int:
    """
    Count number of trips in tripinfo output.
    
    Args:
        tripinfo_file: Path to tripinfo.xml
    
    Returns:
        Number of trips
    """
    if not tripinfo_file.exists():
        return 0
    
    try:
        tree = ET.parse(tripinfo_file)
        root = tree.getroot()
        trips = root.findall('.//tripinfo')
        return len(trips)
    except ET.ParseError:
        return 0


def validate_simulation_outputs(
    output_dir: Path,
    require_tripinfo: bool = True,
    require_summary: bool = False,
    min_trips: int = 1
) -> OutputValidation:
    """
    Validate SUMO simulation outputs.
    
    Checks:
    1. Expected output files exist
    2. Files are non-empty
    3. Files are well-formed XML
    4. At least one trip was completed (if require_tripinfo=True)
    
    Args:
        output_dir: Directory containing SUMO outputs
        require_tripinfo: Whether tripinfo.xml is required
        require_summary: Whether summary.xml is required
        min_trips: Minimum number of trips required
    
    Returns:
        OutputValidation with results
    
    Raises:
        OutputValidationError: If validation fails
    """
    files_checked = {}
    error_messages = []
    trip_count = 0
    
    # Check tripinfo.xml (look for both patterns: run_*_tripinfo.xml or tripinfo.xml)
    if require_tripinfo:
        # Try to find tripinfo file
        tripinfo_candidates = list(output_dir.glob("*tripinfo.xml"))
        
        if not tripinfo_candidates:
            error_messages.append(f"Required tripinfo file not found in {output_dir}")
            files_checked['tripinfo.xml'] = False
        else:
            # Use first matching tripinfo file
            tripinfo_file = tripinfo_candidates[0]
            is_valid = validate_xml_file(tripinfo_file)
            files_checked[tripinfo_file.name] = is_valid
            
            if not is_valid:
                if tripinfo_file.stat().st_size == 0:
                    error_messages.append(f"File is empty: {tripinfo_file}")
                else:
                    error_messages.append(f"File is not valid XML: {tripinfo_file}")
            else:
                trip_count = count_trips(tripinfo_file)
                if trip_count < min_trips:
                    error_messages.append(
                        f"Insufficient trips: found {trip_count}, required {min_trips}"
                    )
    
    # Check summary.xml
    if require_summary:
        # Try to find summary file
        summary_candidates = list(output_dir.glob("*summary.xml"))
        
        if not summary_candidates:
            error_messages.append(f"Required summary file not found in {output_dir}")
            files_checked['summary.xml'] = False
        else:
            summary_file = summary_candidates[0]
            is_valid = validate_xml_file(summary_file)
            files_checked[summary_file.name] = is_valid
            
            if not is_valid:
                if summary_file.stat().st_size == 0:
                    error_messages.append(f"File is empty: {summary_file}")
                else:
                    error_messages.append(f"File is not valid XML: {summary_file}")
    
    # Determine overall validity
    valid = len(error_messages) == 0
    
    validation_result = OutputValidation(
        valid=valid,
        files_checked=files_checked,
        trip_count=trip_count,
        error_messages=error_messages
    )
    
    # Raise exception if invalid
    if not valid:
        error_detail = "; ".join(error_messages)
        raise OutputValidationError(
            f"Simulation output validation failed in {output_dir}: {error_detail}. "
            "Check that SUMO completed successfully and generated all expected output files."
        )
    
    return validation_result


def validate_outputs_simple(output_dir: Path) -> OutputValidation:
    """
    Simple validation: check tripinfo.xml exists and contains at least one trip.
    
    Args:
        output_dir: Directory containing outputs
    
    Returns:
        OutputValidation result
    
    Raises:
        OutputValidationError: If validation fails
    """
    return validate_simulation_outputs(
        output_dir=output_dir,
        require_tripinfo=True,
        require_summary=False,
        min_trips=1
    )
