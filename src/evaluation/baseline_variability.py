"""
Baseline Seed-to-Seed Variability Analysis

Runs multiple seeds of baseline (0% AV) scenario and computes variability metrics.
These measurements establish the natural stochastic variation for the flip-rule threshold.
"""

import json
import math
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass
import time

from src.simulation.dataset_runner import run_dataset_scenario
from src.evaluation.metrics import compute_metrics, metrics_to_dict
from src.common.errors import SimulationError


@dataclass
class VariabilityResult:
    """Variability statistics for a metric across seeds"""
    metric_name: str
    unit: str
    n_seeds: int
    values: List[float]  # Raw values from each seed
    mean: float
    std_dev: float
    min: float
    max: float
    confidence_interval_95: tuple  # (lower, upper)
    coefficient_of_variation: float  # std_dev / mean


def compute_variability_stats(
    values: List[float],
    metric_name: str,
    unit: str
) -> Optional[VariabilityResult]:
    """
    Compute variability statistics for a metric.
    
    Args:
        values: List of metric values from different seeds
        metric_name: Name of the metric
        unit: Unit of measurement
        
    Returns:
        VariabilityResult or None if insufficient data
    """
    # Filter out NaN values
    valid_values = [v for v in values if not math.isnan(v)]
    
    if len(valid_values) < 2:
        return None
    
    n = len(valid_values)
    mean_val = sum(valid_values) / n
    
    # Standard deviation
    variance = sum((v - mean_val) ** 2 for v in valid_values) / (n - 1)
    std_dev = math.sqrt(variance)
    
    # Confidence interval (95%) using t-distribution approximation
    # For large n, t ≈ 1.96; for small n, use conservative t=2.0
    t_value = 2.0 if n < 30 else 1.96
    margin = t_value * std_dev / math.sqrt(n)
    ci_lower = mean_val - margin
    ci_upper = mean_val + margin
    
    # Coefficient of variation
    cv = std_dev / abs(mean_val) if mean_val != 0 else float('inf')
    
    return VariabilityResult(
        metric_name=metric_name,
        unit=unit,
        n_seeds=n,
        values=valid_values,
        mean=mean_val,
        std_dev=std_dev,
        min=min(valid_values),
        max=max(valid_values),
        confidence_interval_95=(ci_lower, ci_upper),
        coefficient_of_variation=cv
    )


def estimate_runtime_and_storage(
    dataset_id: str,
    n_seeds: int,
    simulation_duration: int
) -> Dict[str, any]:
    """
    Estimate runtime and storage requirements for variability study.
    
    Args:
        dataset_id: Dataset identifier
        simulation_duration: Simulation duration in seconds
        n_seeds: Number of seeds to run
        
    Returns:
        Dictionary with estimates
    """
    # Run a smoke test to measure actual runtime
    storage_per_run_mb = None
    print("Running smoke test to measure runtime...")
    from src.simulation.dataset_runner import run_dataset_scenario
    import time
    
    try:
        manifest = run_dataset_scenario(
            dataset_id=dataset_id,
            scenario='baseline',
            seed=9999,  # Smoke test seed
            calibration_id=None,
            use_gui=False,
            timeout_s=60
        )
        if manifest.success:
            sim_time_per_run = manifest.duration_seconds
            storage_per_run_mb = sum(
                path.stat().st_size for path in Path(manifest.output_dir).iterdir() if path.is_file()
            ) / 1_000_000
            print(f"  Measured runtime: {sim_time_per_run:.1f}s for {simulation_duration}s simulation")
        else:
            # Fallback: conservative estimate
            sim_time_per_run = 10.0
            print(f"  Smoke test failed, using conservative estimate: {sim_time_per_run}s")
    except Exception as e:
        # Fallback: conservative estimate
        sim_time_per_run = 10.0
        print(f"  Smoke test error ({e}), using conservative estimate: {sim_time_per_run}s")
    
    total_sim_time = sim_time_per_run * n_seeds
    
    if storage_per_run_mb is None:
        storage_per_run_mb = 20.0
    total_storage_mb = storage_per_run_mb * n_seeds
    
    return {
        'dataset_id': dataset_id,
        'n_seeds': n_seeds,
        'simulation_duration_seconds': simulation_duration,
        'estimated_time_per_run_seconds': sim_time_per_run,
        'estimated_total_time_seconds': total_sim_time,
        'estimated_time_human': f"{total_sim_time:.1f} seconds",
        'estimated_storage_per_run_mb': storage_per_run_mb,
        'estimated_total_storage_mb': total_storage_mb
    }


