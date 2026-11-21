"""Screen each parameter against the frozen seed-to-seed variability."""

import hashlib
import json
import math
from pathlib import Path
import sys

import yaml

from src.common.errors import Robo28Error
from src.data.readiness import check_readiness
from src.data.registry import load_dataset_config
from src.evaluation.metrics import compute_metrics
from src.simulation.dataset_runner import get_software_versions, run_dataset_scenario


class CalibrationError(Robo28Error):
    """A calibration prerequisite or evaluation failed."""


DEFAULT_BOUNDS = "configs/calibration/parameter_bounds.yaml"
FROZEN_BASELINE = Path("docs/00_requirements/baseline_variability.json")
OBJECTIVE_WEIGHTS = Path("configs/calibration/objective_weights.yaml")
METRICS = ("throughput_veh_per_hour", "mean_speed", "speed_variance", "mean_travel_time")


def load_bounds(path):
    parameters = yaml.safe_load(Path(path).read_text(encoding="utf-8"))["parameters"]
    result = {}
    for parameter in parameters:
        name = parameter["name"]
        low, high = map(float, parameter["bounds"])
        if name in result or not math.isfinite(low) or not math.isfinite(high) or low >= high:
            raise CalibrationError(f"Invalid or duplicate bounds for {name}")
        result[name] = (low, high)
    if not result:
        raise CalibrationError("At least one parameter is required")
    return result


def mapping_path(dataset_id):
    return Path("configs/calibration") / f"{dataset_id}_mapping.yaml"


def input_fingerprint(config, bounds_file):
    assets = {
        "network": config.get_sumo_network_path(),
        "demand_and_base_model": config.get_sumo_routes_path(),
        "sumocfg": config.get_sumo_config_path(),
        "additional": config.get_dataset_root() / config.sumo.additional_file,
        "bounds": Path(bounds_file),
        "mapping": mapping_path(config.id),
        "objective_weights": OBJECTIVE_WEIGHTS,
        "baseline": FROZEN_BASELINE,
    }
    return {
        "assets": {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in assets.items()},
        "dataset": config.model_dump(mode="json"),
        "software": get_software_versions(),
    }


def require_supported_dataset(dataset_id):
    config = load_dataset_config(dataset_id)
    readiness = check_readiness(dataset_id)
    if not readiness.is_ready():
        errors = [finding[2:] for finding in readiness.findings if finding.startswith("✗ ")]
        raise CalibrationError(f"{readiness.status}: {'; '.join(errors)}")
    # The continuation plan explicitly uses this fixture for the synthetic smoke ladder.
    if dataset_id != "sumo_example" or not config.is_synthetic:
        raise CalibrationError("Empirical calibration requires matched calibration-partition observations and a frozen dataset baseline")
    return config


def sensitivity_path(config):
    return Path(config.output_base_dir) / "sensitivity_report.json"


def run_sensitivity(dataset_id, bounds_file=DEFAULT_BOUNDS, seed=42):
    config = require_supported_dataset(dataset_id)
    baseline = json.loads(FROZEN_BASELINE.read_bytes())
    manifest = json.loads((FROZEN_BASELINE.parent / "FROZEN_HASHES.json").read_bytes())
    fingerprint = input_fingerprint(config, bounds_file)
    if (baseline["dataset_id"] != dataset_id or not baseline["passed"]
            or fingerprint["assets"]["baseline"] != manifest["hashes"][FROZEN_BASELINE.name]):
        raise CalibrationError("Sensitivity requires the matching, verified baseline freeze")
    noise = {name: baseline["variability"][name]["std_dev"] for name in METRICS}
    parameters = {}
    for name, (low, high) in load_bounds(bounds_file).items():
        runs = []
        for value in (low, (low + high) / 2, high):
            try:
                run = run_dataset_scenario(
                    dataset_id, seed=seed, vehicle_parameters={name: value}, timeout_s=120,
                )
                if not run.success:
                    raise CalibrationError(run.error_message)
                measured = compute_metrics(
                    Path(run.tripinfo_file), warmup_seconds=run.warmup_sim_seconds,
                    simulation_duration=run.duration_sim_seconds, network_file=config.get_sumo_network_path(),
                )
                values = {key: getattr(measured, key).value for key in METRICS}
                if not all(math.isfinite(item) for item in values.values()):
                    raise CalibrationError("Missing measurement")
                runs.append({"value": value, "run_id": run.run_id, "metrics": values,
                             "runtime_seconds": run.duration_seconds,
                             "output_bytes": sum(p.stat().st_size for p in Path(run.output_dir).iterdir() if p.is_file())})
            except Robo28Error as error:
                runs.append({"value": value, "error": str(error)})
        successful = [run["metrics"] for run in runs if "metrics" in run]
        spans = {key: max(row[key] for row in successful) - min(row[key] for row in successful)
                 for key in METRICS} if len(successful) == 3 else {}
        responsive = [key for key, span in spans.items() if span > noise[key]]
        status = "IDENTIFIABLE" if responsive else "NON_IDENTIFIABLE" if spans else "FAILED"
        parameters[name] = {"status": status, "runs": runs, "metric_spans": spans, "responsive_metrics": responsive}
        print(f"{name}: {status} ({', '.join(responsive) or 'no metric exceeded seed noise'})")

    signatures = {
        tuple(run["metrics"].values()) for parameter in parameters.values()
        for run in parameter["runs"] if "metrics" in run
    }
    report = {
        "dataset_id": dataset_id, "is_synthetic": True, "seed": seed,
        "fingerprint": fingerprint, "seed_standard_deviations": noise, "parameters": parameters,
        "passed": len(signatures) > 1 and any(p["responsive_metrics"] for p in parameters.values())
        and all(p["status"] != "FAILED" for p in parameters.values()),
    }
    path = sensitivity_path(config)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    sys.exit(0 if run_sensitivity("sumo_example")["passed"] else 1)
