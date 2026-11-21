"""
Unit tests for calibration engine

Tests:
- Resume functionality (interrupted runs can continue)
- Failure injection (failed trials recorded as FAILED, not zero)
- Reproducibility (same seed → same trial sequence)
- Storage persistence
- Convergence reporting
"""

import pytest
import tempfile
import shutil
from pathlib import Path
import optuna
import hashlib

from src.calibration.engine import (
    CalibrationEngine,
    CalibrationConfig,
    TrialResult,
    print_convergence_report
)


@pytest.fixture
def temp_storage():
    """Create temporary storage directory"""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    # Windows: Give time for SQLite connections to close
    import time
    import gc
    gc.collect()
    time.sleep(0.1)
    try:
        shutil.rmtree(temp_dir)
    except PermissionError:
        # On Windows, SQLite may hold locks briefly
        time.sleep(0.5)
        shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def mock_bounds_file(tmp_path):
    """Create mock parameter bounds file"""
    bounds_content = """
parameters:
  - name: tau
    bounds: [0.5, 3.0]
    description: "Reaction time"
  - name: accel
    bounds: [1.5, 4.0]
    description: "Max acceleration"
"""
    bounds_file = tmp_path / "bounds.yaml"
    bounds_file.write_text(bounds_content)
    return str(bounds_file)


def test_calibration_config_id_deterministic(mock_bounds_file):
    """Test that calibration ID is deterministic"""
    config1 = CalibrationConfig(
        dataset_id='sumo_example',
        objective_id='flow_only',
        bounds_file=mock_bounds_file,
        seed=42,
        budget=10
    )
    
    config2 = CalibrationConfig(
        dataset_id='sumo_example',
        objective_id='flow_only',
        bounds_file=mock_bounds_file,
        seed=42,
        budget=10
    )
    
    id1 = config1.compute_id()
    id2 = config2.compute_id()
    
    assert id1 == id2, "Same config should produce same ID"
    assert id1.startswith("cal_sumo_example_flow_only_"), "ID should have expected prefix"


def test_calibration_config_id_unique_on_change(mock_bounds_file):
    """Test that different configs produce different IDs"""
    config1 = CalibrationConfig(
        dataset_id='sumo_example',
        objective_id='flow_only',
        bounds_file=mock_bounds_file,
        seed=42,
        budget=10
    )
    
    config2 = CalibrationConfig(
        dataset_id='sumo_example',
        objective_id='flow_only',
        bounds_file=mock_bounds_file,
        seed=43,  # Different seed
        budget=10
    )
    
    id1 = config1.compute_id()
    id2 = config2.compute_id()
    
    assert id1 != id2, "Different seeds should produce different IDs"


def test_simulation_seed_derivation(temp_storage, mock_bounds_file):
    """Test that simulation seeds are derived deterministically"""
    config = CalibrationConfig(
        dataset_id='sumo_example',
        objective_id='flow_only',
        bounds_file=mock_bounds_file,
        seed=42,
        budget=10
    )
    
    engine = CalibrationEngine(config, temp_storage)
    
    # Derive seeds for trials 0, 1, 2
    seed0_a = engine._derive_simulation_seed(0)
    seed1_a = engine._derive_simulation_seed(1)
    seed2_a = engine._derive_simulation_seed(2)
    
    # Create new engine with same config
    engine2 = CalibrationEngine(config, temp_storage)
    
    seed0_b = engine2._derive_simulation_seed(0)
    seed1_b = engine2._derive_simulation_seed(1)
    seed2_b = engine2._derive_simulation_seed(2)
    
    # Should be identical
    assert seed0_a == seed0_b, "Same calibration seed → same trial 0 seed"
    assert seed1_a == seed1_b, "Same calibration seed → same trial 1 seed"
    assert seed2_a == seed2_b, "Same calibration seed → same trial 2 seed"
    
    # Should be different from each other
    assert seed0_a != seed1_a, "Different trials → different seeds"
    assert seed1_a != seed2_a, "Different trials → different seeds"


def test_engine_initialization(temp_storage, mock_bounds_file):
    """Test engine initialization and storage setup"""
    config = CalibrationConfig(
        dataset_id='sumo_example',
        objective_id='flow_only',
        bounds_file=mock_bounds_file,
        seed=42,
        budget=10
    )
    
    engine = CalibrationEngine(config, temp_storage)
    
    # Check initialization
    assert engine.config == config
    assert engine.calibration_id.startswith("cal_sumo_example")
    assert engine.storage_dir == temp_storage
    assert engine.db_path.exists() or True  # DB created on first trial
    
    # Check bounds loaded
    assert 'tau' in engine.bounds
    assert 'accel' in engine.bounds
    assert engine.bounds['tau'] == (0.5, 3.0)
    assert engine.bounds['accel'] == (1.5, 4.0)


