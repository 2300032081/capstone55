"""Regenerate research figures from archived results."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from research_evidence import (
    ABLATION, ACCEPTANCE, ALTERNATIVES, APPROACHES, FIT, REPORTS, STABILITY,
    VALIDATION, profiles, read,
)

OUT = REPORTS / "figures"
COLORS = ("#21618c", "#ad5832", "#417855", "#795383", "#586474")


def save(fig, name, title, dataset="NGSIM I-80"):
    fig.suptitle(f"{dataset} | {title}", fontweight="bold")
    if dataset == "sumo_example":
        fig.text(0.5, 0.55, "SYNTHETIC", ha="center", rotation=23,
                 fontsize=54, color="#93351c", alpha=0.20)
    for ext in ("pdf", "png"):
        fig.savefig(OUT / f"{name}.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)


def calibration():
    training = read(FIT)
    trials = training["trials"]
    params = list(trials[0]["vector"])
    fig, axes = plt.subplots(2, 3, figsize=(10, 5.5), sharey=True, layout="constrained")
    for ax, param in zip(axes.flat, params, strict=True):
        ax.scatter([r["vector"][param] for r in trials], [r["fit_score"] for r in trials],
                   color=COLORS[0], alpha=0.7)
        ax.axhline(training["fit_cutoff"], color=COLORS[1], linestyle="--")
        ax.set_xlabel(param)
    fig.supylabel("Single-seed training fit (points / 100)")
    save(fig, "i80_fit_parameters", "Calibration fit versus parameters")

    accepted = profiles()
    labels = [p["trial"] for p in accepted]
    distance = np.zeros((len(labels), len(labels)))
    for pair in read(ALTERNATIVES)["selection"]["pairwise"]:
        i, j = (labels.index(pair[key][1]) for key in ("a", "b"))
        distance[i, j] = distance[j, i] = pair["distance"]
    fig, ax = plt.subplots(figsize=(6.2, 4.8), layout="constrained")
    image = ax.imshow(distance, cmap="Blues")
    for (i, j), value in np.ndenumerate(distance):
        ax.text(j, i, f"{value:.2f}", ha="center", va="center",
                color="white" if value > distance.max() * 0.6 else "black")
    ax.set_xticks(range(len(labels)), labels)
    ax.set_yticks(range(len(labels)), labels)
    fig.colorbar(image, ax=ax, label="Normalized parameter distance")
    save(fig, "i80_parameter_diversity", "Distance between accepted calibrations")


def agreement():
    groups = read(VALIDATION)["groups"]
    windows = groups["calibrated"]["windows"]
    fig, axes = plt.subplots(len(windows), 3, figsize=(12, 6), layout="constrained", squeeze=False)
    for index, (row, window) in enumerate(zip(axes, windows, strict=True)):
        metrics = window["metrics"]
        speed = [key for key in metrics if key.endswith("_m_s")]
        for ax, keys, ticks, unit in zip(
            row, [["flow_veh_per_hour"], ["mean_headway_seconds"], speed],
            [["Station"], ["Station"], [key.split("_")[1] for key in speed]],
            ["Flow (vehicles/hour)", "Headway (s)", "Lane mean speed (m/s)"], strict=True,
        ):
            for x, key in enumerate(keys):
                datum = metrics[key]
                obs, ci = datum["observed"], datum["observed_ci95"]
                if obs is None:
                    ax.text(x, 0.97, "Missing", transform=ax.get_xaxis_transform(),
                            va="top", ha="center", fontsize=7)
                else:
                    error = [[obs - ci[0]], [ci[1] - obs]] if ci is not None and None not in ci else None
                    ax.errorbar(x - 0.18, obs, yerr=error, fmt="o", capsize=3,
                                color=COLORS[0], label="Observed (95% CI)" if x == 0 else None)
                    if error is None:
                        ax.text(x, 0.97, "CI unavailable", transform=ax.get_xaxis_transform(),
                                va="top", ha="center", fontsize=7)
                for offset, group, color in zip((0, 0.18), ("baseline", "calibrated"), COLORS[1:3], strict=True):
                    value = groups[group]["windows"][index]["metrics"][key]["simulated_mean"]
                    if value is not None:
                        ax.scatter(x + offset, value, marker="D", color=color,
                                   label=group.title() if x == 0 else None)
            ax.set_xticks(range(len(ticks)), ticks)
            ax.set_xlim(-0.5, len(ticks) - 0.5)
            ax.set_ylabel(unit)
            ax.set_title(f"Holdout window {window['window']}")
    axes[0, 2].legend(fontsize=8)
    save(fig, "i80_observed_simulated", "Observed and simulated holdout traffic")


def av_effects():
    effects = read(STABILITY)["paired_effects"]
    labels = {"throughput": "Flow change (vehicles/hour)",
              "delay": "Delay reduction (s/vehicle)",
              "violation_rate": "Violation-rate reduction\n(events/1,000 vehicle-km)"}
    fig, axes = plt.subplots(2, 3, figsize=(14, 7), layout="constrained")
    for row, (approach, name) in zip(axes, APPROACHES.items(), strict=True):
        for ax, (metric, label) in zip(row, labels.items(), strict=True):
            for i, (profile, color) in enumerate(zip(profiles(), COLORS, strict=True)):
                trial = profile["trial"]
                rows = sorted((e for e in effects if e["approach"] == approach
                               and e["metric"] == metric and e["calibration"] == trial),
                              key=lambda e: e["penetration"])
                means = np.array([e["mean"] for e in rows])
                lo, hi = np.array([e["ci95"] for e in rows]).T
                ax.errorbar([e["penetration"] + (i - 2) * 2 for e in rows], means,
                            yerr=[means - lo, hi - means], marker="o", markersize=3,
                            capsize=2, color=color, label=trial)
            ax.axhline(0, color="#454545", linewidth=0.8)
            ax.set(title=name, xlabel="AV penetration (%)", ylabel=label,
                   xticks=sorted({e["penetration"] for e in effects}))
    axes[0, 0].legend(title="Calibration", fontsize=8)
    save(fig, "i80_av_benefits", "Paired effects versus matched human controls (95% CI)")


def summaries():
    stability = read(STABILITY)["scores"]
    fig, ax = plt.subplots(figsize=(8, 4), layout="constrained")
    keys = list(stability["a"]["components"])
    x = np.arange(len(keys) + 1)
    for i, (approach, name) in enumerate(APPROACHES.items()):
        scores = stability[approach]
        ax.bar(x + (i - 0.5) * 0.35, [scores["components"][k] for k in keys]
               + [scores["full_rubric_score"]], width=0.35, color=COLORS[i], label=name)
    ax.set(xticks=x, xticklabels=[k.replace("_", " ").title() for k in keys] + ["Overall"],
           ylabel="Rubric points / 100", ylim=(0, 107))
    ax.legend()
    save(fig, "i80_conclusion_stability", "Conclusion stability rubric")

    kpis = read(ACCEPTANCE)["findings"]
    rows = [(key, kpis[key]) for key in kpis if key.startswith("KPI")]
    fig, ax = plt.subplots(figsize=(7, 2.6), layout="constrained")
    ax.axis("off")
    names = ["Calibration fit", "Conclusion stability", "Independent agreement", "Safe recovery", "Safety envelope"]
    table = ax.table(cellText=[[key, name, finding["status"]] for (key, finding), name in zip(rows, names, strict=True)],
                     colLabels=["Indicator", "Measure", "Result"], loc="center", colWidths=[0.20, 0.55, 0.25])
    table.scale(1, 1.45)
    for i, (_, finding) in enumerate(rows, start=1):
        table[i, 2].set_facecolor("#d9eadf" if finding["status"] == "PASS" else "#f6ded5")
    save(fig, "i80_kpi_summary", "Empirical KPI outcomes")

    groups = read(ABLATION)["groups"]
    fig, ax = plt.subplots(figsize=(7, 4), layout="constrained")
    ax.boxplot([[r["fit_score"] for r in group["accepted"]] for group in groups.values()])
    ax.set_xticks(range(1, len(groups) + 1), [k.replace("_", " ").title() for k in groups])
    ax.set_ylabel("Accepted calibration fit (points / 100)")
    save(fig, "synthetic_ablation", "Flow-only and multi-metric calibration", "sumo_example")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 10})
    calibration()
    agreement()
    av_effects()
    summaries()


if __name__ == "__main__":
    main()
