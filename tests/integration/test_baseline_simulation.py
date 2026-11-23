"""
Integration tests for baseline simulation

Tests full end-to-end simulation workflow including determinism verification.
"""

import pytest
import json
import subprocess
import sys
from pathlib import Path

from src.data.registry import load_dataset_config
from src.simulation.dataset_runner import run_dataset_scenario
from src.evaluation.metrics import compute_metrics


# Check if SUMO is available
def is_sumo_available() -> bool:
    """Check if SUMO is installed and available"""
    try:
        result = subprocess.run(
            ["sumo", "--version"],
            capture_output=True,
            timeout=5
        )
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


# Skip marker if SUMO not available
requires_sumo = pytest.mark.skipif(
    not is_sumo_available(),
    reason="SUMO not installed or not available on PATH"
)


@requires_sumo
class TestBaselineSimulation:
    """Integration tests for baseline simulation"""
    
    def test_sumo_example_full_run(self):
        """Full sumo_example baseline run completes successfully"""
        manifest = run_dataset_scenario(
            dataset_id='sumo_example',
            scenario='baseline',
            seed=42,
            calibration_id=None,
            use_gui=False,
            timeout_s=300
        )
        
        assert manifest.success is True
        assert manifest.dataset_id == 'sumo_example'
        assert manifest.scenario == 'baseline'
        assert manifest.seed == 42
        
        # Check outputs exist
        output_dir = Path(manifest.output_dir)
        assert output_dir.exists()
        
        manifest_file = output_dir / 'manifest.json'
        assert manifest_file.exists()
        
        tripinfo_file = Path(manifest.tripinfo_file)
        assert tripinfo_file.exists()
        assert tripinfo_file.stat().st_size > 0
    
    def test_validated_outputs_exist(self):
        """Simulation outputs pass validation"""
        manifest = run_dataset_scenario(
            dataset_id='sumo_example',
            scenario='baseline',
            seed=1,
            use_gui=False,
            timeout_s=300
        )
        
        assert manifest.success is True
        
        # Compute metrics (should not raise)
        from src.data.registry import load_dataset_config
        config = load_dataset_config('sumo_example')
        
        metrics = compute_metrics(
            tripinfo_file=Path(manifest.tripinfo_file),
            warmup_seconds=config.simulation.warmup_seconds,
            simulation_duration=config.simulation.duration_seconds
        )
        
        # Check that key metrics are valid
        assert metrics.throughput_completed_trips.is_valid()
        assert metrics.mean_travel_time.is_valid()
        assert metrics.mean_speed.is_valid()
    
    def test_metrics_report_generated(self):
        """Metrics report files are generated"""
        manifest = run_dataset_scenario(
            dataset_id='sumo_example',
            scenario='baseline',
            seed=1,
            use_gui=False,
            timeout_s=300
        )
        
        assert manifest.success is True
        
        # Compute and save metrics
        from src.data.registry import load_dataset_config
        from src.evaluation.metrics import metrics_to_dict, format_metrics_report
        
        config = load_dataset_config('sumo_example')
        output_dir = Path(manifest.output_dir)
        
        metrics = compute_metrics(
            tripinfo_file=Path(manifest.tripinfo_file),
            warmup_seconds=config.simulation.warmup_seconds,
            simulation_duration=config.simulation.duration_seconds
        )
        
        # Save metrics
        metrics_dict = metrics_to_dict(metrics)
        metrics_file = output_dir / 'metrics.json'
        with open(metrics_file, 'w') as f:
            json.dump(metrics_dict, f, indent=2)
        
        # Save report
        report = format_metrics_report(metrics, 'sumo_example', manifest.run_id)
        report_file = output_dir / 'metrics_report.md'
        with open(report_file, 'w') as f:
            f.write(report)
        
        # Check files exist
        assert metrics_file.exists()
        assert report_file.exists()
        
        # Check report content
        report_text = report_file.read_text()
        assert 'Throughput' in report_text
        assert 'Travel Time' in report_text
        assert 'Speed' in report_text


