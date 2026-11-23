# NGSIM v2 proposal

**Stop 2 approval draft.** The v1 I-80 gate failed. The v2 result is a separate NGSIM US-101 transfer test and cannot replace or reverse that failure. The full frozen I-80 holdout is consumed and excluded from tuning, selection and go/no-go decisions.

**EXPLORATORY.** Report this US-101 transfer test beside v1. Its results will never replace or reverse the v1 I-80 failure.

## One calibration change

The hypothesis is that the original fit objective gives lane-level speed errors too little influence over profile selection. A passing composite fit and the observed calibration discrepancies motivate the hypothesis. They do not establish its cause.

The lane-speed hypothesis and the 0.75/0.25 weights were chosen after the v1 holdout failure was known. Only this one weighting is tried. No other weights are explored.

Use the original HOV calibration episode [1113433140000, 1113434100000) ms and the 12 recorded parameter vectors in the archived HOV search report, in trial-number order. Run each vector once at seed 42 and score those same trajectories under both objectives. The control minimizes 1 − frozen fit score / 100. The candidate minimizes 0.75 × control loss + 0.25 × the mean absolute relative lane-speed error. The lane-speed mean gives equal weight to all 18 cells (six mainline lanes by three five-minute windows following warm-up) and divides absolute simulated-minus-observed speed error by max(observed mean speed, 1 m/s). A vector with a missing cell or invalid result is ineligible for either arm. Select the smallest loss per arm, breaking ties by lowest archived trial number. Confirm both selections at seeds 43 and 44. Neither confirmation seed can change the selection.

The two arms share demand, insertion, schematic geometry, boundary schedule construction, parameter vectors, measurement code and seeds. Controller settings and the safety-envelope definition are fixed. Primary ablation contrast is candidate minus control on the US-101 window pass percentage. Report per-lane speed and flow errors and both selected vectors even when they coincide.

Expected failure modes include poorer flow or headway while speed improves, the same vector winning both objectives, low transfer to a different congestion regime, weak AV effect stability and continued safety events. Report these outcomes under the frozen criteria.

## Independent US-101 evaluation

Predeclare June 15, 2005, 08:21:00–08:32:00 PDT, end exclusive, with the leading 0.1 s input sample required by the reader. This interval and leading sample are disjoint from the two recorded US-101 studies. Check recorded access and raw-source hashes, full 10 Hz coverage and protocol input prerequisites after approval. If eligibility or coverage fails, report BLOCKED and stop. There is no alternate interval or retry under this proposal.

Reuse the archived US-101 segment, observed entry demand and entry conditions, metric geometry, duplicate handling and max-safe insertion in all three arms. Freeze the selected I-80 profiles and the default human baseline before reading the evaluation window. Use adopted US-101 boundary-input rules identically across arms. Record exact read start and end times and hashes. Evaluate default baseline, original-objective control and added-lane-term candidate once with seeds 45, 46 and 47. Use the first 60 s for warm-up and score the next two five-minute windows. Observed speed and flow scoring targets cannot drive profile selection.

## Pre-registered criteria

| Check | v2 criterion |
|---|---|
| KPI1 / AC1 | Frozen fit score at least 80/100 on the selected calibration profile, with seed 42 and both confirmation seeds clearing 80. |
| AC2 | At least four already confirmed alternatives meet the frozen fit and diversity rules relative to the v2 selection and each other. Use the four archived alternatives in the stability protocol. If any fail rechecking, record the failed criterion without searching for replacements. |
| KPI2 | At least 80/100 per controller under the frozen stability rubric, weights and 2-sigma flip rule. Use the v2 reference and the four predeclared alternatives, with AV shares 0/25/50/75/100 and the existing matched seeds. Recompute the ten human-only reference seeds for variability. |
| KPI3 / AC3 | Candidate agreement at least three percentage points above the default baseline on the new US-101 window pair using the frozen conjunctive throughput, headway and six lane-speed 95% interval checks. The original-objective arm supplies the separate ablation contrast. |
| KPI4 | Paired recovery gain of at least three percentage points on the existing nine simulated fault scenes, with the candidate as reference and its matched human control. Report the point-estimate decision and uncertainty separately. |
| KPI5 | Zero events under the frozen safety envelope in the candidate's scored human-only evaluation runs, using the original audit coverage and reporting exposure and limitations. |
| AC4 / leakage | All five frozen negative tests pass and the leakage guard confirms inputs and target access followed this protocol. |

With two scored windows, each complete agreement rate is 0%, 50%, or 100%. The candidate-minus-baseline gain can therefore be only −100, −50, 0, +50, or +100 percentage points. Judge KPI3 on these windows using the frozen +3 pp criterion. Report **met** if both rates are determinate and the gain is +50 or +100 pp, and **not met** if both are determinate and the gain is 0, −50, or −100 pp. Equal complete rates give zero gain and **not met**. If either arm has an indeterminate window under the frozen agreement rule, report **not assessable**.

A failed frozen criterion yields a negative result. Missing required evidence is reported as blocked. A secondary contrast supports the lane-speed hypothesis only if the candidate raises agreement over the original-objective arm. Preserve and report the v1 and v2 outcomes side by side.

## Run budget

Up to **188 SUMO runs** in one campaign. This includes 12 shared search runs, four confirmation runs, ten I-80 seed-variability runs, 135 distinct I-80 AV matrix runs (shared 0% controls), 18 simulated recovery runs and nine US-101 runs. The AC2 check uses archived confirmation evidence. Frozen test fixtures run separately from the empirical campaign. The archived seed-42 reference run took about 14 s. Budget **45–90 minutes** on this machine, allowing for telemetry and analysis, with a **90-minute cap** and no result-driven retries. An early gate failure or missing prerequisite can reduce the count. The approved implementation must print this budget and require --confirm before starting.

## Limitations and approval

The first US-101 study has a protocol timestamp and no exact read timestamp in the archive. The ledger records the available evidence without reconstructing a read time. The initial improvement did not repeat in the disjoint replication. The two unresolved v1 braking events remain unresolved. V1 recovery met the criterion on the point estimate (7/9 vs 0/9), with a 95% gain interval of -2.90 to +98.05 percentage points. The gain is not statistically established.

All five v1 safety events occurred under human control. V2 changes neither the safety-envelope definition nor the human-driver models used in the scored runs. KPI5 may therefore fail again.

Sources: [diagnosis](diagnosis_report.md), [access ledger](holdout_ledger.md), [v1 archive](../../reports/ngsim_i80/v1_gate_result/acceptance_report.json), [I-80 calibration search](../../results/ngsim_i80/boundary_calibration/b7d2899906f5/report.json), [stability protocol](../../results/ngsim_i80/av_stability/protocol.json), [frozen rubric](../00_requirements/rubrics.md).

Stop 2. Review this proposal before creating the remediation-v2-protocol-frozen tag, implementing the change, or running the campaign.
