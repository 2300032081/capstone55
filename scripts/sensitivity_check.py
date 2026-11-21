"""Run the Prompt 6-FIX synthetic tau sensitivity check."""

import json
from pathlib import Path

from src.data.registry import load_dataset_config
from src.evaluation.metrics import compute_metrics
from src.simulation.dataset_runner import run_dataset_scenario


def main():
    config = load_dataset_config("sumo_example")
    results = []
    for tau in (0.8, 1.2, 1.8):
        manifest = run_dataset_scenario(config.id, seed=42, tau=tau, timeout_s=120)
        if not manifest.success:
            raise RuntimeError(manifest.error_message)
        metrics = compute_metrics(
            tripinfo_file=Path(manifest.tripinfo_file),
            warmup_seconds=manifest.warmup_sim_seconds,
            simulation_duration=manifest.duration_sim_seconds,
            network_file=config.get_sumo_network_path(),
        )
        result = {
            "tau": tau,
            "run_id": manifest.run_id,
            "throughput_veh_per_hour": metrics.throughput_veh_per_hour.value,
            "mean_speed_m_s": metrics.mean_speed.value,
            "speed_variance_m2_s2": metrics.speed_variance.value,
            "mean_travel_time_s": metrics.mean_travel_time.value,
        }
        results.append(result)
        print(json.dumps(result, allow_nan=False))

    output = Path(config.output_base_dir) / "tau_quick_check.json"
    output.write_text(
        json.dumps({"is_synthetic": True, "seed": 42, "runs": results}, indent=2) + "\n",
        encoding="utf-8",
    )
    signatures = {tuple(row.values())[2:] for row in results}
    if len(signatures) != len(results):
        print("Scenario defect: at least two tau values produced identical metrics")
        return 1
    print(f"SYNTHETIC: all tested tau values produced distinct metrics. Evidence: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
