"""
Quick variability check: test if different seeds produce different outcomes.

ROBO-28 Prompt 6-FIX Step 4: Verify seed-to-seed variability.
"""

import json
import sys
from pathlib import Path
from src.simulation.dataset_runner import run_dataset_scenario
from src.evaluation.metrics import compute_metrics
from src.data.registry import load_dataset_config


def main():
    """Run variability check with different seeds."""
    dataset_id = "sumo_example"
    seeds = [1, 2, 3]  # Test 3 seeds
    
    print("=" * 70)
    print("QUICK VARIABILITY CHECK")
    print("=" * 70)
    print(f"Dataset: {dataset_id}")
    print(f"Seeds: {seeds}")
    print()
    
    # Load dataset config
    config = load_dataset_config(dataset_id)
    warmup = config.simulation.warmup_seconds
    duration = config.simulation.duration_seconds
    
    results = []
    
    for seed in seeds:
        print(f"[seed={seed}] Running simulation...")
        
        try:
            # Run simulation
            manifest = run_dataset_scenario(
                dataset_id=dataset_id,
                scenario='baseline',
                seed=seed,
                calibration_id=None,
                use_gui=False,
                timeout_s=120
            )
            
            if not manifest.success:
                print(f"  [!] Simulation failed: {manifest.error_message}")
                continue
            
            # Compute metrics
            tripinfo_file = Path(manifest.tripinfo_file)
            metrics = compute_metrics(
                tripinfo_file=tripinfo_file,
                warmup_seconds=warmup,
                simulation_duration=duration
            )
            
            # Extract key metrics
            result = {
                'seed': seed,
                'throughput_veh_per_hour': metrics.throughput_veh_per_hour.value,
                'mean_speed_m_s': metrics.mean_speed.value,
                'speed_variance': metrics.speed_std_dev.value ** 2 if metrics.speed_std_dev.value else None,
                'mean_travel_time_s': metrics.mean_travel_time.value
            }
            
            results.append(result)
            
            print(f"  Throughput: {result['throughput_veh_per_hour']:.1f} veh/h")
            print(f"  Mean speed: {result['mean_speed_m_s']:.2f} m/s")
            print(f"  Speed variance: {result['speed_variance']:.3f} m²/s²" if result['speed_variance'] else "  Speed variance: None")
            print(f"  Travel time: {result['mean_travel_time_s']:.2f} s")
            print()
            
        except Exception as e:
            print(f"  [!] Error: {e}")
            print()
            continue
    
    # Check if results are identical
    print("=" * 70)
    print("VARIABILITY ANALYSIS")
    print("=" * 70)
    
    if len(results) < 2:
        print("[!] INSUFFICIENT DATA: Need at least 2 successful runs")
        return 1
    
    # Check throughput variation
    throughputs = [r['throughput_veh_per_hour'] for r in results]
    tp_range = max(throughputs) - min(throughputs)
    tp_std = (sum((x - sum(throughputs)/len(throughputs))**2 for x in throughputs) / len(throughputs)) ** 0.5
    
    # Check speed variation
    speeds = [r['mean_speed_m_s'] for r in results]
    spd_range = max(speeds) - min(speeds)
    spd_std = (sum((x - sum(speeds)/len(speeds))**2 for x in speeds) / len(speeds)) ** 0.5
    
    # Check travel time variation
    travel_times = [r['mean_travel_time_s'] for r in results]
    tt_range = max(travel_times) - min(travel_times)
    tt_std = (sum((x - sum(travel_times)/len(travel_times))**2 for x in travel_times) / len(travel_times)) ** 0.5
    
    print(f"Throughput: range={tp_range:.2f} veh/h, std={tp_std:.2f} veh/h")
    print(f"Mean speed: range={spd_range:.4f} m/s, std={spd_std:.4f} m/s")
    print(f"Travel time: range={tt_range:.4f} s, std={tt_std:.4f} s")
    print()
    
    # Print all values
    print("All values:")
    print(f"  Throughput: {throughputs}")
    print(f"  Mean speed: {speeds}")
    print(f"  Travel time: {travel_times}")
    print()
    
    # Check for degenerate scenario
    VARIABILITY_THRESHOLD = 0.001  # 0.1% relative variation minimum
    tp_cv = tp_std / (sum(throughputs)/len(throughputs)) if sum(throughputs) > 0 else 0
    spd_cv = spd_std / (sum(speeds)/len(speeds)) if sum(speeds) > 0 else 0
    tt_cv = tt_std / (sum(travel_times)/len(travel_times)) if sum(travel_times) > 0 else 0
    
    print(f"Coefficient of variation:")
    print(f"  Throughput CV: {tp_cv:.4%}")
    print(f"  Mean speed CV: {spd_cv:.4%}")
    print(f"  Travel time CV: {tt_cv:.4%}")
    print()
    
    if tp_cv < VARIABILITY_THRESHOLD and spd_cv < VARIABILITY_THRESHOLD and tt_cv < VARIABILITY_THRESHOLD:
        print("[!] DEGENERATE SCENARIO DETECTED")
        print("    All metrics show < 0.1% variation across seeds.")
        print("    The scenario is NOT stochastic.")
        print("    This indicates deterministic behavior (sigma=0 or no congestion).")
        print()
        return 1
    else:
        print("[OK] SEED-TO-SEED VARIABILITY CONFIRMED")
        print(f"    Different seeds produce measurably different outcomes.")
        print()
        return 0


if __name__ == "__main__":
    sys.exit(main())
