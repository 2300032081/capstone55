"""Confirm synthetic fit near the published defaults on independent simulation seeds.

Run from the repository root with python -m scripts.confirm_synthetic_fit.
"""
import json
from pathlib import Path
from types import SimpleNamespace

import yaml

from src.calibration.engine import CalibrationConfig, CalibrationEngine
from src.calibration.mapping import validate_mapping
from src.calibration.objectives import ACCEPTABLE_FIT_THRESHOLD
from src.calibration.observations import read_synthetic_run
from src.calibration.sensitivity_check import mapping_path
from src.simulation.dataset_runner import run_dataset_scenario


def main():
    storage = Path("results/calibration")
    bounds = "configs/calibration/parameter_bounds.yaml"
    engine = CalibrationEngine(CalibrationConfig("sumo_example", "flow_only", bounds, 1, 20), storage)
    engine.require_gate()
    study = json.loads((storage / f"{engine.calibration_id}_report.json").read_bytes())
    dataset = engine.dataset_config
    mapping = validate_mapping(mapping_path(dataset.id), dataset.get_dataset_root() / dataset.sumo.additional_file)
    if not mapping["valid"]:
        raise ValueError(mapping["errors"])
    engine.mapping = mapping["config"]
    reference = SimpleNamespace(**json.loads(Path(study["reference_manifest"]).read_bytes()))
    engine.observed = read_synthetic_run(reference, engine.mapping, dataset.get_sumo_network_path())
    defaults = {p["name"]: p["default"] for p in yaml.safe_load(Path(bounds).read_bytes())["parameters"]}
    report = {"synthetic": True, "reference_manifest": study["reference_manifest"],
              "cutoff": ACCEPTABLE_FIT_THRESHOLD, "runs": []}
    output = storage / "synthetic_local_fit_confirmation.json"

    def evaluate(label, params, seed):
        if seed == reference.seed:
            raise ValueError("Simulation seed must differ from the reference")
        manifest = run_dataset_scenario(dataset.id, seed=seed, calibration_id="synthetic_local_fit",
                                        vehicle_parameters=params, detector_interval_seconds=300, timeout_s=120)
        if not manifest.success:
            raise RuntimeError(manifest.error_message)
        loss, fit, metrics = engine._score_trial(manifest)
        report["runs"].append({"stage": label, "params": params, "seed": seed, "flow_loss": loss,
                               "fit": fit, "components": metrics["fit_components"],
                               "manifest": str(Path(manifest.output_dir) / "manifest.json")})
        output.write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf-8")
        print(label, seed, round(fit, 3), flush=True)
        return fit >= ACCEPTABLE_FIT_THRESHOLD

    evaluate("default control", defaults, 101)
    for name, value in [("tau", 0.95), ("tau", 1.05), ("sigma", 0.45), ("sigma", 0.55)]:
        params = dict(defaults, **{name: value})
        if evaluate("candidate", params, 101):
            confirmations = [evaluate("repeat", params, seed) for seed in (102, 103, 104)]
            if all(confirmations):
                report["confirmed_params"] = params
                break
    output.write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf-8")
    return 0 if "confirmed_params" in report else 1


if __name__ == "__main__":
    raise SystemExit(main())
