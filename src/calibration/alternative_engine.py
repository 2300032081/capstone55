"""Prompt 9 warm-start studies with the Prompt 8 evaluator and persistence format."""

from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import time

import optuna

from src.calibration.engine import CalibrationConfig, CalibrationEngine
from src.calibration.mapping import load_mapping_config
from src.calibration.sensitivity_check import (
    CalibrationError, DEFAULT_BOUNDS, input_fingerprint, mapping_path, require_supported_dataset,
    sensitivity_path,
)
from src.common.errors import Robo28Error
from src.simulation.dataset_runner import compute_config_hash, run_dataset_scenario


@dataclass
class AlternativeConfig(CalibrationConfig):
    starting_points: tuple[dict[str, float], ...] = ()
    synthetic_reference: dict[str, float] | None = None

    def compute_id(self):
        identity = {
            "protocol": 1,
            "base_calibration_id": super().compute_id(),
            "starting_points": self.starting_points,
            "synthetic_reference": self.synthetic_reference,
        }
        digest = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()[:16]
        return f"alt_{self.dataset_id}_{self.objective_id}_{digest}"


def alternative_gate_path(dataset_config, bounds_file):
    standard_path = sensitivity_path(dataset_config)
    if Path(bounds_file).resolve() == Path(DEFAULT_BOUNDS).resolve():
        return standard_path
    digest = hashlib.sha256(Path(bounds_file).read_bytes()).hexdigest()[:16]
    return standard_path.with_name(f"sensitivity_report_{digest}.json")


class AlternativeEngine(CalibrationEngine):
    def __init__(self, config: AlternativeConfig, storage_dir: Path):
        super().__init__(config, storage_dir)
        # A comparison group may reuse the first study's exact observation artefact.
        self.shared_reference_manifest: str | Path | None = None
        if len(config.starting_points) > config.budget:
            raise CalibrationError("Starting points exceed the trial budget")
        profiles = list(config.starting_points)
        if config.synthetic_reference is not None:
            profiles.append(config.synthetic_reference)
        for profile in profiles:
            if set(profile) != set(self.bounds) or any(
                not low <= profile[name] <= high for name, (low, high) in self.bounds.items()
            ):
                raise CalibrationError("Each profile must specify every parameter within bounds")

    def require_gate(self):
        config = require_supported_dataset(self.config.dataset_id)
        path = alternative_gate_path(config, self.config.bounds_file)
        if not path.is_file():
            raise CalibrationError(f"Missing sensitivity report: {path}")
        report = json.loads(path.read_bytes())
        if report["fingerprint"] != input_fingerprint(config, self.config.bounds_file):
            raise CalibrationError(f"Sensitivity inputs changed: {path}")
        if not report["passed"]:
            failed = [name for name, result in report["parameters"].items() if result["status"] == "FAILED"]
            raise CalibrationError(f"Sensitivity gate failed ({', '.join(failed) or 'no response'}): {path}")
        return report

    def _load_reference(self, study, timeout):
        truth = self.config.synthetic_reference
        existing = study.user_attrs.get("reference_manifest")
        if self.shared_reference_manifest:
            shared = Path(self.shared_reference_manifest)
            if existing and Path(existing).resolve() != shared.resolve():
                raise CalibrationError("Resumed study uses a different calibration reference")
            manifest = json.loads(shared.read_bytes())
            expected = self.dataset_config.model_dump()
            expected["detector_interval_seconds"] = 300
            if truth is not None:
                expected["vehicle_parameters"] = truth
            mapping = load_mapping_config(mapping_path(self.config.dataset_id))
            if (not manifest["success"] or manifest["dataset_id"] != self.config.dataset_id
                    or manifest["seed"] != mapping.calibration_data_generation["reference_seed"]
                    or manifest["config_hash"] != compute_config_hash(expected)):
                raise CalibrationError("Shared reference does not match this comparison group")
            study.set_user_attr("reference_manifest", str(shared))
        elif truth is not None and not existing:
            mapping = load_mapping_config(mapping_path(self.config.dataset_id))
            reference = run_dataset_scenario(
                self.config.dataset_id, seed=mapping.calibration_data_generation["reference_seed"],
                calibration_id=self.calibration_id, detector_interval_seconds=300, timeout_s=timeout,
                vehicle_parameters=truth,
            )
            if not reference.success:
                raise CalibrationError(reference.error_message)
            study.set_user_attr("reference_manifest", str(Path(reference.output_dir) / "manifest.json"))
        super()._load_reference(study, timeout)

    def _optimize_locked(self):
        started = time.monotonic()
        deadline = started + (self.config.max_wall_time_seconds or math.inf)
        storage = optuna.storages.RDBStorage(self.storage_url)
        study = optuna.create_study(
            study_name=self.calibration_id, storage=storage, load_if_exists=True, direction="minimize",
        )
        loaded = False
        stop_reason = "Budget exhausted"
        try:
            while True:
                trials = study.get_trials(deepcopy=False)
                pending = next((t for t in trials if not t.state.is_finished()), None)
                if pending is None and len(trials) >= self.config.budget:
                    break
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    stop_reason = "Time limit reached"
                    break
                if not loaded:
                    try:
                        self._load_reference(study, min(120, remaining))
                    except Robo28Error:
                        if time.monotonic() < deadline:
                            raise
                        stop_reason = "Time limit reached"
                        break
                    loaded = True

                if pending is not None and pending.state == optuna.trial.TrialState.RUNNING:
                    study_id = storage.get_study_id_from_name(study.study_name)
                    trial_id = storage.get_trial_id_from_study_id_trial_number(study_id, pending.number)
                    trial = optuna.Trial(study, trial_id)
                else:
                    number = len(trials)
                    if pending is None and number < len(self.config.starting_points):
                        study.enqueue_trial(self.config.starting_points[number])
                    trial = study.ask()

                saved = trial.user_attrs.get("evaluation")
                if saved:
                    study.tell(trial, saved["objective_value"])
                elif not self._evaluate_trial(study, trial, deadline):
                    stop_reason = "Time limit reached"
                    break
        except KeyboardInterrupt:
            stop_reason = "Interrupted"
        return self._generate_convergence_report(study, time.monotonic() - started, stop_reason)
