"""Regenerate the Prompt 16 research outputs from archived evidence."""

from research_evidence import (
    ACCEPTANCE, ALTERNATIVES, FIT, REPORTS, STABILITY, TRANSFER, VALIDATION, read, write,
)


def render_report():
    evidence = []

    def number(label, path, *keys, fmt="", count=False):
        value = read(path)
        for key in keys:
            value = value[key]
        value = len(value) if count else value
        displayed = format(value, fmt)
        location = "/" + "/".join(map(str, keys))
        evidence.append((label, displayed, path.as_posix(), f"count({location})" if count else location))
        return displayed

    def finding(label, kpi, *keys, fmt=".2f"):
        return number(label, ACCEPTANCE, "findings", kpi, "value", *keys, fmt=fmt)

    statuses = ", ".join(f"{number(f'{status} count', ACCEPTANCE, 'counts', status)} {status}"
                         for status in ("PASS", "FAIL", "BLOCKED", "NOT RUN"))
    fit = number("Training fit", FIT, "average_across_seeds", fmt=".2f")
    alternatives = number("Confirmed alternatives", ALTERNATIVES, "distinct_alternatives", count=True)
    baseline = finding("I-80 baseline agreement", "KPI3", "baseline_percent", fmt=".0f")
    calibrated = finding("I-80 calibrated agreement", "KPI3", "calibrated_percent", fmt=".0f")
    agreement_target = finding("I-80 agreement target", "KPI3", "target_percent", fmt=".0f")
    lane = number("First-window calibrated lane 2 speed", VALIDATION, "groups", "calibrated",
                  "windows", 0, "metrics", "lane_2_mean_speed_m_s", "simulated_mean", fmt=".2f")
    observed = number("First-window observed lane 2 speed", VALIDATION, "groups", "calibrated",
                      "windows", 0, "metrics", "lane_2_mean_speed_m_s", "observed", fmt=".2f")
    comparisons = number("AV comparisons", STABILITY, "comparisons", count=True)
    study = read(STABILITY)
    flips = sum(len(row["flips"]) for row in study["comparisons"])
    evidence.append(("Qualifying flips", str(flips), STABILITY.as_posix(), "sum(count(/comparisons/*/flips))"))
    cacc = finding("CACC stability", "KPI2", "a")
    acc = finding("TraCI ACC stability", "KPI2", "b")
    human = finding("Human recovery", "KPI4", "baseline_percent")
    av = finding("AV recovery", "KPI4", "av_percent")
    recovery = finding("Recovery gain", "KPI4", "gain_pp")
    events = finding("Measured safety violations", "KPI5", "events", fmt="d")
    transfer = number("US-101 transfer gain", TRANSFER, "cross_site_agreement", "gain_pp", fmt=".0f")
    transfer_windows = number("US-101 scoring windows", TRANSFER, "observed_intervals", count=True)
    replication = TRANSFER.parent.parent / "independent_replication/report.json"
    replication_gain = number("US-101 replication gain", replication, "cross_site_agreement", "gain_pp", fmt=".0f")

    document = f"""# ROBO-28 research report

## NGSIM I-80 empirical results

Acceptance recorded **{statuses}**. The selected calibration averaged **{fit} points out of 100** on the calibration window. The calibration search confirmed **{alternatives}** additional distinct profiles. [Acceptance report](ngsim_i80/acceptance_report.md) · [Calibration comparison](tables/i80_calibrations.md) · [Fit by parameter](figures/i80_fit_parameters.pdf) · [Parameter distances](figures/i80_parameter_diversity.pdf)

The original held-out baseline agreed in **{baseline}%** of windows, and the calibrated model agreed in **{calibrated}%** against a **{agreement_target}%** target. In the first scoring window, simulated lane-two speed averaged **{lane} m/s**, while the observed mean was **{observed} m/s**. Some observed intervals were missing in the later window. Measured speed misses were sufficient to determine the outcome. [Holdout comparison](figures/i80_observed_simulated.pdf) · [Reviewed validation](../{VALIDATION.as_posix()})

The paired AV matrix recorded **{flips} qualifying sign flips** in **{comparisons} comparisons**. Stability scored **{cacc}** for CACC and **{acc}** for TraCI ACC. Both approaches fell below the frozen target. Effect estimates and their intervals are available by profile, penetration, and metric. [AV effects](figures/i80_av_benefits.pdf) · [Paired estimates](tables/i80_av_effects.csv) · [Flip comparisons](tables/i80_flip_results.csv) · [Stability rubric](figures/i80_conclusion_stability.pdf)

Under simulated fault injection, the matched human runs recovered at **{human}%**, and AV runs recovered at **{av}%**, a gain of **{recovery} percentage points**. The separate trajectory safety audit detected **at least {events} violations**, sufficient to fail the zero-event requirement. [KPI table](tables/i80_kpis.md) · [Negative tests](tables/i80_negative_tests.md) · [Review packet](review_packet/README.md)

## NGSIM US-101 transfer

The original transfer gained **{transfer} percentage points** across **{transfer_windows}** scoring windows, and the disjoint replication gained **{replication_gain} percentage points**. [Transfer report](../{TRANSFER.as_posix()}) · [Replication](../{replication.as_posix()})

The exploratory follow-up is **BLOCKED** before any SUMO run. The historical reader decoded the full CSV before filtering, so the proposed window cannot be certified unread. The lane-speed hypothesis remains untested. The original NGSIM I-80 gate failure stands. [V2 outcome](../docs/remediation/v2_outcome.md)

## Synthetic pipeline verification

The SUMO example network ran the flow-only and multi-metric ablation. Both selections produced the same accepted-fit distribution in that fixture. [Watermarked ablation figure](figures/synthetic_ablation.pdf)

## Methods and limitations

The study uses observed NGSIM trajectories for traffic conditions and compares the modeled approaches in SUMO. AV effects, fault recovery and safety-envelope events are simulation outcomes. Further field validation and independent review remain pending. [Methods](../docs/methods.md) · [Provenance](../docs/data_provenance.md) · [Limitations](../docs/limitations.md) · [Reproducibility](../docs/reproducibility.md)
"""
    evidence.append(("Training score scale", "100", ACCEPTANCE.as_posix(), "/findings/KPI1/detail"))
    return document, evidence


def main():
    from make_figures import main as make_figures
    from make_tables import main as make_tables

    make_figures()
    make_tables()
    document, _ = render_report()
    write(REPORTS / "final_report.md", document)


if __name__ == "__main__":
    main()