def run_baseline_variability_study(
    dataset_id: str,
    n_seeds: int = 10,
    start_seed: int = 1,
    timeout_per_run: Optional[int] = None,
    retry_failures: bool = True
) -> Dict[str, any]:
    """
    Run baseline variability study with multiple seeds.
    
    Args:
        dataset_id: Dataset identifier
        n_seeds: Number of seeds to run
        start_seed: Starting seed value
        timeout_per_run: Timeout per run in seconds
        retry_failures: Whether to retry failed runs once
        
    Returns:
        Dictionary with variability results
    """
    from src.data.registry import load_dataset_config
    
    # Load dataset config
    config = load_dataset_config(dataset_id)
    simulation_duration = config.simulation.duration_seconds
    warmup_seconds = config.simulation.warmup_seconds
    
    # Print estimates
    estimates = estimate_runtime_and_storage(dataset_id, n_seeds, simulation_duration)
    print()
    print("=" * 70)
    print("BASELINE VARIABILITY STUDY - RUNTIME ESTIMATE")
    print("=" * 70)
    print(f"Dataset: {dataset_id}")
    print(f"Number of seeds: {n_seeds}")
    print(f"Simulation duration: {simulation_duration}s per run")
    print(f"Estimated time per run: {estimates['estimated_time_per_run_seconds']}s")
    print(f"Estimated total time: {estimates['estimated_time_human']}")
    print(f"Estimated storage: {estimates['estimated_total_storage_mb']:.1f} MB")
    print("=" * 70)
    print()
    
    # Collect results
    successful_runs = []
    failed_runs = []
    all_metrics = []
    
    start_time = time.time()
    
    for i, seed in enumerate(range(start_seed, start_seed + n_seeds)):
        print(f"[{i+1}/{n_seeds}] Running baseline with seed {seed}...")
        
        attempt = 1
        max_attempts = 2 if retry_failures else 1
        
        while attempt <= max_attempts:
            try:
                # Run simulation
                manifest = run_dataset_scenario(
                    dataset_id=dataset_id,
                    scenario='baseline',
                    seed=seed,
                    calibration_id=None,
                    use_gui=False,
                    timeout_s=timeout_per_run
                )
                
                if not manifest.success:
                    raise SimulationError(f"Simulation failed: {manifest.error_message}")
                
                # Compute metrics
                output_dir = Path(manifest.output_dir)
                tripinfo_file = Path(manifest.tripinfo_file)
                
                metrics = compute_metrics(
                    tripinfo_file=tripinfo_file,
                    warmup_seconds=warmup_seconds,
                    simulation_duration=simulation_duration,
                    network_file=config.get_sumo_network_path(),
                )
                
                # Save metrics
                metrics_dict = metrics_to_dict(metrics)
                metrics_dict['seed'] = seed
                metrics_dict['run_id'] = manifest.run_id
                
                metrics_file = output_dir / 'metrics.json'
                with open(metrics_file, 'w') as f:
                    json.dump(metrics_dict, f, indent=2)
                
                # Save report
                from src.evaluation.metrics import format_metrics_report
                report = format_metrics_report(metrics, dataset_id, manifest.run_id)
                report_file = output_dir / 'metrics_report.md'
                with open(report_file, 'w') as f:
                    f.write(report)
                
                print(f"  [OK] Seed {seed} completed")
                print(f"  Throughput: {metrics.throughput_veh_per_hour.value:.1f} veh/h")
                print(f"  Mean speed: {metrics.mean_speed.value:.2f} m/s")
                print()
                
                successful_runs.append({
                    'seed': seed,
                    'run_id': manifest.run_id,
                    'attempt': attempt,
                    'runtime_seconds': manifest.duration_seconds,
                })
                
                all_metrics.append(metrics_dict)
                
                break  # Success, exit retry loop
            
            except Exception as e:
                print(f"  [!] Seed {seed} attempt {attempt} failed: {e}")
                
                if attempt < max_attempts:
                    print(f"  Retrying (attempt {attempt + 1}/{max_attempts})...")
                    attempt += 1
                else:
                    print(f"  Failed after {max_attempts} attempts")
                    failed_runs.append({
                        'seed': seed,
                        'error': str(e),
                        'attempts': attempt
                    })
                    break
    
    end_time = time.time()
    elapsed = end_time - start_time
    
    # Compute variability statistics
    print()
    print("=" * 70)
    print("COMPUTING VARIABILITY STATISTICS")
    print("=" * 70)
    print()
    
    study_metrics = {
        "throughput_veh_per_hour": ("throughput", "veh_per_hour", "Throughput"),
        "mean_travel_time": ("travel_time", "mean", "Mean Travel Time"),
        "mean_speed": ("speed", "mean", "Mean Speed"),
        "speed_std_dev": ("speed", "std_dev", "Speed Std Dev"),
        "speed_variance": ("speed", "variance", "Speed Variance"),
        "mean_density": ("density", "mean", "Mean Density"),
        "mean_headway": ("headway", "mean", "Mean Headway"),
        "collision_count": ("safety", "collision_count", "Collision Count"),
        "emergency_brake_count": ("safety", "emergency_brake_count", "Emergency Brake Count"),
    }
    variability_results = {}
    for key, (category, name, label) in study_metrics.items():
        measurements = [metrics[category][name] for metrics in all_metrics]
        values = [item["value"] for item in measurements if item["value"] is not None]
        if values:
            variability_results[key] = compute_variability_stats(
                values, label, measurements[0]["unit"]
            )

    # Print summary
    print(f"Successful runs: {len(successful_runs)}/{n_seeds}")
    print(f"Failed runs: {len(failed_runs)}/{n_seeds}")
    print(f"Elapsed time: {elapsed:.1f}s ({elapsed/60:.1f} min)")
    actual_per_run = None
    if successful_runs:
        actual_per_run = sum(run["runtime_seconds"] for run in successful_runs) / len(successful_runs)
        print(f"Runtime per run: estimate {estimates['estimated_time_per_run_seconds']:.2f}s, "
              f"actual mean {actual_per_run:.2f}s")
    print()
    
    for metric_name, stats in variability_results.items():
        if stats:
            print(f"{stats.metric_name}:")
            print(f"  Mean: {stats.mean:.3f} {stats.unit}")
            print(f"  Std Dev: {stats.std_dev:.3f} {stats.unit}")
            print(f"  95% CI: [{stats.confidence_interval_95[0]:.3f}, {stats.confidence_interval_95[1]:.3f}]")
            print(f"  CV: {stats.coefficient_of_variation:.2%}")
            print(f"  Range: [{stats.min:.3f}, {stats.max:.3f}]")
            print()
    
    # Prepare output
    result = {
        'dataset_id': dataset_id,
        'scenario': 'baseline',
        'n_seeds_requested': n_seeds,
        'n_seeds_successful': len(successful_runs),
        'n_seeds_failed': len(failed_runs),
        'start_seed': start_seed,
        'end_seed': start_seed + n_seeds - 1,
        'simulation_duration_seconds': simulation_duration,
        'warmup_seconds': warmup_seconds,
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
        'elapsed_time_seconds': elapsed,
        'estimated_runtime_per_run_seconds': estimates['estimated_time_per_run_seconds'],
        'actual_mean_runtime_per_run_seconds': actual_per_run,
        'is_synthetic': config.is_synthetic,
        'successful_runs': successful_runs,
        'failed_runs': failed_runs,
        'passed': (len(successful_runs) == n_seeds and n_seeds >= 2 and any(
            variability_results[key] is not None and variability_results[key].std_dev > 0
            for key in ("throughput_veh_per_hour", "mean_travel_time", "mean_speed", "speed_variance")
            if key in variability_results
        )),
        'variability': {}
    }
    
    # Add variability stats
    for metric_name, stats in variability_results.items():
        if stats:
            result['variability'][metric_name] = {
                'metric_name': stats.metric_name,
                'unit': stats.unit,
                'n_seeds': stats.n_seeds,
                'mean': stats.mean,
                'std_dev': stats.std_dev,
                'flip_threshold_2sigma': 2 * stats.std_dev,
                'min': stats.min,
                'max': stats.max,
                'confidence_interval_95': {
                    'lower': stats.confidence_interval_95[0],
                    'upper': stats.confidence_interval_95[1]
                },
                'coefficient_of_variation': stats.coefficient_of_variation if math.isfinite(stats.coefficient_of_variation) else None,
                'values': stats.values  # All seed values
            }
    
    # Save to file
    output_file = Path(config.output_base_dir) / 'baseline_variability.json'
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w') as f:
        json.dump(result, f, indent=2, allow_nan=False)
    
    print("=" * 70)
    print("Baseline variability gate: " + ("PASS" if result["passed"] else "FAIL"))
    print(f"Results saved to: {output_file}")
    print("=" * 70)
    print()
    
    return result
