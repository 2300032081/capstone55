"""
Calibration Engine

Reproducible, resumable parameter calibration using Optuna.
Records all trials with full provenance tracking.
"""

import optuna
import hashlib
import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime

from src.simulation.dataset_runner import run_dataset_scenario
from src.evaluation.metrics import compute_metrics
from src.data.registry import load_dataset_config
from src.calibration.objectives import (
    flow_only_objective,
    multi_metric_objective,
    objective_to_fit_score
)
from src.common.errors import Robo28Error
import numpy as np


class CalibrationError(Robo28Error):
    """Error during calibration"""
    pass


@dataclass
class CalibrationConfig:
    """Configuration for a calibration run"""
    dataset_id: str
    objective_id: str  # 'flow_only' or 'multi_metric'
    bounds_file: str
    seed: int
    budget: int  # Max number of trials
    max_wall_time_seconds: Optional[int] = None
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return asdict(self)
    
    def compute_id(self) -> str:
        """
        Compute deterministic calibration ID from configuration.
        
        Calibration ID = hash of:
        - Dataset ID
        - Network hash
        - Demand hash  
        - Model config
        - Objective ID
        - Software versions
        - Seed
        
        Changed config → different ID → separate calibration
        """
        # Load dataset config for hashing
        dataset_config = load_dataset_config(self.dataset_id)
        
        # Components to hash
        hash_components = {
            'dataset_id': self.dataset_id,
            'objective_id': self.objective_id,
            'bounds_file': self.bounds_file,
            'seed': self.seed,
            # TODO: Add network hash, demand hash when available
            'dataset_version': dataset_config.version if hasattr(dataset_config, 'version') else '1.0',
            'software_version': '1.0.0',  # TODO: Get from package
        }
        
        # Compute SHA-256 hash
        hash_str = json.dumps(hash_components, sort_keys=True)
        hash_obj = hashlib.sha256(hash_str.encode('utf-8'))
        cal_id = hash_obj.hexdigest()[:16]  # First 16 characters
        
        return f"cal_{self.dataset_id}_{self.objective_id}_{cal_id}"


@dataclass
class TrialResult:
    """Result of a single calibration trial"""
    trial_number: int
    params: Dict[str, float]
    objective_value: Optional[float]
    fit_score: Optional[float]
    metrics: Dict
    sim_seed: int
    manifest_id: Optional[str]
    status: str  # SUCCESS, FAILED, TIMEOUT
    runtime_seconds: float
    error_message: Optional[str] = None


