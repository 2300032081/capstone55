"""
Calibration Cost Estimator

Estimates computational cost before running calibration.
Requires --confirm when estimate exceeds configured limits.
"""

import time
from pathlib import Path
from typing import Dict, Tuple
from dataclasses import dataclass

from src.simulation.dataset_runner import run_dataset_scenario
from src.data.registry import load_dataset_config
from src.common.errors import Robo28Error


class CostLimitExceeded(Robo28Error):
    """Estimated cost exceeds configured limit"""
    pass


@dataclass
class CostEstimate:
    """Cost estimate for calibration run"""
    n_trials: int
    estimated_time_per_trial_seconds: float
    estimated_total_time_seconds: float
    estimated_total_time_human: str
    estimated_storage_per_trial_mb: float
    estimated_total_storage_mb: float
    measured_sample_time: float
    confidence: str  # HIGH, MEDIUM, LOW
    warnings: list


# Cost limits (configurable)
DEFAULT_MAX_TRIALS = 100
DEFAULT_MAX_TIME_HOURS = 2.0
DEFAULT_MAX_STORAGE_MB = 500.0


def measure_trial_runtime(dataset_id: str, timeout_s: int = 120) -> Tuple[float, bool]:
    """
    Measure actual runtime of a single trial by running a smoke test.
    
    Args:
        dataset_id: Dataset identifier
        timeout_s: Timeout for trial
        
    Returns:
        (measured_time_seconds, success)
    """
    print(f"Measuring trial runtime for {dataset_id}...")
    
    start_time = time.time()
    
    try:
        manifest = run_dataset_scenario(
            dataset_id=dataset_id,
            scenario='baseline',
            seed=99999,  # Cost estimation seed
            calibration_id=None,
            use_gui=False,
            timeout_s=timeout_s
        )
        
        elapsed = time.time() - start_time
        
        if manifest.success:
            print(f"  Measured time: {elapsed:.1f}s")
            return elapsed, True
        else:
            print(f"  [!] Trial failed: {manifest.error_message}")
            return elapsed, False
            
    except Exception as e:
        elapsed = time.time() - start_time
        print(f"  [!] Trial error: {e}")
        return elapsed, False


def estimate_calibration_cost(
    dataset_id: str,
    n_trials: int,
    measure_sample: bool = True,
    sensitivity_report: dict | None = None,
) -> CostEstimate:
    """
    Estimate computational cost for calibration.
    
    Args:
        dataset_id: Dataset identifier
        n_trials: Number of trials
        measure_sample: Whether to run a sample trial to measure time
        
    Returns:
        CostEstimate with projected costs
    """
    warnings = []
    
    # Measure or estimate time per trial
    if sensitivity_report is not None:
        runs = [run for parameter in sensitivity_report["parameters"].values() for run in parameter["runs"]]
        measured_time = max(run["runtime_seconds"] for run in runs)
        confidence = "Measured sensitivity samples"
    elif measure_sample:
        measured_time, success = measure_trial_runtime(dataset_id)
        
        if not success:
            warnings.append("Sample trial failed - using fallback estimate")
            measured_time = 10.0  # Fallback
            confidence = "LOW"
        else:
            confidence = "HIGH"
    else:
        # Use dataset-specific estimates
        if dataset_id == 'sumo_example':
            measured_time = 6.0
        elif dataset_id == 'ngsim_i80':
            measured_time = 15.0
        elif dataset_id == 'pems':
            measured_time = 20.0
        else:
            measured_time = 10.0
            warnings.append("Unknown dataset - using generic estimate")
        
        confidence = "MEDIUM"
    
    # Add overhead for objective computation (~5%)
    time_per_trial = measured_time * 1.05
    
    # Total time
    total_time = time_per_trial * n_trials
    
    # Human-readable time
    if total_time < 60:
        time_human = f"{total_time:.0f} seconds"
    elif total_time < 3600:
        time_human = f"{total_time / 60:.1f} minutes"
    else:
        time_human = f"{total_time / 3600:.1f} hours"
    
    # Storage estimate
    # Per trial: tripinfo XML (~20 KB), metrics JSON (~5 KB), db entry (~1 KB)
    storage_per_trial_mb = (
        max(run["output_bytes"] for run in runs) * 1.05 / 1_000_000
        if sensitivity_report is not None else 50.0
    )
    total_storage_mb = storage_per_trial_mb * n_trials
    
    # Check for large budgets
    if n_trials > 100:
        warnings.append(f"Large budget ({n_trials} trials) - consider starting smaller")
    
    if total_time > 3600:
        warnings.append(f"Long runtime ({time_human}) - consider parallelization")
    
    return CostEstimate(
        n_trials=n_trials,
        estimated_time_per_trial_seconds=time_per_trial,
        estimated_total_time_seconds=total_time,
        estimated_total_time_human=time_human,
        estimated_storage_per_trial_mb=storage_per_trial_mb,
        estimated_total_storage_mb=total_storage_mb,
        measured_sample_time=measured_time,
        confidence=confidence,
        warnings=warnings
    )


