"""Confirm distinct I-80 profiles using only the archived calibration window."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

from src.calibration.analysis import MIN_DISTANCE, analyze_profiles, normalized_distance
from src.calibration.engine import study_lock
from src.calibration.ngsim_boundary import CONFIRMATION_SEEDS, evaluate
from src.calibration.ngsim_pilot import DATASET, SEED, _inputs, measure
from src.calibration.sensitivity_check import DEFAULT_BOUNDS, load_bounds
from src.common.errors import SimulationError
from src.data.registry import load_dataset_config
from src.evaluation.kpis import calibration_fit
from src.evaluation.validation import I80, check_calibration_access, read_json
from src.experiments.matrix import file_hash, verify_prerequisites, write_json


ROOT = Path("results/ngsim_i80/empirical_alternatives")
# One-factor and paired changes around the archived profile, chosen before any new trials.
CHANGES = (
    {"sigma": .20}, {"sigma": .80}, {"lcCooperative": .65}, {"lcSpeedGain": .65},
    {"lcSpeedGain": 1.85}, {"tau": 1.10, "minGap": 1.55, "sigma": .28},
    {"tau": 1.45, "minGap": 2.15, "sigma": .72}, {"sigma": .58, "lcCooperative": .55},
)


def run():
    verify_prerequisites()
    ROOT.mkdir(parents=True, exist_ok=True)
    with study_lock(ROOT / "run.lock"):
        return evaluate_alternatives()


def evaluate_alternatives():
    closure = read_json(I80 / "calibration_closure.json")
    path = Path(closure["calibration_report"])
    if file_hash(path) != closure["calibration_report_sha256"]:
        raise SimulationError("Archived calibration report changed")
    source = read_json(path)
    best = source["best_by_fit"]
    config = load_dataset_config(DATASET)
    assets = config.get_sumo_config_path().parent
    pilot = read_json(Path(config.output_base_dir) / "pilot/report.json")
    for name, digest in pilot["assets"]["file_hashes"].items():
        if file_hash(assets / name) != digest:
            raise SimulationError(f"Archived calibration input changed: {name}")
    parquet = Path(config.processed_data_path) / "trajectories.parquet"
    if (file_hash(parquet) != closure["processed_sha256"]
            or file_hash(parquet.with_name("split_manifest.json")) != closure["split_sha256"]):
        raise SimulationError("Frozen calibration inputs changed")
    closed_bounds = load_bounds(DEFAULT_BOUNDS)
    bounds = {name: closed_bounds[name] for name in best["vector"] if name != "boundary_quantile"}
    bounds["boundary_quantile"] = tuple(source["boundary"]["quantile_bounds"])
    vectors = [{**best["vector"], **change} for change in CHANGES]
    if any(not bounds[key][0] <= value <= bounds[key][1] for vector in vectors for key, value in vector.items()):
        raise SimulationError("Planned alternative outside the archived bounds")
    plan = {"dataset": DATASET, "source": str(path), "source_sha256": file_hash(path),
            "split_sha256": closure["split_sha256"], "bounds": bounds, "candidates": vectors,
            "seeds": [SEED, *CONFIRMATION_SEEDS]}
    plan_file = ROOT / "plan.json"
    if not plan_file.exists():
        write_json(plan_file, plan)
    elif read_json(plan_file) != {**plan, "bounds": {key: list(value) for key, value in bounds.items()}}:
        raise SimulationError("The alternative search plan changed")
    inputs = ROOT / "observation_access.jsonl"
    observed, observation = _inputs(config, ROOT)
    check_calibration_access([observation], closure["start_ms"], closure["split_sha256"])
    expected = measure(observed)
    print(f"Planned {len(vectors)} training screens plus seed confirmation for eligible profiles.", flush=True)

    def trial(item):
        number, seed = item
        folder = ROOT / f"trial_{number}_seed{seed}"
        manifest = folder / "manifest.json"
        if manifest.is_file():
            saved = read_json(manifest)
            if (saved["dataset"] == DATASET and saved["seed"] == seed and saved["vector"] == vectors[number]
                    and all(Path(saved[key]).is_file() for key in ("tripinfo", "fcd", "log"))
                    and all(file_hash(folder / name) == digest for name, digest in saved["asset_hashes"].items())):
                return {"status": "COMPLETE", **saved, "manifest": str(manifest)}
        if folder.exists():
            folder = folder.with_name(f"{folder.name}_{uuid4().hex[:8]}")
        try:
            result = evaluate(folder, assets, expected, observed, source["trials"][0]["parameters"],
                              vectors[number], seed, hov=True)
        except (SimulationError, OSError, ValueError) as error:
            return {"status": "FAIL", "seed": seed, "fit_score": None, "error": str(error)}
        print(f"Profile {number + 1}, seed {seed}: {result['fit_score']:.2f}/100", flush=True)
        return {"status": "COMPLETE", **result, "manifest": str(folder / "manifest.json")}

    with ThreadPoolExecutor(max_workers=3) as pool:
        screens = list(pool.map(trial, ((number, SEED) for number in range(len(vectors)))))
        eligible = [(number, row) for number, row in enumerate(screens)
                    if row["fit_score"] is not None and row["fit_score"] >= source["fit_cutoff"]]
        repeats = dict.fromkeys((number for number, _ in eligible))
        for number in repeats:
            repeats[number] = list(pool.map(trial, ((number, seed) for seed in CONFIRMATION_SEEDS)))
    confirmations = []
    candidates = [{"calibration_id": DATASET, "trial": "reference", "status": "COMPLETE",
                   "fit_score": source["average_across_seeds"], "params": best["vector"]}]
    for number, screen in enumerate(screens):
        result = calibration_fit([screen, *repeats[number]]) if number in repeats else None
        confirmations.append({"number": number, "vector": vectors[number], "screen": screen,
                              "repeat_runs": repeats.get(number, []), "confirmed": result})
        if result and result["value"] is not None:
            candidates.append({"calibration_id": DATASET, "trial": str(number + 1), "status": "COMPLETE",
                               "fit_score": result["value"], "params": vectors[number]})
    selection = analyze_profiles(candidates, bounds, {"parameters": {}})
    alternatives = [profile for profile in selection["accepted"] if profile["trial"] != "reference"
                    and normalized_distance(profile["params"], best["vector"], bounds) >= MIN_DISTANCE]
    report = {"dataset": DATASET, "is_synthetic": False, "plan": str(plan_file), "observation": observation,
              "access_log": str(inputs), "confirmations": confirmations, "selection": selection,
              "distinct_alternatives": alternatives,
              "status": "PASS" if selection["target_met"] and len(alternatives) >= 2 else "FAIL"}
    write_json(ROOT / "report.json", report)
    return report


if __name__ == "__main__":
    result = run()
    print(f"Empirical diversity {result['status']}. Selected {len(result['selection']['accepted'])} profiles.")
    raise SystemExit(0 if result["status"] == "PASS" else 2)
