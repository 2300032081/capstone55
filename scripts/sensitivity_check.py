"""
Quick sensitivity check: test if tau changes produce different outcomes.

ROBO-28 Prompt 6-FIX Step 4: Verify parameter sensitivity.
"""

import json
import sys
from pathlib import Path
from src.simulation.dataset_runner import run_dataset_scenario
from src.evaluation.metrics import compute_metrics
from src.data.registry import load_dataset_config


def main():
    """Run sensitivity check with different tau values."""
    dataset_id = "sumo_example"
    seed = 42  # Fixed seed
    tau_values = [0.8, 1.0, 1.2, 1.8]  # Test 4 tau values
    
    print("=" * 70)
    print("SENSITIVITY CHECK: tau parameter")
    print("=" * 70)
    print(f"Dataset: {dataset_id}")
    print(f"Seed: {seed} (FIXED)")
    print(f"tau values: {tau_values}")
    print()
    
    # Load dataset config
    config = load_dataset_config(dataset_id)
    warmup = config.simulation.warmup_seconds
    duration = config.simulation.duration_seconds
    
    results = []
    
    for tau in tau_values:
        print(f"[tau={tau}] Running simulation...")
        
        # Create scenario config with modified tau
        scenario_config = {
            'av_penetration': 0.0,
            'car_following_params': {
                'tau': tau
            }
        }
        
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
                'tau': tau,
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
    print("SENSITIVITY ANALYSIS")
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
    
    # Check for degenerate scenario
    SENSITIVITY_THRESHOLD = 0.01  # 1% relative variation
    tp_cv = tp_std / (sum(throughputs)/len(throughputs))
    spd_cv = spd_std / (sum(speeds)/len(speeds))
    tt_cv = tt_std / (sum(travel_times)/len(travel_times))
    
    print(f"Coefficient of variation:")
    print(f"  Throughput CV: {tp_cv:.2%}")
    print(f"  Mean speed CV: {spd_cv:.2%}")
    print(f"  Travel time CV: {tt_cv:.2%}")
    print()
    
    if tp_cv < SENSITIVITY_THRESHOLD and spd_cv < SENSITIVITY_THRESHOLD and tt_cv < SENSITIVITY_THRESHOLD:
        print("[!] SCENARIO DEFECT DETECTED")
        print("    All metrics show < 1% variation across tau values.")
        print("    The scenario is NOT sensitive to car-following parameters.")
        print("    This indicates insufficient congestion or missing stochasticity.")
        print()
        return 1
    else:
        print("[OK] PARAMETER SENSITIVITY CONFIRMED")
        print(f"    tau variations produce measurable metric changes.")
        print()
        return 0


if __name__ == "__main__":
    sys.exit(main())