def check_cost_limits(
    estimate: CostEstimate,
    max_trials: int = DEFAULT_MAX_TRIALS,
    max_time_hours: float = DEFAULT_MAX_TIME_HOURS,
    max_storage_mb: float = DEFAULT_MAX_STORAGE_MB
) -> Tuple[bool, list]:
    """
    Check if estimated cost exceeds limits.
    
    Args:
        estimate: Cost estimate
        max_trials: Maximum number of trials
        max_time_hours: Maximum runtime in hours
        max_storage_mb: Maximum storage in MB
        
    Returns:
        (within_limits, exceeded_limits_messages)
    """
    exceeded = []
    
    if estimate.n_trials > max_trials:
        exceeded.append(
            f"Budget {estimate.n_trials} exceeds limit {max_trials} trials"
        )
    
    max_time_seconds = max_time_hours * 3600
    if estimate.estimated_total_time_seconds > max_time_seconds:
        exceeded.append(
            f"Estimated time {estimate.estimated_total_time_human} exceeds limit {max_time_hours:.1f} hours"
        )
    
    if estimate.estimated_total_storage_mb > max_storage_mb:
        exceeded.append(
            f"Estimated storage {estimate.estimated_total_storage_mb:.1f} MB exceeds limit {max_storage_mb:.0f} MB"
        )
    
    return len(exceeded) == 0, exceeded


def print_cost_estimate(estimate: CostEstimate):
    """Print cost estimate to console"""
    print()
    print("=" * 70)
    print("CALIBRATION COST ESTIMATE")
    print("=" * 70)
    print()
    print(f"Number of trials: {estimate.n_trials}")
    print(f"Estimated time per trial: {estimate.estimated_time_per_trial_seconds:.1f}s")
    print(f"Estimated total time: {estimate.estimated_total_time_human}")
    print(f"Estimated storage: {estimate.estimated_total_storage_mb:.1f} MB")
    print()
    print(f"Confidence: {estimate.confidence}")
    if estimate.measured_sample_time:
        print(f"Based on measured sample: {estimate.measured_sample_time:.1f}s")
    print()
    
    if estimate.warnings:
        print("WARNINGS:")
        for warning in estimate.warnings:
            print(f"  ⚠ {warning}")
        print()
    
    print("=" * 70)


def require_confirmation(
    estimate: CostEstimate,
    force_confirm: bool = False,
    auto_confirm: bool = False
) -> bool:
    """
    Require user confirmation if cost is high.
    
    Args:
        estimate: Cost estimate
        force_confirm: Always require confirmation
        auto_confirm: Skip confirmation (for automated runs)
        
    Returns:
        True if confirmed, False otherwise
    """
    # Check if confirmation needed
    within_limits, exceeded = check_cost_limits(estimate)
    
    needs_confirm = force_confirm or not within_limits
    
    if not needs_confirm:
        return True
    
    if auto_confirm:
        print("[AUTO-CONFIRM] Proceeding without user confirmation")
        return True
    
    # Print estimate
    print_cost_estimate(estimate)
    
    if exceeded:
        print("COST LIMITS EXCEEDED:")
        for msg in exceeded:
            print(f"  ✗ {msg}")
        print()
    
    # Request confirmation
    print("Proceed with calibration? [y/N]: ", end='')
    
    try:
        response = input().strip().lower()
        return response in ['y', 'yes']
    except (EOFError, KeyboardInterrupt):
        print()
        return False