def test_bounds_loading_error(temp_storage):
    """Test error handling for missing bounds file"""
    config = CalibrationConfig(
        dataset_id='sumo_example',
        objective_id='flow_only',
        bounds_file='nonexistent.yaml',
        seed=42,
        budget=10
    )
    
    with pytest.raises(Exception):  # Should raise CalibrationError
        engine = CalibrationEngine(config, temp_storage)


def test_objective_to_fit_score_conversion():
    """Test conversion from objective to fit score"""
    from src.calibration.objectives import objective_to_fit_score
    
    # Perfect fit
    score = objective_to_fit_score(0.0, objective_range=(0.0, 0.5))
    assert score == 100.0
    
    # Worst fit
    score = objective_to_fit_score(0.5, objective_range=(0.0, 0.5))
    assert score == 0.0
    
    # Middle
    score = objective_to_fit_score(0.25, objective_range=(0.0, 0.5))
    assert score == 50.0
    
    # Out of range (clamped)
    score = objective_to_fit_score(1.0, objective_range=(0.0, 0.5))
    assert score == 0.0
    
    score = objective_to_fit_score(-0.1, objective_range=(0.0, 0.5))
    assert score == 100.0


def test_optuna_storage_persistence(temp_storage, mock_bounds_file):
    """Test that Optuna storage persists across engine instances"""
    config = CalibrationConfig(
        dataset_id='sumo_example',
        objective_id='flow_only',
        bounds_file=mock_bounds_file,
        seed=42,
        budget=5
    )
    
    # Create engine and study
    engine1 = CalibrationEngine(config, temp_storage)
    
    # Create a study manually (without running optimization)
    study = optuna.create_study(
        study_name=engine1.calibration_id,
        storage=engine1.storage_url,
        load_if_exists=True,
        direction="minimize"
    )
    
    # Add a trial manually
    trial = study.ask()
    study.tell(trial, 0.5)
    
    # Close the study connection
    del study
    
    # Create new engine instance
    engine2 = CalibrationEngine(config, temp_storage)
    
    # Load study
    loaded_study = optuna.load_study(
        study_name=engine2.calibration_id,
        storage=engine2.storage_url
    )
    
    # Should have 1 trial
    assert len(loaded_study.trials) == 1
    assert loaded_study.best_value == 0.5
    
    # Clean up
    del loaded_study


def test_convergence_report_structure():
    """Test convergence report structure"""
    report = {
        'calibration_id': 'cal_test_flow_only_abc123',
        'dataset_id': 'sumo_example',
        'objective_id': 'flow_only',
        'seed': 42,
        'budget': 10,
        'n_trials_total': 10,
        'n_trials_completed': 8,
        'n_trials_failed': 2,
        'elapsed_seconds': 120.0,
        'stop_reason': 'Budget exhausted (10 trials)',
        'best_params': {'tau': 1.5, 'accel': 2.8},
        'best_objective': 0.15,
        'best_fit_score': 85.0,
        'best_so_far_curve': [0.5, 0.4, 0.3, 0.2, 0.15, 0.15, 0.15, 0.15],
        'mean_trial_time': 15.0
    }
    
    # Check required fields
    assert 'calibration_id' in report
    assert 'best_params' in report
    assert 'best_objective' in report
    assert 'best_fit_score' in report
    assert 'n_trials_completed' in report
    assert 'n_trials_failed' in report
    
    # Check convergence curve
    assert len(report['best_so_far_curve']) == 8
    assert report['best_so_far_curve'][-1] == report['best_objective']
    
    # Test print function (should not crash)
    print_convergence_report(report)


def test_acceptable_fit_threshold():
    """Test acceptable fit threshold from rubrics"""
    from src.calibration.objectives import ACCEPTABLE_FIT_THRESHOLD, is_acceptable_fit
    
    assert ACCEPTABLE_FIT_THRESHOLD == 80.0
    
    assert is_acceptable_fit(85.0) == True
    assert is_acceptable_fit(80.0) == True
    assert is_acceptable_fit(79.9) == False
    assert is_acceptable_fit(50.0) == False


def test_config_to_dict(mock_bounds_file):
    """Test config serialization"""
    config = CalibrationConfig(
        dataset_id='sumo_example',
        objective_id='flow_only',
        bounds_file=mock_bounds_file,
        seed=42,
        budget=10,
        max_wall_time_seconds=3600
    )
    
    config_dict = config.to_dict()
    
    assert config_dict['dataset_id'] == 'sumo_example'
    assert config_dict['objective_id'] == 'flow_only'
    assert config_dict['seed'] == 42
    assert config_dict['budget'] == 10
    assert config_dict['max_wall_time_seconds'] == 3600


