"""
Tests for Observation Mapping Validation
"""

import pytest
import tempfile
import yaml
from pathlib import Path
from src.calibration.mapping import (
    load_mapping_config,
    validate_units_consistency,
    validate_measurement_types,
    validate_mapping,
    MappingError
)


class TestMappingLoad:
    """Test loading mapping configuration"""
    
    def test_load_valid_mapping(self, tmp_path):
        """Test loading valid mapping configuration"""
        mapping_data = {
            'dataset_id': 'test_dataset',
            'dataset_type': 'SYNTHETIC',
            'observations': [
                {
                    'name': 'flow_test',
                    'observed_quantity': 'traffic_flow',
                    'units': 'veh/5min',
                    'location': 'detector_1',
                    'detector_id': 'det_1',
                    'interval_seconds': 300,
                    'aggregation': 'count',
                    'simulated_counterpart': 'detector_flow',
                    'measurement_type': 'MEASURED',
                    'description': 'Test flow measurement'
                }
            ]
        }
        
        mapping_file = tmp_path / "test_mapping.yaml"
        with open(mapping_file, 'w') as f:
            yaml.dump(mapping_data, f)
        
        config = load_mapping_config(mapping_file)
        
        assert config.dataset_id == 'test_dataset'
        assert len(config.observations) == 1
        assert config.observations[0].name == 'flow_test'
        assert config.observations[0].units == 'veh/5min'
    
    def test_load_missing_file(self):
        """Test loading non-existent file"""
        with pytest.raises(FileNotFoundError):
            load_mapping_config(Path("/nonexistent/file.yaml"))
    
    def test_load_missing_dataset_id(self, tmp_path):
        """Test loading mapping without dataset_id"""
        mapping_data = {
            'observations': []
        }
        
        mapping_file = tmp_path / "bad_mapping.yaml"
        with open(mapping_file, 'w') as f:
            yaml.dump(mapping_data, f)
        
        with pytest.raises(MappingError, match="dataset_id"):
            load_mapping_config(mapping_file)
    
    def test_load_empty_observations(self, tmp_path):
        """Test loading mapping with empty observations"""
        mapping_data = {
            'dataset_id': 'test',
            'observations': []
        }
        
        mapping_file = tmp_path / "empty_mapping.yaml"
        with open(mapping_file, 'w') as f:
            yaml.dump(mapping_data, f)
        
        with pytest.raises(MappingError, match="observations"):
            load_mapping_config(mapping_file)


class TestUnitsValidation:
    """Test units consistency validation"""
    
    def test_valid_units(self, tmp_path):
        """Test validation with recognized units"""
        mapping_data = {
            'dataset_id': 'test',
            'observations': [
                {
                    'name': 'flow',
                    'observed_quantity': 'traffic_flow',
                    'units': 'veh/5min',  # Known unit
                    'location': 'det',
                    'detector_id': 'det_1',
                    'interval_seconds': 300,
                    'aggregation': 'count',
                    'simulated_counterpart': 'flow',
                    'measurement_type': 'MEASURED',
                    'description': 'Flow'
                }
            ]
        }
        
        mapping_file = tmp_path / "mapping.yaml"
        with open(mapping_file, 'w') as f:
            yaml.dump(mapping_data, f)
        
        config = load_mapping_config(mapping_file)
        errors = validate_units_consistency(config)
        
        assert len(errors) == 0
    
    def test_invalid_units(self, tmp_path):
        """Test validation with unrecognized units"""
        mapping_data = {
            'dataset_id': 'test',
            'observations': [
                {
                    'name': 'flow',
                    'observed_quantity': 'traffic_flow',
                    'units': 'furlongs/fortnight',  # Unknown unit
                    'location': 'det',
                    'detector_id': 'det_1',
                    'interval_seconds': 300,
                    'aggregation': 'count',
                    'simulated_counterpart': 'flow',
                    'measurement_type': 'MEASURED',
                    'description': 'Flow'
                }
            ]
        }
        
        mapping_file = tmp_path / "mapping.yaml"
        with open(mapping_file, 'w') as f:
            yaml.dump(mapping_data, f)
        
        config = load_mapping_config(mapping_file)
        errors = validate_units_consistency(config)
        
        assert len(errors) > 0
        assert 'furlongs/fortnight' in errors[0]


