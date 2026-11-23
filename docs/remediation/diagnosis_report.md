# I-80 release gate | Diagnosis for review

**The v1 gate failed.** Eleven checks passed and four failed. All fifteen had determinate outcomes. KPI3 and AC3 reflect one failed transfer test. The confirmed calibration fit averaged 84.88/100, above the target of 80. No release tag was created. The preserved acceptance outputs and their SHA-256 manifest are in reports/ngsim_i80/v1_gate_result/.

## Holdout integrity

The [access ledger](holdout_ledger.md) documents the initial I-80 evaluation, two adaptive rechecks, and both US-101 studies. The I-80 holdout is consumed. The US-101 transfer gain of 100 percentage points fell to zero in the disjoint replication. Neither result alters v1.

## KPI3 and AC3 | Calibration fit did not transfer

A five-minute window passes only when the matched three-seed simulated mean for throughput, mean headway and each of six lane speeds lies inside its observed 95% interval. Each interval uses five one-minute block means, a Student t critical value with four degrees of freedom, and a lower bound truncated at zero. A measured miss fails the window even if another metric lacks evidence. A missing interval alone makes agreement indeterminate. Both profiles passed zero of two windows; gain was zero against +3 percentage points. In window one, calibrated lane 2 speed was 9.33 m/s versus 3.65 observed (interval 1.48 to 5.81). Throughput agreed in both windows.

The [lane table](calibration_lanes.md) compares every scored bin of the confirmed calibration episode. Lane 2 in the last bin matched aggregate seed-mean lane flow exactly at 1,464 vehicles/hour, while speed was 8.63 versus 7.08 m/s. Lanes 4 and 5 consistently underpredicted flow and lane 6 overpredicted it. The composite rubric includes speed, headway, lane changes and temporal flow correlation. A passing composite can coexist with systematic lane errors. Underweighting lane-level speed is a v2 hypothesis only.

First-observed and scheduled vehicle counts matched by lane, including the ramp. This supports entry-count reconstruction; realized insertion timing and subsequent lane allocation can still differ. The schematic merge and HOV eligibility proxy affect lane choices. The selected profile used lcSpeedGain 1.25 and lcCooperative 1.00. Its downstream lane-speed schedule used the calibration-period 85th percentile in 60 s blocks and was reused on holdout. Observed lane 2 holdout speed was below all three calibration-window means. A more congested regime and poor transfer of the boundary schedule are plausible. Neither a ramp bottleneck, demand timing, nor driver-model structure was isolated as the cause.

Evidence: results/ngsim_i80/boundary_calibration/b7d2899906f5/report.json; results/ngsim_i80/validation/faf80600fb2f/validation_report_reviewed.json; src/calibration/ngsim_pilot.py; src/evaluation/ngsim_validation.py.

## KPI5 | Safety envelope

The [event inventory](kpi5_events.md) lists the five original calibrated onsets, eighteen baseline onsets and fifteen safe-insertion recheck onsets. Four emergency-braking events and one critical time-to-collision event in the calibrated group rule out zero over 1,284.17 vehicle-km. Every gate event occurred at 0% AV. The same ramp motorcycle braked near the merge entrance in two seeds behind the same mainline car. The critical-TTC case had a ramp-origin leader. Another brake coincided with a minute boundary. Three-second trajectory histories support two lane-change conflicts and one additional merge interaction. For the critical-TTC event the leader entered the subject lane at the exact onset. The minute-boundary and downstream-junction braking cases remain unresolved. No exact same-seed, same-lane onset position recurred in the baseline; nearest distances are reported. Archived motion cannot uniquely attribute each event to insertion, unstable following or lane-change conflict. The gate audit omits junction-spanning leader pairs and mixed-AV runs.

Evidence: results/ngsim_i80/safety_audit.json and its indexed route/FCD files; results/ngsim_i80/braking_revision/original_brake_diagnostics.json.

## KPI2 | Profile and seed sensitivity

| Component (weight) | CACC | TraCI ACC |
|---|---:|---:|
|Variance ratio (40%)|35.65|35.35|
|Conclusion flip detection (35%)|100.00|100.00|
|Rank order (15%)|95.56|94.44|
|Magnitude consistency (10%)|67.37|53.19|
|Weighted score (target 80)|70.33|68.62|

No comparison met the frozen flip rule across 24 comparisons; raw signs can disagree below that rule. Between-profile variance relative to within-profile seed noise was the weakest component for both controllers. The table shows the profiles giving the largest range in the matched mean AV effect for each metric. Effects are measured relative to the matched human control (throughput in vehicles/hour, delay in seconds, violations per 1,000 vehicle-km).

|Controller|Metric|AV share with widest range|Lowest effect (profile)|Highest effect (profile)|Seed SD at 0% AV|
|---|---|---:|---|---|---:|
|CACC|delay|100%|-3.28 (1)|-2.18 (2)|0.240|
|CACC|throughput|75%|-380.00 (3)|-209.33 (5)|7.648|
|CACC|violation_rate|100%|-188.56 (2)|-148.32 (3)|2.030|
|TraCI ACC|delay|100%|-4.45 (5)|-3.28 (2)|0.240|
|TraCI ACC|throughput|50%|-85.33 (3)|-37.33 (5)|7.648|
|TraCI ACC|violation_rate|50%|-23.91 (2)|-6.35 (3)|2.030|

Seed SD comes from ten I-80 reference-profile seeds. The flip threshold is twice this SD. The frozen baseline_variability.json describes the synthetic example; it cannot quantify I-80 noise. The archived two-seed subset scores ranged from 66.46 to 67.43 for CACC and 62.56 to 65.25 for TraCI ACC. Seed choice affected scores, but none of those subsets cleared 80. These analyses do not identify a causal fraction attributable to seed noise.

Evidence: reports/tables/i80_av_effects.csv; results/ngsim_i80/av_stability/{report,empirical_baseline,variance_by_metric,failure_diagnostics}.json; docs/00_requirements/{rubrics.md,baseline_variability.json}.

## KPI4 | Recovery uncertainty

Seven of nine AV cases recovered (77.78%; exact two-sided Clopper-Pearson 95% interval 39.99% to 97.19%). Zero of nine matched human cases recovered (0%; 0% to 33.63%). KPI4 met the frozen criterion on the point estimate (7/9 vs 0/9). The 95% gain interval is -2.90 to +98.05 percentage points, so the gain is not statistically established. A conservative, at-least-95% interval for the gain is -2.90 to +98.05 points: subtract the opposite endpoints of simultaneous 97.5% Clopper-Pearson marginal intervals (Bonferroni). This permits dependence between the two arms. These binomial intervals assume independent cases within each arm. Nine cases across repeated fault types and seeds is a small, structured simulation sample; the interval cannot establish field effectiveness.

Evidence: results/ngsim_i80/recovery/report.json; reports/ngsim_i80/kpi4_evidence.json.

## Review decision

The diagnosis was approved at Stop 1. The original US-101 study has a protocol timestamp but no recorded exact read timestamp. No read time was reconstructed. The two unresolved braking events remain unresolved. See the [v2 proposal](v2_proposal.md) for Stop 2.