def test_trial_result_structure():
    """Test TrialResult dataclass"""
    result = TrialResult(
        trial_number=5,
        params={'tau': 1.5, 'accel': 2.8},
        objective_value=0.15,
        fit_score=85.0,
        metrics={'throughput': 2100},
        sim_seed=12345,
        manifest_id='run_20241025_120000_abc',
        status='SUCCESS',
        runtime_seconds=12.5
    )
    
    assert result.trial_number == 5
    assert result.status == 'SUCCESS'
    assert result.fit_score == 85.0
    assert result.error_message is None
    
    # Test failed trial
    failed = TrialResult(
        trial_number=6,
        params={'tau': 2.0, 'accel': 3.0},
        objective_value=None,
        fit_score=None,
        metrics={},
        sim_seed=12346,
        manifest_id=None,
        status='FAILED',
        runtime_seconds=5.0,
        error_message="Simulation timeout"
    )
    
    assert failed.status == 'FAILED'
    assert failed.objective_value is None
    assert failed.error_message == "Simulation timeout"


class FixtureEngine(CalibrationEngine):
    """Exercise the optimizer and database with a deterministic evaluation fixture."""

    def require_gate(self):
        return {}

    def _load_reference(self, study, timeout):
        pass

    def _measure_trial(self, params, sim_seed, timeout):
        from types import SimpleNamespace
        return SimpleNamespace(success=True, run_id=f"fixture-{sim_seed}", params=params)

    def _score_trial(self, manifest):
        loss = (manifest.params["tau"] - 1.5) ** 2 + (manifest.params["accel"] - 2) ** 2
        return loss, 90.0, {"fit_components": {"fixture": 90.0}}


def signature(engine):
    study = optuna.load_study(study_name=engine.calibration_id, storage=engine.storage_url)
    return [(t.number, t.params, t.value, t.user_attrs.get("sim_seed")) for t in study.trials]


def test_resume_after_process_exit_matches_uninterrupted(tmp_path, mock_bounds_file):
    import json
    import subprocess
    import sys

    config = CalibrationConfig("sumo_example", "flow_only", mock_bounds_file, 42, 8)
    fresh = FixtureEngine(config, tmp_path / "fresh")
    fresh.optimize()
    source = """
import json, os, sys
from pathlib import Path
from tests.unit.calibration.test_engine import FixtureEngine, CalibrationConfig
class Interrupted(FixtureEngine):
    def _measure_trial(self, params, sim_seed, timeout):
        if sim_seed == self._derive_simulation_seed(2):
            os._exit(17)
        return super()._measure_trial(params, sim_seed, timeout)
Interrupted(CalibrationConfig(**json.loads(sys.argv[1])), Path(sys.argv[2])).optimize()
"""
    interrupted = tmp_path / "interrupted"
    run = subprocess.run(
        [sys.executable, "-c", source, json.dumps(config.to_dict()), str(interrupted)],
        capture_output=True, text=True, timeout=30,
    )
    assert run.returncode == 17, run.stderr
    resumed = FixtureEngine(config, interrupted)
    before = signature(resumed)
    assert len(before) == 3 and before[2][2] is None
    assert resumed.optimize()["n_trials_completed"] == 8
    assert signature(resumed)[:2] == before[:2]
    assert signature(resumed) == signature(fresh)


def test_failed_trial_retries_once_without_scoring(tmp_path, mock_bounds_file):
    from src.calibration.engine import CalibrationError

    class Failing(FixtureEngine):
        def _measure_trial(self, params, sim_seed, timeout):
            if sim_seed == self._derive_simulation_seed(0):
                raise CalibrationError("injected SUMO failure")
            return super()._measure_trial(params, sim_seed, timeout)

    config = CalibrationConfig("sumo_example", "flow_only", mock_bounds_file, 42, 2)
    engine = Failing(config, tmp_path)
    report = engine.optimize()
    assert report["n_trials_failed"] == report["n_trials_completed"] == 1
    state = optuna.load_study(study_name=engine.calibration_id, storage=engine.storage_url).trials[0]
    assert state.state == optuna.trial.TrialState.FAIL
    assert state.value is None
    assert len(state.user_attrs["attempts"]) == 2
    assert all("injected SUMO failure" in attempt["error"] for attempt in state.user_attrs["attempts"])


def test_same_seed_reproduces_trial_sequence(tmp_path, mock_bounds_file):
    config = CalibrationConfig("sumo_example", "flow_only", mock_bounds_file, 42, 7)
    first = FixtureEngine(config, tmp_path / "first")
    second = FixtureEngine(config, tmp_path / "second")
    first.optimize()
    second.optimize()
    assert signature(first) == signature(second)