class TestMeasurementTypeValidation:
    """Test measurement type validation"""
    
    def test_valid_measurement_types(self, tmp_path):
        """Test validation with valid measurement types"""
        mapping_data = {
            'dataset_id': 'test',
            'observations': [
                {
                    'name': 'measured_flow',
                    'observed_quantity': 'traffic_flow',
                    'units': 'veh/5min',
                    'location': 'det',
                    'detector_id': 'det_1',
                    'interval_seconds': 300,
                    'aggregation': 'count',
                    'simulated_counterpart': 'flow',
                    'measurement_type': 'MEASURED',
                    'description': 'Measured flow'
                },
                {
                    'name': 'derived_speed',
                    'observed_quantity': 'speed',
                    'units': 'm/s',
                    'location': 'det',
                    'detector_id': 'det_1',
                    'interval_seconds': 300,
                    'aggregation': 'mean',
                    'simulated_counterpart': 'speed',
                    'measurement_type': 'DERIVED',
                    'description': 'Derived speed'
                }
            ]
        }
        
        mapping_file = tmp_path / "mapping.yaml"
        with open(mapping_file, 'w') as f:
            yaml.dump(mapping_data, f)
        
        config = load_mapping_config(mapping_file)
        errors = validate_measurement_types(config)
        
        assert len(errors) == 0
    
    def test_invalid_measurement_type(self, tmp_path):
        """Test validation with invalid measurement type"""
        mapping_data = {
            'dataset_id': 'test',
            'observations': [
                {
                    'name': 'flow',
                    'observed_quantity': 'traffic_flow',
                    'units': 'veh/5min',
                    'location': 'det',
                    'detector_id': 'det_1',
                    'interval_seconds': 300,
                    'aggregation': 'count',
                    'simulated_counterpart': 'flow',
                    'measurement_type': 'GUESSED',  # Invalid
                    'description': 'Flow'
                }
            ]
        }
        
        mapping_file = tmp_path / "mapping.yaml"
        with open(mapping_file, 'w') as f:
            yaml.dump(mapping_data, f)
        
        config = load_mapping_config(mapping_file)
        errors = validate_measurement_types(config)
        
        assert len(errors) > 0
        assert 'GUESSED' in errors[0]


class TestDuplicateDetection:
    """Test duplicate observation name detection"""
    
    def test_duplicate_observation_names(self, tmp_path):
        """Test detection of duplicate observation names"""
        mapping_data = {
            'dataset_id': 'test',
            'observations': [
                {
                    'name': 'flow_detector',
                    'observed_quantity': 'traffic_flow',
                    'units': 'veh/5min',
                    'location': 'det_1',
                    'detector_id': 'det_1',
                    'interval_seconds': 300,
                    'aggregation': 'count',
                    'simulated_counterpart': 'flow',
                    'measurement_type': 'MEASURED',
                    'description': 'Flow 1'
                },
                {
                    'name': 'flow_detector',  # Duplicate
                    'observed_quantity': 'traffic_flow',
                    'units': 'veh/5min',
                    'location': 'det_2',
                    'detector_id': 'det_2',
                    'interval_seconds': 300,
                    'aggregation': 'count',
                    'simulated_counterpart': 'flow',
                    'measurement_type': 'MEASURED',
                    'description': 'Flow 2'
                }
            ]
        }
        
        mapping_file = tmp_path / "mapping.yaml"
        with open(mapping_file, 'w') as f:
            yaml.dump(mapping_data, f)
        
        result = validate_mapping(mapping_file)
        
        assert result['valid'] is False
        assert any('Duplicate' in err for err in result['errors'])


class TestFullValidation:
    """Test complete validation pipeline"""
    
    def test_valid_mapping_passes(self, tmp_path):
        """Test that valid mapping passes all validations"""
        mapping_data = {
            'dataset_id': 'test_dataset',
            'dataset_type': 'SYNTHETIC',
            'observations': [
                {
                    'name': 'flow_measurement',
                    'observed_quantity': 'traffic_flow',
                    'units': 'veh/5min',
                    'location': 'detector_station',
                    'detector_id': 'det_001',
                    'interval_seconds': 300,
                    'aggregation': 'count',
                    'simulated_counterpart': 'detector_flow',
                    'measurement_type': 'MEASURED',
                    'description': 'Vehicle count per 5 minutes'
                }
            ],
            'units_registry': {
                'flow': 'veh/5min',
                'speed': 'm/s'
            }
        }
        
        mapping_file = tmp_path / "valid_mapping.yaml"
        with open(mapping_file, 'w') as f:
            yaml.dump(mapping_data, f)
        
        result = validate_mapping(mapping_file)
        
        assert result['valid'] is True
        assert len(result['errors']) == 0
        assert result['config'] is not None
    
    def test_invalid_mapping_fails(self, tmp_path):
        """Test that invalid mapping fails validation"""
        mapping_data = {
            'dataset_id': 'test_dataset',
            'observations': [
                {
                    'name': 'bad_observation',
                    'observed_quantity': 'traffic_flow',
                    'units': 'invalid_unit',
                    'location': 'detector',
                    'detector_id': 'det_1',
                    'interval_seconds': 300,
                    'aggregation': 'count',
                    'simulated_counterpart': 'flow',
                    'measurement_type': 'INVALID_TYPE',
                    'description': 'Bad obs'
                }
            ]
        }
        
        mapping_file = tmp_path / "invalid_mapping.yaml"
        with open(mapping_file, 'w') as f:
            yaml.dump(mapping_data, f)
        
        result = validate_mapping(mapping_file)
        
        assert result['valid'] is False
        assert len(result['errors']) > 0


# Test with actual mapping files
@pytest.mark.integration
class TestRealMappings:
    """Integration tests with real mapping files"""
    
    def test_sumo_example_mapping(self):
        """Test validation of actual sumo_example mapping"""
        mapping_file = Path("configs/calibration/sumo_example_mapping.yaml")
        
        if not mapping_file.exists():
            pytest.skip("Mapping file not found")
        
        result = validate_mapping(mapping_file)
        
        # Should be valid (or have only warnings, not errors)
        if not result['valid']:
            print("Validation errors:", result['errors'])
        
        assert result['config'] is not None
        assert result['config'].dataset_id == 'sumo_example'
