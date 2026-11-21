"""
Observation Mapping Validation

Validates observation mapping configurations against SUMO network and detector definitions.
Ensures mapping integrity before calibration begins.
"""

import yaml
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional, Set
from dataclasses import dataclass

from src.common.errors import Robo28Error


class MappingError(Robo28Error):
    """Error in observation mapping configuration."""
    pass


@dataclass
class ObservationMapping:
    """Single observation mapping definition"""
    name: str
    observed_quantity: str
    units: str
    location: str
    detector_id: Optional[str]
    interval_seconds: Optional[int]
    aggregation: str
    simulated_counterpart: str
    measurement_type: str  # MEASURED or DERIVED
    description: str
    notes: Optional[str] = None
    availability: Optional[str] = None  # CONDITIONAL if may be missing


@dataclass
class MappingConfig:
    """Complete observation mapping configuration"""
    dataset_id: str
    dataset_type: str
    observations: List[ObservationMapping]
    expected_detectors: Optional[List[Dict]] = None
    units_registry: Optional[Dict] = None
    data_quality: Optional[Dict] = None
    calibration_data_generation: Optional[Dict] = None


def load_mapping_config(mapping_file: Path) -> MappingConfig:
    """
    Load observation mapping configuration from YAML file.
    
    Args:
        mapping_file: Path to mapping YAML file
        
    Returns:
        MappingConfig object
        
    Raises:
        FileNotFoundError: If mapping file doesn't exist
        MappingError: If mapping config is invalid
    """
    if not mapping_file.exists():
        raise FileNotFoundError(f"Mapping file not found: {mapping_file}")
    
    with open(mapping_file, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)
    
    # Validate required fields
    if 'dataset_id' not in data:
        raise MappingError("Missing required field: dataset_id")
    if 'observations' not in data or not data['observations']:
        raise MappingError("Missing or empty observations list")
    
    # Parse observations
    observations = []
    for obs_data in data['observations']:
        try:
            obs = ObservationMapping(
                name=obs_data['name'],
                observed_quantity=obs_data['observed_quantity'],
                units=obs_data['units'],
                location=obs_data['location'],
                detector_id=obs_data.get('detector_id'),
                interval_seconds=obs_data.get('interval_seconds'),
                aggregation=obs_data['aggregation'],
                simulated_counterpart=obs_data['simulated_counterpart'],
                measurement_type=obs_data['measurement_type'],
                description=obs_data['description'],
                notes=obs_data.get('notes'),
                availability=obs_data.get('availability')
            )
            observations.append(obs)
        except KeyError as e:
            raise MappingError(f"Missing required field in observation: {e}")
    
    return MappingConfig(
        dataset_id=data['dataset_id'],
        dataset_type=data.get('dataset_type', 'UNKNOWN'),
        observations=observations,
        expected_detectors=data.get('expected_detectors'),
        units_registry=data.get('units_registry'),
        data_quality=data.get('data_quality'),
        calibration_data_generation=data.get('calibration_data_generation'),
    )


def extract_detector_ids_from_sumo_additional(additional_file: Path) -> Set[str]:
    """
    Extract detector IDs from SUMO additional file.
    
    Args:
        additional_file: Path to SUMO additional.add.xml file
        
    Returns:
        Set of detector IDs
        
    Raises:
        FileNotFoundError: If additional file doesn't exist
        MappingError: If XML parsing fails
    """
    if not additional_file.exists():
        raise FileNotFoundError(f"SUMO additional file not found: {additional_file}")
    
    try:
        tree = ET.parse(additional_file)
        root = tree.getroot()
        
        detector_ids = set()
        
        # Find inductionLoop elements
        for loop in root.findall('.//inductionLoop'):
            loop_id = loop.get('id')
            if loop_id:
                detector_ids.add(loop_id)
        
        # Find laneAreaDetector elements (E2 detectors)
        for e2 in root.findall('.//laneAreaDetector'):
            e2_id = e2.get('id')
            if e2_id:
                detector_ids.add(e2_id)
        
        # Find multiEntryExit elements (E3 detectors)
        for e3 in root.findall('.//multiEntryExit'):
            e3_id = e3.get('id')
            if e3_id:
                detector_ids.add(e3_id)
        
        return detector_ids
    
    except ET.ParseError as e:
        raise MappingError(f"Failed to parse SUMO additional file: {e}")


def validate_mapping_against_sumo(
    mapping_config: MappingConfig,
    sumo_additional_file: Path
) -> List[str]:
    """
    Validate observation mapping against SUMO detector definitions.
    
    Args:
        mapping_config: Loaded mapping configuration
        sumo_additional_file: Path to SUMO additional.add.xml
        
    Returns:
        List of validation error messages (empty if valid)
    """
    errors = []
    
    # Extract detector IDs from SUMO file
    try:
        sumo_detector_ids = extract_detector_ids_from_sumo_additional(sumo_additional_file)
    except (FileNotFoundError, MappingError) as e:
        return [f"Cannot validate: {e}"]
    
    # Check each observation that references a detector
    for obs in mapping_config.observations:
        if obs.detector_id and obs.detector_id not in ['null', 'station_id_list']:
            if obs.detector_id not in sumo_detector_ids:
                errors.append(
                    f"Observation '{obs.name}' references unknown detector '{obs.detector_id}'. "
                    f"Available detectors: {sorted(sumo_detector_ids)}"
                )
    
    # Validate expected_detectors if specified
    if mapping_config.expected_detectors:
        expected_ids = {det['id'] for det in mapping_config.expected_detectors}
        missing_detectors = expected_ids - sumo_detector_ids
        if missing_detectors:
            errors.append(
                f"Expected detectors missing from SUMO network: {sorted(missing_detectors)}"
            )
        
        extra_detectors = sumo_detector_ids - expected_ids
        if extra_detectors:
            # This is a warning, not an error
            errors.append(
                f"[WARNING] Extra detectors in SUMO network not in mapping: {sorted(extra_detectors)}"
            )
    
    return errors