@requires_sumo
class TestDeterminism:
    """Test simulation determinism"""
    
    def test_same_seed_identical_results(self):
        """Same seed produces identical key metrics"""
        seed = 12345
        
        # Run 1
        manifest1 = run_dataset_scenario(
            dataset_id='sumo_example',
            scenario='baseline',
            seed=seed,
            use_gui=False,
            timeout_s=300
        )
        
        # Run 2 with same seed
        manifest2 = run_dataset_scenario(
            dataset_id='sumo_example',
            scenario='baseline',
            seed=seed,
            use_gui=False,
            timeout_s=300
        )
        
        assert manifest1.success is True
        assert manifest2.success is True
        
        # Compute metrics for both
        from src.data.registry import load_dataset_config
        config = load_dataset_config('sumo_example')
        
        metrics1 = compute_metrics(
            tripinfo_file=Path(manifest1.tripinfo_file),
            warmup_seconds=config.simulation.warmup_seconds,
            simulation_duration=config.simulation.duration_seconds
        )
        
        metrics2 = compute_metrics(
            tripinfo_file=Path(manifest2.tripinfo_file),
            warmup_seconds=config.simulation.warmup_seconds,
            simulation_duration=config.simulation.duration_seconds
        )
        
        # Repeating the seed must reproduce the baseline metrics.
        assert metrics1.throughput_completed_trips.value == metrics2.throughput_completed_trips.value
        assert metrics1.mean_travel_time.value == metrics2.mean_travel_time.value
        assert abs(metrics1.mean_speed.value - metrics2.mean_speed.value) < 0.01
    
    def test_stochastic_baseline_differs_across_seeds(self):
        """Seed changes must affect at least one baseline metric."""
        # Run with seed 1
        manifest1 = run_dataset_scenario(
            dataset_id='sumo_example',
            scenario='baseline',
            seed=1,
            use_gui=False,
            timeout_s=300
        )
        
        # Run with seed 2
        manifest2 = run_dataset_scenario(
            dataset_id='sumo_example',
            scenario='baseline',
            seed=2,
            use_gui=False,
            timeout_s=300
        )
        
        assert manifest1.success is True
        assert manifest2.success is True
        
        config = load_dataset_config("sumo_example")
        signatures = []
        for manifest in (manifest1, manifest2):
            metrics = compute_metrics(
                Path(manifest.tripinfo_file),
                warmup_seconds=manifest.warmup_sim_seconds,
                simulation_duration=manifest.duration_sim_seconds,
                network_file=config.get_sumo_network_path(),
            )
            assert metrics.speed_variance.value > 0
            assert metrics.mean_density.is_valid()
            assert metrics.mean_headway.value > 0
            assert metrics.collision_count.is_valid()
            assert metrics.emergency_brake_count.is_valid()
            signatures.append((
                metrics.throughput_veh_per_hour.value, metrics.mean_travel_time.value,
                metrics.mean_speed.value, metrics.speed_variance.value,
            ))
        assert signatures[0] != signatures[1]



@requires_sumo
class TestCrashAndTimeoutHandling:
    """Test error handling for crashes and timeouts"""
    
    def test_missing_dataset_fails_gracefully(self):
        """Missing dataset raises appropriate error"""
        from src.common.errors import ConfigError
        
        with pytest.raises(ConfigError):
            run_dataset_scenario(
                dataset_id='nonexistent_dataset',
                scenario='baseline',
                seed=1,
                use_gui=False,
                timeout_s=10
            )
    
    def test_blocked_dataset_fails_gracefully(self, tmp_path, monkeypatch):
        """Blocked dataset (no network) fails with clear error"""
        from src.common.errors import DatasetNotReadyError
        from src.data.schema import DatasetConfig
        
        monkeypatch.setattr(DatasetConfig, "get_sumo_network_path", lambda self: tmp_path / "missing.net.xml")
        with pytest.raises(DatasetNotReadyError):
            run_dataset_scenario(
                dataset_id='ngsim_i80',
                scenario='baseline',
                seed=1,
                use_gui=False,
                timeout_s=10
            )
    
    def test_timeout_handling(self):
        """Very short timeout is handled"""
        # This should timeout or complete quickly
        try:
            manifest = run_dataset_scenario(
                dataset_id='sumo_example',
                scenario='baseline',
                seed=1,
                use_gui=False,
                timeout_s=1  # 1 second timeout
            )
            
            # If it completes, that's fine (sumo_example is fast)
            # Just verify the manifest exists
            assert manifest is not None
        
        except Exception as e:
            # Timeout is expected and handled
            assert "timeout" in str(e).lower() or "Simulation failed" in str(e)


@requires_sumo
class TestManifestContent:
    """Test simulation manifest content"""
    
    def test_manifest_has_required_fields(self):
        """Manifest contains all required metadata"""
        manifest = run_dataset_scenario(
            dataset_id='sumo_example',
            scenario='baseline',
            seed=99,
            use_gui=False,
            timeout_s=300
        )
        
        assert manifest.success is True
        
        # Check required fields
        assert manifest.run_id
        assert manifest.dataset_id == 'sumo_example'
        assert manifest.scenario == 'baseline'
        assert manifest.seed == 99
        assert manifest.config_hash  # SHA-256
        assert len(manifest.config_hash) == 64  # 64 hex chars
        
        # Software versions
        assert manifest.sumo_version
        assert manifest.python_version
        assert manifest.project_version
        
        # Timestamps
        assert manifest.started_at
        assert manifest.completed_at
        assert manifest.duration_seconds > 0
        
        # Output paths
        assert manifest.output_dir
        assert manifest.tripinfo_file
        assert manifest.log_file
    
    def test_manifest_file_saved(self):
        """Manifest JSON file is saved"""
        manifest = run_dataset_scenario(
            dataset_id='sumo_example',
            scenario='baseline',
            seed=1,
            use_gui=False,
            timeout_s=300
        )
        
        manifest_file = Path(manifest.output_dir) / 'manifest.json'
        assert manifest_file.exists()
        
        # Parse and check
        with open(manifest_file) as f:
            data = json.load(f)
        
        assert data['dataset_id'] == 'sumo_example'
        assert data['seed'] == 1
        assert data['success'] is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
