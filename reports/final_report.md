# ROBO-28 research report

## NGSIM I-80 empirical results

Acceptance recorded **11 PASS, 4 FAIL, 0 BLOCKED, 0 NOT RUN**. The selected calibration averaged **84.88 points out of 100** on the calibration window. The calibration search confirmed **4** additional distinct profiles. [Acceptance report](ngsim_i80/acceptance_report.md) · [Calibration comparison](tables/i80_calibrations.md) · [Fit by parameter](figures/i80_fit_parameters.pdf) · [Parameter distances](figures/i80_parameter_diversity.pdf)

The original held-out baseline agreed in **0%** of windows, and the calibrated model agreed in **0%** against a **3%** target. In the first scoring window, simulated lane-two speed averaged **9.33 m/s**, while the observed mean was **3.65 m/s**. Some observed intervals were missing in the later window. Measured speed misses were sufficient to determine the outcome. [Holdout comparison](figures/i80_observed_simulated.pdf) · [Reviewed validation](../results/ngsim_i80/validation/faf80600fb2f/validation_report_reviewed.json)

The paired AV matrix recorded **0 qualifying sign flips** in **24 comparisons**. Stability scored **70.33** for CACC and **68.62** for TraCI ACC. Both approaches fell below the frozen target. Effect estimates and their intervals are available by profile, penetration, and metric. [AV effects](figures/i80_av_benefits.pdf) · [Paired estimates](tables/i80_av_effects.csv) · [Flip comparisons](tables/i80_flip_results.csv) · [Stability rubric](figures/i80_conclusion_stability.pdf)

Under simulated fault injection, the matched human runs recovered at **0.00%**, and AV runs recovered at **77.78%**, a gain of **77.78 percentage points**. The separate trajectory safety audit detected **at least 5 violations**, sufficient to fail the zero-event requirement. [KPI table](tables/i80_kpis.md) · [Negative tests](tables/i80_negative_tests.md) · [Review packet](review_packet/README.md)

## NGSIM US-101 transfer

The original transfer gained **100 percentage points** across **2** scoring windows, and the disjoint replication gained **0 percentage points**. [Transfer report](../results/ngsim_us101/cross_site/report.json) · [Replication](../results/ngsim_us101/independent_replication/report.json)

The exploratory follow-up is **BLOCKED** before any SUMO run. The historical reader decoded the full CSV before filtering, so the proposed window cannot be certified unread. The lane-speed hypothesis remains untested. The original NGSIM I-80 gate failure stands. [V2 outcome](../docs/remediation/v2_outcome.md)

## Synthetic pipeline verification

The SUMO example network ran the flow-only and multi-metric ablation. Both selections produced the same accepted-fit distribution in that fixture. [Watermarked ablation figure](figures/synthetic_ablation.pdf)

## Methods and limitations

The study uses observed NGSIM trajectories for traffic conditions and compares the modeled approaches in SUMO. AV effects, fault recovery and safety-envelope events are simulation outcomes. Further field validation and independent review remain pending. [Methods](../docs/methods.md) · [Provenance](../docs/data_provenance.md) · [Limitations](../docs/limitations.md) · [Reproducibility](../docs/reproducibility.md)