def validate_units_consistency(mapping_config: MappingConfig) -> List[str]:
    """
    Validate that units are consistent and recognized.
    
    Args:
        mapping_config: Loaded mapping configuration
        
    Returns:
        List of validation error messages (empty if valid)
    """
    errors = []
    
    # Known units registry
    KNOWN_UNITS = {
        # Flow
        'veh/5min', 'veh/hour', 'vehicles/5min',
        # Speed
        'm/s', 'mph', 'km/h', 'feet/s', 'feet/second',
        # Distance
        'meters', 'm', 'feet', 'kilometers', 'km',
        # Time
        'seconds', 's', 'minutes', 'min', 'hours', 'h',
        # Variance
        'm²/s²', 'm^2/s^2', '(m/s)^2',
        # Occupancy
        'percent', '%',
        # Dimensionless
        'event', 'count', 'id', 'class', 'events/s'
    }
    quantity_units = {
        "traffic_flow": {"veh/5min", "veh/hour", "vehicles/5min"},
        "speed": {"m/s", "mph", "km/h", "feet/s", "feet/second"},
        "speed_distribution": {"m/s", "mph", "km/h", "feet/s", "feet/second"},
        "speed_variance": {"m²/s²", "m^2/s^2", "(m/s)^2"},
        "time_headway": {"seconds", "s", "minutes", "min", "hours", "h"},
        "space_headway": {"meters", "m", "feet", "kilometers", "km"},
        "lane_occupancy": {"percent", "%"},
        "lane_change_rate": {"events/s"},
    }
    
    for obs in mapping_config.observations:
        if obs.units not in KNOWN_UNITS:
            errors.append(
                f"Observation '{obs.name}' has unrecognized units '{obs.units}'. "
                f"Add to KNOWN_UNITS if valid."
            )
        elif obs.observed_quantity in quantity_units and obs.units not in quantity_units[obs.observed_quantity]:
            errors.append(f"Observation '{obs.name}' units '{obs.units}' do not match '{obs.observed_quantity}'.")
    
    return errors


def validate_measurement_types(mapping_config: MappingConfig) -> List[str]:
    """
    Validate that measurement types are valid.
    
    Args:
        mapping_config: Loaded mapping configuration
        
    Returns:
        List of validation error messages (empty if valid)
    """
    errors = []
    
    VALID_TYPES = {'MEASURED', 'DERIVED'}
    
    for obs in mapping_config.observations:
        if obs.measurement_type not in VALID_TYPES:
            errors.append(
                f"Observation '{obs.name}' has invalid measurement_type '{obs.measurement_type}'. "
                f"Must be one of: {VALID_TYPES}"
            )
    
    return errors


def validate_mapping(
    mapping_file: Path,
    sumo_additional_file: Optional[Path] = None
) -> Dict[str, any]:
    """
    Validate complete observation mapping configuration.
    
    Args:
        mapping_file: Path to mapping YAML file
        sumo_additional_file: Optional path to SUMO additional file for detector validation
        
    Returns:
        Validation result dictionary with:
        - valid: bool
        - errors: List[str]
        - warnings: List[str]
        - config: MappingConfig (if successfully loaded)
    """
    result = {
        'valid': False,
        'errors': [],
        'warnings': [],
        'config': None
    }
    
    # Load mapping config
    try:
        config = load_mapping_config(mapping_file)
        result['config'] = config
    except (FileNotFoundError, MappingError) as e:
        result['errors'].append(str(e))
        return result
    
    # Validate units
    unit_errors = validate_units_consistency(config)
    result['errors'].extend(unit_errors)
    
    # Validate measurement types
    type_errors = validate_measurement_types(config)
    result['errors'].extend(type_errors)
    
    # Validate against SUMO detectors if file provided
    if sumo_additional_file:
        detector_errors = validate_mapping_against_sumo(config, sumo_additional_file)
        # Separate warnings from errors
        for err in detector_errors:
            if err.startswith('[WARNING]'):
                result['warnings'].append(err)
            else:
                result['errors'].append(err)
    
    # Check for duplicate observation names
    obs_names = [obs.name for obs in config.observations]
    duplicates = [name for name in obs_names if obs_names.count(name) > 1]
    if duplicates:
        result['errors'].append(f"Duplicate observation names: {list(set(duplicates))}")
    
    # Determine overall validity
    result['valid'] = len(result['errors']) == 0
    
    return result


def print_validation_report(validation_result: Dict[str, any]):
    """
    Print validation report to console.
    
    Args:
        validation_result: Result from validate_mapping()
    """
    print("=" * 70)
    print("OBSERVATION MAPPING VALIDATION REPORT")
    print("=" * 70)
    print()
    
    if validation_result['config']:
        config = validation_result['config']
        print(f"Dataset: {config.dataset_id}")
        print(f"Type: {config.dataset_type}")
        print(f"Observations: {len(config.observations)}")
        print()
    
    if validation_result['warnings']:
        print("WARNINGS:")
        for warning in validation_result['warnings']:
            print(f"  ⚠ {warning}")
        print()
    
    if validation_result['errors']:
        print("ERRORS:")
        for error in validation_result['errors']:
            print(f"  ✗ {error}")
        print()
    
    if validation_result['valid']:
        print("[OK] Mapping validation PASSED")
    else:
        print(f"[!] Mapping validation FAILED ({len(validation_result['errors'])} errors)")
    
    print("=" * 70)
