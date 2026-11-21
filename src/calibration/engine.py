"""Persistent, reproducible Optuna calibration on mapped SUMO observations."""

from contextlib import contextmanager
from dataclasses import asdict, dataclass
import hashlib
from importlib.metadata import version
import json
import math
import os
from pathlib import Path
from statistics import mean
import time
from types import SimpleNamespace
from typing import Dict, Optional
from xml.etree.ElementTree import ParseError

import optuna
import yaml

from src.calibration.mapping import validate_mapping
from src.calibration.objectives import (
    ACCEPTABLE_FIT_THRESHOLD, ObjectiveWeights, calibration_fit_score,
    flow_only_objective, multi_metric_objective,
)
from src.calibration.observations import read_synthetic_run
from src.calibration.sensitivity_check import (
    CalibrationError, OBJECTIVE_WEIGHTS, input_fingerprint, load_bounds, mapping_path,
    require_supported_dataset, sensitivity_path,
)
from src.common.errors import Robo28Error
from src.data.registry import load_dataset_config
from src.evaluation.metrics import compute_metrics, metrics_to_dict
from src.simulation.dataset_runner import run_dataset_scenario


@dataclass
class CalibrationConfig:
    dataset_id: str
    objective_id: str
    bounds_file: str
    seed: int
    budget: int
    max_wall_time_seconds: Optional[int] = None

    def to_dict(self) -> Dict:
        return asdict(self)

    def compute_id(self) -> str:
        identity = input_fingerprint(load_dataset_config(self.dataset_id), self.bounds_file)
        identity.update({
            "objective": self.objective_id, "seed": self.seed, "engine_protocol": 2,
            "dependency_versions": {name: version(name) for name in ("optuna", "scipy", "numpy")},
        })
        digest = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()[:16]
        return f"cal_{self.dataset_id}_{self.objective_id}_{digest}"


@dataclass
class TrialResult:
    trial_number: int
    params: Dict[str, float]
    objective_value: Optional[float]
    fit_score: Optional[float]
    metrics: Dict
    sim_seed: int
    manifest_id: Optional[str]
    status: str
    runtime_seconds: float
    error_message: Optional[str] = None


@contextmanager
def study_lock(path):
    """Allow one writer per study, including during interrupted-trial recovery."""
    with path.open("a+b") as handle:
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise CalibrationError(f"Calibration already running: {path.stem}") from error
        yield


