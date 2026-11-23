"""Reproducible static comparison of saved calibrations and AV experiments."""

import csv
import json
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace

import matplotlib
from matplotlib.figure import Figure

from src.calibration.mapping import load_mapping_config
from src.calibration.observations import read_synthetic_run
from src.calibration.sensitivity_check import mapping_path
from src.common.errors import SimulationError
from src.data.registry import load_dataset_config
from src.evaluation.ablation import ablation_path
from src.evaluation.av_benefit import BENEFITS, effects
from src.evaluation.flip_detector import detect_flips, frozen_variability, stability
from src.experiments.matrix import compute_config_hash, file_hash, write_json

LABELS = {"throughput_veh_per_hour": "Throughput gain (veh/h)", "mean_travel_time": "Travel time saved (s)"}


def load_context(dataset, candidates=None):
    cfg = load_dataset_config(dataset)
    root = Path(cfg.output_base_dir)
    path = root / "matrix/full/matrix.json"
    report = json.loads(path.read_bytes())
    if report["dataset"] != dataset:
        raise SimulationError("Matrix dataset does not match the request")
    selected = list(candidates) if candidates else list(report["profiles"])
    if set(selected) - report["profiles"].keys() or len(set(selected)) != len(selected):
        raise SimulationError("Select distinct calibration ID:trial identifiers from the matrix")
    rows = [json.loads(Path(file).read_bytes()) for file in report["cells"]]
    if any(row["dataset"] != dataset for row in rows):
        raise SimulationError("Matrix contains a foreign dataset")
    return cfg, root, path, report, selected, rows


def flip_report(dataset, candidates=None):
    cfg, root, path, matrix, selected, rows = load_context(dataset, candidates)
    baseline = frozen_variability(dataset)
    benefits = effects(rows, selected, matrix["seeds"])
    comparisons = detect_flips(benefits, baseline)
    complete = comparisons and all(row["complete"] for row in comparisons)
    status = ("flip" if any(row["flips"] for row in comparisons) else "no_flip") if complete else "insufficient_data"
    return {"dataset": dataset, "is_synthetic": cfg.is_synthetic, "status": status,
            "matrix": str(path), "matrix_sha256": file_hash(path), "seeds": matrix["seeds"],
            "calibrations": selected, "benefits": benefits, "comparisons": comparisons,
            "stability": {approach: stability([row for row in benefits if row["approach"] == approach],
                                               [row for row in comparisons if row["approach"] == approach], baseline)
                          for approach in ("a", "b")},
            "matrix_identical_metric_flags": matrix["identical_metric_defects"]}


def _write_csv(path, rows):
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _plot_benefits(output, report):
    figure = Figure(figsize=(12, 7), layout="constrained")
    axes = figure.subplots(2, 2, sharex=True)
    for row_index, approach in enumerate(("a", "b")):
        for col, metric in enumerate(BENEFITS):
            ax = axes[row_index, col]
            ax.axhline(0, color="#728391", linewidth=.8)
            for index, profile in enumerate(report["calibrations"], 1):
                values = [r for r in report["benefits"] if (r["calibration"], r["approach"], r["metric"])
                          == (profile, approach, metric) and not r["missing_seeds"] and r["mean"] is not None]
                if not values:
                    continue
                line, = ax.plot([r["penetration"] for r in values], [r["mean"] for r in values],
                                marker="o", linewidth=1.1, label=f"Calibration {index}")
                for value in values:
                    if value["ci95"]:
                        ax.vlines(value["penetration"], *value["ci95"], color=line.get_color(), alpha=.45)
            ax.set_title(f"Approach {approach.upper()}")
            ax.set_ylabel(LABELS[metric])
            ax.set_xticks([25, 50, 75, 100])
            if row_index == 1:
                ax.set_xlabel("AV penetration (%)")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    if handles:
        figure.legend(handles, labels, loc="outside upper center", ncol=min(len(handles), 5))
    _save(figure, output / "av_benefits")


def _save(figure, path):
    figure.savefig(path.with_suffix(".png"), dpi=180)
    figure.savefig(path.with_suffix(".pdf"), dpi=180, metadata={"CreationDate": None, "ModDate": None})


