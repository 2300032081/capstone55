"""Check Prompt 9 observation isolation and the bounds-specific sensitivity gate."""

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import optuna
import pytest

from src.calibration import alternative_engine as adapter
from src.calibration import engine as base
from src.calibration.sensitivity_check import CalibrationError
from src.simulation.dataset_runner import compute_config_hash


@pytest.fixture
def engine(tmp_path):
    bounds = tmp_path / "bounds.yaml"
    bounds.write_text("parameters: [{name: tau, bounds: [0.5, 3.0]}]")
    config = adapter.AlternativeConfig(
        "sumo_example", "flow_only", str(bounds), seed=9, budget=2,
        starting_points=({"tau": 1.0},), synthetic_reference={"tau": 1.18},
    )
    return adapter.AlternativeEngine(config, tmp_path)


def pilot_manifest(engine, directory):
    inputs = engine.dataset_config.model_dump()
    inputs.update(detector_interval_seconds=300, vehicle_parameters=engine.config.synthetic_reference)
    return dict(dataset_id="sumo_example", run_id="pilot_fixture", success=True, seed=42,
                config_hash=compute_config_hash(inputs), output_dir=str(directory))


def test_pilot_generates_once_and_shares_its_reference(engine, tmp_path, monkeypatch):
    path = tmp_path / "manifest.json"
    manifest = pilot_manifest(engine, tmp_path)
    path.write_text(json.dumps(manifest))
    generate = Mock(return_value=SimpleNamespace(**manifest))
    monkeypatch.setattr(adapter, "run_dataset_scenario", generate)
    monkeypatch.setattr(base, "run_dataset_scenario", Mock(side_effect=AssertionError("unexpected baseline")))
    monkeypatch.setattr(base, "read_synthetic_run", lambda manifest, mapping, network: manifest.run_id)

    first = optuna.create_study()
    engine._load_reference(first, 25)
    engine._load_reference(first, 25)
    second = optuna.create_study()
    engine.shared_reference_manifest = path
    engine._load_reference(second, 25)

    generate.assert_called_once_with(
        "sumo_example", seed=42, calibration_id=engine.calibration_id,
        detector_interval_seconds=300, timeout_s=25, vehicle_parameters={"tau": 1.18},
    )
    assert first.user_attrs["reference_manifest"] == second.user_attrs["reference_manifest"] == str(path)
    assert engine.observed == "pilot_fixture"
    reads = [json.loads(line) for line in engine.access_log.read_text().splitlines()]
    assert len(reads) == 3
    assert all(row["partition"] == "calibration" and Path(row["source"]) == path for row in reads)


@pytest.mark.parametrize("change", [
    {"seed": 999}, {"success": False}, {"config_hash": "different_pilot"}, {"dataset_id": "pems"},
])
def test_shared_manifest_must_match_comparison_group(engine, tmp_path, change):
    manifest = pilot_manifest(engine, tmp_path)
    manifest.update(change)
    engine.shared_reference_manifest = tmp_path / "mismatch.json"
    engine.shared_reference_manifest.write_text(json.dumps(manifest))
    study = optuna.create_study()

    with pytest.raises(CalibrationError, match="does not match"):
        engine._load_reference(study, 25)
    assert "reference_manifest" not in study.user_attrs
    assert not engine.access_log.exists()


def test_failed_bounds_specific_gate_stops_before_trials(engine, tmp_path, monkeypatch):
    dataset = SimpleNamespace(output_base_dir=str(tmp_path))
    monkeypatch.setattr(adapter, "require_supported_dataset", lambda dataset_id: dataset)
    fingerprint = {"inputs": "same as active bounds"}
    monkeypatch.setattr(adapter, "input_fingerprint", lambda config, bounds: fingerprint)
    report = {"fingerprint": fingerprint, "passed": False, "parameters": {"sigma": {"status": "FAILED"}}}
    path = adapter.alternative_gate_path(dataset, engine.config.bounds_file)
    path.write_text(json.dumps(report))
    (tmp_path / "sensitivity_report.json").write_text(json.dumps({**report, "passed": True}))

    with pytest.raises(CalibrationError, match=r"Sensitivity gate failed \(sigma\)"):
        engine.optimize()
    assert not engine.db_path.exists()
    assert not engine.access_log.exists()