class CalibrationEngine:
    def __init__(self, config: CalibrationConfig, storage_dir: Path):
        if config.budget < 1 or config.seed < 0:
            raise CalibrationError("Budget must be positive and seed must be nonnegative")
        if config.max_wall_time_seconds is not None and config.max_wall_time_seconds <= 0:
            raise CalibrationError("Wall-time limit must be positive")
        if config.objective_id not in {"flow_only", "multi_metric"}:
            raise CalibrationError(f"Unknown objective: {config.objective_id}")
        self.config = config
        self.bounds = load_bounds(config.bounds_file)
        self.dataset_config = load_dataset_config(config.dataset_id)
        self.calibration_id = config.compute_id()
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.storage_dir / f"{self.calibration_id}.db"
        db_url_path = self.db_path.resolve().as_posix().replace("{", "{{").replace("}", "}}")
        self.storage_url = f"sqlite:///{db_url_path}"
        self.access_log = self.storage_dir / f"{self.calibration_id}_observation_access.jsonl"

    def require_gate(self):
        config = require_supported_dataset(self.config.dataset_id)
        path = sensitivity_path(config)
        if not path.is_file():
            raise CalibrationError("Run calibration sensitivity before starting calibration")
        report = json.loads(path.read_bytes())
        if not report["passed"] or report["fingerprint"] != input_fingerprint(config, self.config.bounds_file):
            raise CalibrationError("Sensitivity gate failed or its inputs changed")
        return report

    def _derive_simulation_seed(self, trial_number):
        key = f"{self.config.seed}_{trial_number}".encode()
        return int.from_bytes(hashlib.sha256(key).digest()[:4], "big") % 2147483647

    def _load_reference(self, study, timeout):
        config = self.dataset_config
        mapping_result = validate_mapping(
            mapping_path(config.id), config.get_dataset_root() / config.sumo.additional_file,
        )
        if not mapping_result["valid"]:
            raise CalibrationError("; ".join(mapping_result["errors"]))
        self.mapping = mapping_result["config"]
        if self.mapping.dataset_id != config.id:
            raise CalibrationError(f"Mapping belongs to {self.mapping.dataset_id}, not {config.id}")
        self.weights = ObjectiveWeights(**yaml.safe_load(OBJECTIVE_WEIGHTS.read_text(encoding="utf-8")))
        reference_path = study.user_attrs.get("reference_manifest")
        if reference_path:
            manifest = SimpleNamespace(**json.loads(Path(reference_path).read_bytes()))
        else:
            manifest = run_dataset_scenario(
                config.id, seed=self.mapping.calibration_data_generation["reference_seed"],
                calibration_id=self.calibration_id, detector_interval_seconds=300, timeout_s=timeout,
            )
            if not manifest.success:
                raise CalibrationError(manifest.error_message)
            reference_path = str(Path(manifest.output_dir) / "manifest.json")
            study.set_user_attr("reference_manifest", reference_path)

        if manifest.dataset_id != config.id:
            raise CalibrationError("Stored reference is for a different dataset")
        with self.access_log.open("a", encoding="utf-8") as log:
            log.write(json.dumps({"partition": "calibration", "is_synthetic": True,
                                  "source": reference_path, "run_id": manifest.run_id}) + "\n")
        self.observed = read_synthetic_run(manifest, self.mapping, config.get_sumo_network_path())

    def _measure_trial(self, params, sim_seed, timeout):
        config = self.dataset_config
        return run_dataset_scenario(
            config.id, seed=sim_seed, calibration_id=self.calibration_id, vehicle_parameters=params,
            detector_interval_seconds=300, timeout_s=timeout,
        )

    def _score_trial(self, manifest):
        network = self.dataset_config.get_sumo_network_path()
        simulated = read_synthetic_run(manifest, self.mapping, network)
        if self.config.objective_id == "flow_only":
            objective = flow_only_objective(self.observed["flow"], simulated["flow"])
            components = {"flow": objective}
        else:
            objective, components = multi_metric_objective(self.observed, simulated, self.weights, "ks")
        fit, rubric = calibration_fit_score(self.observed, simulated)
        if not all(math.isfinite(value) for value in (objective, fit, *components.values())):
            raise CalibrationError("Missing or undefined objective or rubric measurements")
        metrics = compute_metrics(
            Path(manifest.tripinfo_file), warmup_seconds=manifest.warmup_sim_seconds,
            simulation_duration=manifest.duration_sim_seconds, network_file=network,
        )
        return float(objective), float(fit), {
            "simulation": metrics_to_dict(metrics), "objective_components": components, "fit_components": rubric,
        }

    def _evaluate_trial(self, study, trial, deadline):
        params = {}
        for name, bounds in self.bounds.items():
            key = f"{self.config.seed}:{trial.number}:{name}".encode()
            sampler_seed = int.from_bytes(hashlib.sha256(key).digest()[:4], "big")
            study.sampler = optuna.samplers.TPESampler(seed=sampler_seed, n_startup_trials=5)
            params[name] = trial.suggest_float(name, *bounds)
        start = time.monotonic()
        seed = self._derive_simulation_seed(trial.number)
        trial.set_user_attr("sim_seed", seed)
        attempts = trial.user_attrs.get("attempts", [])
        for _ in range(len(attempts), 2):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return False
            manifest = None
            try:
                manifest = self._measure_trial(params, seed, min(120, remaining))
                if not manifest.success:
                    raise CalibrationError(manifest.error_message)
                objective, fit, metrics = self._score_trial(manifest)
            except (Robo28Error, OSError, ValueError, ParseError) as error:
                attempts.append({"error": str(error), "manifest_id": manifest.run_id if manifest else None})
                trial.set_user_attr("attempts", attempts)
                continue
            # Record the evaluation before tell so an interrupted process can finish the same trial.
            trial.set_user_attr("evaluation", {
                "manifest_id": manifest.run_id, "fit_score": fit, "objective_value": objective,
                "metrics": metrics, "runtime_seconds": time.monotonic() - start,
            })
            study.tell(trial, objective)
            print(f"Trial {trial.number}: objective {objective:.6f}, fit {fit:.2f}/100")
            return True
        trial.set_user_attr("runtime_seconds", time.monotonic() - start)
        study.tell(trial, state=optuna.trial.TrialState.FAIL)
        print(f"Trial {trial.number}: FAILED after {len(attempts)} attempts")
        return True

    def optimize(self):
        self.require_gate()
        with study_lock(self.db_path.with_suffix(".lock")):
            return self._optimize_locked()

    def _optimize_locked(self):
        started = time.monotonic()
        deadline = started + (self.config.max_wall_time_seconds or math.inf)
        storage = optuna.storages.RDBStorage(self.storage_url)
        study = optuna.create_study(
            study_name=self.calibration_id, storage=storage, load_if_exists=True, direction="minimize",
        )
        stop_reason = "Budget exhausted"
        try:
            next_trial = next((trial for trial in study.trials if not trial.state.is_finished()), None)
            if len(study.trials) < self.config.budget or next_trial is not None:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return self._generate_convergence_report(study, time.monotonic() - started, "Time limit reached")
                try:
                    self._load_reference(study, min(120, remaining))
                except Robo28Error:
                    if time.monotonic() < deadline:
                        raise
                    return self._generate_convergence_report(study, time.monotonic() - started, "Time limit reached")
            while len(study.trials) < self.config.budget or next_trial is not None:
                if time.monotonic() >= deadline:
                    stop_reason = "Time limit reached"
                    break
                number = next_trial.number if next_trial is not None else len(study.trials)
                if next_trial is not None:
                    trial_id = storage.get_trial_id_from_study_id_trial_number(
                        storage.get_study_id_from_name(self.calibration_id), number,
                    )
                    trial = optuna.Trial(study, trial_id)
                else:
                    trial = study.ask()
                saved = trial.user_attrs.get("evaluation")
                if saved:
                    study.tell(trial, saved["objective_value"])
                elif not self._evaluate_trial(study, trial, deadline):
                    stop_reason = "Time limit reached"
                    break
                next_trial = None
        except KeyboardInterrupt:
            stop_reason = "Interrupted"
        return self._generate_convergence_report(study, time.monotonic() - started, stop_reason)

    def _generate_convergence_report(self, study, elapsed, stop_reason):
        complete = [trial for trial in study.trials if trial.state == optuna.trial.TrialState.COMPLETE]
        failed = [trial for trial in study.trials if trial.state == optuna.trial.TrialState.FAIL]
        best = study.best_trial if complete else None
        best_value = None
        curve = []
        for trial in study.trials:
            if trial.state == optuna.trial.TrialState.COMPLETE:
                best_value = trial.value if best_value is None else min(best_value, trial.value)
            curve.append(best_value)
        evidence = best.user_attrs["evaluation"] if best else {}
        times = [trial.user_attrs["evaluation"]["runtime_seconds"] for trial in complete]
        return {
            "calibration_id": self.calibration_id, "dataset_id": self.config.dataset_id,
            "objective_id": self.config.objective_id, "seed": self.config.seed,
            "is_synthetic": self.dataset_config.is_synthetic, "budget": self.config.budget,
            "n_trials_total": len(study.trials), "n_trials_completed": len(complete),
            "n_trials_failed": len(failed), "elapsed_seconds": elapsed, "stop_reason": stop_reason,
            "best_params": best.params if best else None, "best_objective": best.value if best else None,
            "best_fit_score": evidence.get("fit_score"), "best_fit_components": evidence.get("metrics", {}).get("fit_components"),
            "best_so_far_curve": curve, "mean_trial_time": mean(times) if times else None,
            "reference_manifest": study.user_attrs.get("reference_manifest"),
            "observation_access_log": str(self.access_log),
        }

    def get_trials_dataframe(self):
        study = optuna.load_study(study_name=self.calibration_id, storage=self.storage_url)
        return study.trials_dataframe()


def print_convergence_report(report):
    print(f"Calibration ID: {report['calibration_id']}")
    if report.get("is_synthetic"):
        print("SYNTHETIC calibration")
    print(f"Trials: {report['n_trials_completed']} completed, {report['n_trials_failed']} failed, budget {report['budget']}")
    print(f"Stop reason: {report['stop_reason']}")
    if report["best_fit_score"] is not None:
        print(f"Best objective: {report['best_objective']:.6f}")
        fit = report["best_fit_score"]
        print(f"Best trial rubric fit: {fit:.2f}/100 (cutoff {ACCEPTABLE_FIT_THRESHOLD:g})")