def _observation_comparison(cfg, root, profiles, output):
    manifests = {file.parent.name: file for file in root.glob("*/manifest.json")}
    mapping = load_mapping_config(mapping_path(cfg.id))
    network = cfg.get_sumo_network_path()
    observations, rows = {}, []
    figure = Figure(figsize=(11, 4), layout="constrained")
    ax = figure.subplots()
    for index, row in enumerate(profiles, 1):
        reference, simulation = Path(row["reference_manifest"]), manifests.get(row["manifest_id"])
        if simulation is None or not reference.is_file():
            continue
        for path in (reference, simulation):
            if path not in observations:
                manifest = SimpleNamespace(**json.loads(path.read_bytes()))
                observations[path] = read_synthetic_run(manifest, mapping, network)["flow_series"].tolist()
        actual, predicted = observations[reference], observations[simulation]
        if len(actual) != len(predicted):
            raise SimulationError("Observed and simulated flow windows do not match")
        for window, (obs, sim) in enumerate(zip(actual, predicted), 1):
            rows.append({"calibration": f"{row['calibration_id']}:{row['trial']}", "window": window,
                         "reference_vehicles": obs, "simulated_vehicles": sim,
                         "reference_manifest": str(reference), "simulation_manifest": str(simulation)})
        if index == 1:
            ax.plot(range(1, len(actual) + 1), actual, color="#253244", linewidth=2.5, label="Synthetic reference")
        ax.plot(range(1, len(predicted) + 1), predicted, linewidth=1.2, label=f"Calibration {index}")
    if rows:
        ax.set(xlabel="Five-minute measurement window", ylabel="Vehicles summed across mapped detectors")
        ax.legend(ncol=2)
        _save(figure, output / "calibration_flow")
        _write_csv(output / "calibration_flow.csv", rows)
    return rows


def ablation_comparison(dataset, matrix, benefits):
    path = ablation_path(dataset)
    if not path.is_file():
        return {"status": "insufficient_data", "reason": "Ablation results are unavailable"}
    report = json.loads(path.read_bytes())
    baseline_profiles = matrix["profiles"]
    groups = {}
    for objective, group in report["groups"].items():
        matches = {}
        unmatched = []
        for row in group["accepted"]:
            key = f"{row['calibration_id']}:{row['trial']}"
            match = next((id_ for id_, params in baseline_profiles.items() if params == row["params"]), None)
            if match:
                matches[key] = match
            else:
                unmatched.append(key)
        measured = defaultdict(list)
        for row in benefits:
            if row["calibration"] in matches.values() and not row["missing_seeds"]:
                measured[row["approach"], row["penetration"], row["metric"]].append(row["mean"])
        groups[objective] = {
            "selected": len(group["accepted"]), "attempted": group["attempted"],
            "parameter_spread": group["spread"], "matched_matrix_profiles": matches,
            "profiles_without_matrix_results": unmatched,
            "av_benefit_spread": [
                {"approach": a, "penetration": p, "metric": m, "min": min(values), "max": max(values),
                 "n": len(values), "range": max(values) - min(values) if len(values) > 1 else None}
                for (a, p, m), values in measured.items()
            ],
        }
    sufficient = (report["status"] == "COMPLETE" and len(groups) == 2
                  and all(g["selected"] and not g["profiles_without_matrix_results"]
                          and len(g["av_benefit_spread"]) == 16 for g in groups.values()))
    return {"status": "complete" if sufficient else "insufficient_data", "groups": groups, "source": str(path)}


def export_comparison(dataset, candidates=None):
    matplotlib.use("Agg")
    cfg, root, _, matrix, selected, _ = load_context(dataset, candidates)
    report = flip_report(dataset, selected)
    output = root / "explorer"
    if selected != list(matrix["profiles"]):
        output = output / ("selection_" + compute_config_hash({"profiles": selected})[:12])
    output.mkdir(parents=True, exist_ok=True)
    source = Path("results/calibration") / f"{dataset}_alternatives.json"
    calibration = json.loads(source.read_bytes())["groups"]["standard"]["accepted"]
    by_id = {f"{row['calibration_id']}:{row['trial']}": row for row in calibration}
    ordered = [by_id[key] for key in selected]
    reference = matrix["profiles"][selected[0]]
    parameters = [{"calibration": key, "fit_score": row["fit_score"], "objective": row["objective"],
                   **row["params"], **{f"delta_{name}": val - reference[name] for name, val in row["params"].items()}}
                  for key, row in zip(selected, ordered)]
    _write_csv(output / "parameters.csv", parameters)
    _write_csv(output / "av_benefits.csv", [{k: v for k, v in row.items() if k != "pairs"} for row in report["benefits"]])
    _plot_benefits(output, report)
    flow = _observation_comparison(cfg, root, ordered, output)
    _, _, _, _, all_profiles, cells = load_context(dataset)
    ablation = ablation_comparison(dataset, matrix, effects(cells, all_profiles, matrix["seeds"]))
    write_json(output / "comparison.json", {
        **report, "parameter_table": parameters, "observed_vs_simulated_flow": flow, "ablation": ablation,
        "calibration_source": str(source), "calibration_source_sha256": file_hash(source),
        "limitations": ["Synthetic reference and one network", "CIs are based on three paired seeds",
                        "The matrix retains previously audited identical-metric flags"],
    })
    return output, report