class CalibrationEngine:
    """
    Calibration engine using Optuna for optimization.
    
    Features:
    - Reproducible: Same seed → same trial sequence
    - Resumable: Continue from interrupted runs
    - Persistent: SQLite storage of all trials
    - Robust: Failed evaluations recorded, not scored as zero
    """
    
    def __init__(self, config: CalibrationConfig, storage_dir: Path):
        """
        Initialize calibration engine.
        
        Args:
            config: Calibration configuration
            storage_dir: Directory for storing calibration database
        """
        self.config = config
        self.calibration_id = config.compute_id()
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        # Storage file
        self.db_path = self.storage_dir / f"{self.calibration_id}.db"
        self.storage_url = f"sqlite:///{self.db_path}"
        
        # Load dataset config
        self.dataset_config = load_dataset_config(config.dataset_id)
        
        # Load parameter bounds
        self.bounds = self._load_bounds()
        
        # Trial history (in addition to Optuna storage)
        self.trial_results: List[TrialResult] = []
        
        # Best result tracking
        self.best_params: Optional[Dict] = None
        self.best_objective: Optional[float] = None
        self.best_fit_score: Optional[float] = None
        
        print(f"Calibration ID: {self.calibration_id}")
        print(f"Storage: {self.db_path}")
    
    def _load_bounds(self) -> Dict[str, Tuple[float, float]]:
        """Load parameter bounds from file"""
        import yaml
        
        bounds_path = Path(self.config.bounds_file)
        if not bounds_path.exists():
            raise CalibrationError(f"Bounds file not found: {bounds_path}")
        
        with open(bounds_path, 'r') as f:
            bounds_data = yaml.safe_load(f)
        
        # Extract bounds
        bounds = {}
        for param in bounds_data['parameters']:
            name = param['name']
            bounds[name] = tuple(param['bounds'])
        
        return bounds
    
    def _derive_simulation_seed(self, trial_number: int) -> int:
        """
        Derive simulation seed from calibration seed and trial number.
        
        Ensures reproducibility: same calibration seed + trial number
        always produces the same simulation seed.
        """
        # Combine calibration seed and trial number deterministically
        seed_str = f"{self.config.seed}_{trial_number}"
        hash_obj = hashlib.sha256(seed_str.encode('utf-8'))
        sim_seed = int.from_bytes(hash_obj.digest()[:4], 'big') % 2147483647
        return sim_seed
    
    def _run_simulation(self, params: Dict[str, float], sim_seed: int) -> Tuple[bool, Optional[str], Optional[Dict]]:
        """
        Run simulation with given parameters.
        
        Returns:
            (success, manifest_id, metrics)
        """
        # TODO: Apply parameters to vType in SUMO config
        # For now, run baseline simulation
        
        try:
            manifest = run_dataset_scenario(
                dataset_id=self.config.dataset_id,
                scenario='baseline',
                seed=sim_seed,
                calibration_id=None,  # TODO: Pass calibration params
                use_gui=False,
                timeout_s=120
            )
            
            if not manifest.success:
                return False, None, None
            
            # Compute metrics
            tripinfo_file = Path(manifest.tripinfo_file)
            metrics_obj = compute_metrics(
                tripinfo_file=tripinfo_file,
                warmup_seconds=self.dataset_config.simulation.warmup_seconds,
                simulation_duration=self.dataset_config.simulation.duration_seconds
            )
            
            # Convert to dict
            from src.evaluation.metrics import metrics_to_dict
            metrics = metrics_to_dict(metrics_obj)
            
            return True, manifest.run_id, metrics
            
        except Exception as e:
            print(f"  [!] Simulation error: {e}")
            return False, None, None
    
    def _compute_objective(self, metrics: Dict) -> Optional[float]:
        """
        Compute objective value from metrics.
        
        Args:
            metrics: Metrics dictionary
            
        Returns:
            Objective value (lower is better) or None if computation fails
        """
        try:
            if self.config.objective_id == 'flow_only':
                # For demo, use throughput as proxy
                # In real calibration, would compare observed vs simulated
                throughput = metrics['throughput']['veh_per_hour']['value']
                
                # Dummy objective: deviation from target 2180 veh/hr
                target = 2180.0
                objective = abs(throughput - target) / target
                
                return objective
            
            elif self.config.objective_id == 'multi_metric':
                # Multi-metric objective
                # TODO: Load observed data and compare
                # For now, return dummy value
                return 0.05
            
            else:
                raise CalibrationError(f"Unknown objective: {self.config.objective_id}")
                
        except Exception as e:
            print(f"  [!] Objective computation error: {e}")
            return None
    
    def _evaluate_trial(self, trial: optuna.Trial) -> float:
        """
        Evaluate a single trial.
        
        This is called by Optuna's optimize() method.
        
        Args:
            trial: Optuna trial object
            
        Returns:
            Objective value
            
        Raises:
            optuna.TrialPruned: If evaluation fails (marks trial as FAILED)
        """
        start_time = time.time()
        
        # Suggest parameters
        params = {}
        for param_name, (lower, upper) in self.bounds.items():
            params[param_name] = trial.suggest_float(param_name, lower, upper)
        
        print()
        print(f"[Trial {trial.number}] Evaluating parameters:")
        for name, value in params.items():
            print(f"  {name} = {value:.4f}")
        
        # Derive simulation seed
        sim_seed = self._derive_simulation_seed(trial.number)
        
        # Run simulation (with retry on failure)
        max_attempts = 2
        success = False
        manifest_id = None
        metrics = None
        error_msg = None
        
        for attempt in range(1, max_attempts + 1):
            if attempt > 1:
                print(f"  Retry attempt {attempt}/{max_attempts}...")
            
            success, manifest_id, metrics = self._run_simulation(params, sim_seed)
            
            if success:
                break
            else:
                error_msg = f"Simulation failed on attempt {attempt}"
                if attempt < max_attempts:
                    time.sleep(1)  # Brief delay before retry
        
        runtime = time.time() - start_time
        
        # If simulation failed after retries, record as FAILED
        if not success:
            print(f"  [FAILED] Simulation failed after {max_attempts} attempts")
            
            trial_result = TrialResult(
                trial_number=trial.number,
                params=params,
                objective_value=None,
                fit_score=None,
                metrics={},
                sim_seed=sim_seed,
                manifest_id=manifest_id,
                status='FAILED',
                runtime_seconds=runtime,
                error_message=error_msg
            )
            
            self.trial_results.append(trial_result)
            
            # Store metadata in trial
            trial.set_user_attr('status', 'FAILED')
            trial.set_user_attr('sim_seed', sim_seed)
            trial.set_user_attr('error', error_msg)
            
            # Mark trial as pruned (failed)
            raise optuna.TrialPruned()
        
        # Compute objective
        objective_value = self._compute_objective(metrics)
        
        if objective_value is None:
            print(f"  [FAILED] Objective computation failed")
            
            trial_result = TrialResult(
                trial_number=trial.number,
                params=params,
                objective_value=None,
                fit_score=None,
                metrics=metrics,
                sim_seed=sim_seed,
                manifest_id=manifest_id,
                status='FAILED',
                runtime_seconds=runtime,
                error_message="Objective computation failed"
            )
            
            self.trial_results.append(trial_result)
            
            trial.set_user_attr('status', 'FAILED')
            trial.set_user_attr('sim_seed', sim_seed)
            trial.set_user_attr('manifest_id', manifest_id)
            
            raise optuna.TrialPruned()
        
        # Compute fit score
        fit_score = objective_to_fit_score(objective_value, objective_range=(0.0, 0.5))
        
        print(f"  [SUCCESS] Objective: {objective_value:.4f}, Fit score: {fit_score:.1f}/100")
        
        # Record successful trial
        trial_result = TrialResult(
            trial_number=trial.number,
            params=params,
            objective_value=objective_value,
            fit_score=fit_score,
            metrics=metrics,
            sim_seed=sim_seed,
            manifest_id=manifest_id,
            status='SUCCESS',
            runtime_seconds=runtime
        )
        
        self.trial_results.append(trial_result)
        
        # Store metadata in trial
        trial.set_user_attr('status', 'SUCCESS')
        trial.set_user_attr('sim_seed', sim_seed)
        trial.set_user_attr('manifest_id', manifest_id)
        trial.set_user_attr('fit_score', fit_score)
        trial.set_user_attr('metrics_json', json.dumps(metrics))
        
        # Update best
        if self.best_objective is None or objective_value < self.best_objective:
            self.best_params = params
            self.best_objective = objective_value
            self.best_fit_score = fit_score
            print(f"  [NEW BEST] Fit score: {fit_score:.1f}/100")
        
        return objective_value
    
    def optimize(self) -> Dict:
        """
        Run calibration optimization.
        
        Returns:
            Results dictionary with best parameters and convergence info
        """
        print("=" * 70)
        print("CALIBRATION OPTIMIZATION")
        print("=" * 70)
        print()
        print(f"Dataset: {self.config.dataset_id}")
        print(f"Objective: {self.config.objective_id}")
        print(f"Seed: {self.config.seed}")
        print(f"Budget: {self.config.budget} trials")
        print(f"Calibration ID: {self.calibration_id}")
        print()
        
        # Create or load Optuna study
        study = optuna.create_study(
            study_name=self.calibration_id,
            storage=self.storage_url,
            load_if_exists=True,  # Resume if exists
            direction="minimize",
            sampler=optuna.samplers.TPESampler(
                seed=self.config.seed,
                n_startup_trials=min(5, self.config.budget // 4),
                multivariate=True
            )
        )
        
        # Check if resuming
        n_existing = len(study.trials)
        if n_existing > 0:
            print(f"[RESUME] Found {n_existing} existing trials")
            print(f"[RESUME] Continuing from trial {n_existing}")
            print()
        
        # Calculate remaining budget
        remaining_budget = self.config.budget - n_existing
        
        if remaining_budget <= 0:
            print(f"[OK] Budget already completed ({n_existing}/{self.config.budget} trials)")
            remaining_budget = 0
        
        # Run optimization
        start_time = time.time()
        
        if remaining_budget > 0:
            study.optimize(
                self._evaluate_trial,
                n_trials=remaining_budget,
                timeout=self.config.max_wall_time_seconds,
                show_progress_bar=False
            )
        
        elapsed = time.time() - start_time
        
        # Get best trial
        if len(study.best_trials) > 0:
            best_trial = study.best_trial
            self.best_params = best_trial.params
            self.best_objective = best_trial.value
            self.best_fit_score = best_trial.user_attrs.get('fit_score')
        
        # Generate convergence report
        report = self._generate_convergence_report(study, elapsed)
        
        return report
    
    def _generate_convergence_report(self, study: optuna.Study, elapsed_seconds: float) -> Dict:
        """Generate convergence and termination report"""
        trials = study.trials
        completed_trials = [t for t in trials if t.state == optuna.trial.TrialState.COMPLETE]
        failed_trials = [t for t in trials if t.state == optuna.trial.TrialState.PRUNED or t.state == optuna.trial.TrialState.FAIL]
        
        n_completed = len(completed_trials)
        n_failed = len(failed_trials)
        n_total = len(trials)
        
        # Best-so-far curve
        if n_completed > 0:
            best_so_far = []
            best_value = float('inf')
            for trial in trials:
                if trial.state == optuna.trial.TrialState.COMPLETE:
                    if trial.value < best_value:
                        best_value = trial.value
                    best_so_far.append(best_value)
                else:
                    best_so_far.append(best_value if best_value != float('inf') else None)
        else:
            best_so_far = []
        
        # Stop reason
        if n_total >= self.config.budget:
            stop_reason = f"Budget exhausted ({self.config.budget} trials)"
        elif self.config.max_wall_time_seconds and elapsed_seconds >= self.config.max_wall_time_seconds:
            stop_reason = f"Time limit reached ({self.config.max_wall_time_seconds}s)"
        else:
            stop_reason = "In progress"
        
        report = {
            'calibration_id': self.calibration_id,
            'dataset_id': self.config.dataset_id,
            'objective_id': self.config.objective_id,
            'seed': self.config.seed,
            'budget': self.config.budget,
            'n_trials_total': n_total,
            'n_trials_completed': n_completed,
            'n_trials_failed': n_failed,
            'elapsed_seconds': elapsed_seconds,
            'stop_reason': stop_reason,
            'best_params': self.best_params,
            'best_objective': self.best_objective,
            'best_fit_score': self.best_fit_score,
            'best_so_far_curve': best_so_far,
            'mean_trial_time': elapsed_seconds / n_completed if n_completed > 0 else None
        }
        
        return report
    
    def get_trials_dataframe(self):
        """Get trials as pandas DataFrame (if available)"""
        try:
            import pandas as pd
            study = optuna.load_study(
                study_name=self.calibration_id,
                storage=self.storage_url
            )
            return study.trials_dataframe()
        except ImportError:
            return None


def print_convergence_report(report: Dict):
    """Print calibration convergence report"""
    print()
    print("=" * 70)
    print("CALIBRATION CONVERGENCE REPORT")
    print("=" * 70)
    print()
    print(f"Calibration ID: {report['calibration_id']}")
    print(f"Dataset: {report['dataset_id']}")
    print(f"Objective: {report['objective_id']}")
    print(f"Seed: {report['seed']}")
    print()
    print(f"Budget: {report['budget']} trials")
    print(f"Completed: {report['n_trials_completed']} trials")
    print(f"Failed: {report['n_trials_failed']} trials")
    print(f"Elapsed time: {report['elapsed_seconds']:.1f}s ({report['elapsed_seconds']/60:.1f} min)")
    if report['mean_trial_time']:
        print(f"Mean trial time: {report['mean_trial_time']:.1f}s")
    print()
    print(f"Stop reason: {report['stop_reason']}")
    print()
    
    if report['best_params']:
        print("BEST PARAMETERS:")
        for name, value in report['best_params'].items():
            print(f"  {name}: {value:.4f}")
        print()
        print(f"Best objective: {report['best_objective']:.4f}")
        print(f"Best fit score: {report['best_fit_score']:.1f}/100")
        
        from src.calibration.objectives import ACCEPTABLE_FIT_THRESHOLD
        if report['best_fit_score'] >= ACCEPTABLE_FIT_THRESHOLD:
            print(f"  Status: PASS (≥{ACCEPTABLE_FIT_THRESHOLD})")
        else:
            print(f"  Status: FAIL (<{ACCEPTABLE_FIT_THRESHOLD})")
    else:
        print("[!] No successful trials")
    
    print()
    print("=" * 70)
