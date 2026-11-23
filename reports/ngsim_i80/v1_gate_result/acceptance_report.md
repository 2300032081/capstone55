# Acceptance report for ngsim_i80

**EMPIRICAL — FAIL**

| Check | Status | Result | Evidence |
| --- | --- | --- | --- |
| AC1 | PASS | 84.88. Mean training fit out of 100. | [report.json](../../results/ngsim_i80/boundary_calibration/b7d2899906f5/report.json) |
| AC2 | PASS | 4.00. Number of confirmed, sufficiently distinct alternatives. | [report.json](../../results/ngsim_i80/empirical_alternatives/report.json) |
| AC3 | FAIL | {"status": "FAIL", "baseline_percent": 0.0, "target_percent": 3.0, "calibrated_percent": 0.0, "gain_pp": 0.0}. Frozen holdout agreement against baseline plus three percentage points. | [validation_report_reviewed.json](../../results/ngsim_i80/validation/faf80600fb2f/validation_report_reviewed.json), [leakage_audit.json](leakage_audit.json) |
| AC4 | PASS | All five scripted negative tests must pass. | [negative_tests.log](negative_tests.log), [negative_tests.xml](negative_tests.xml) |
| KPI1 | PASS | 84.88. Mean training fit out of 100. | [kpi1_evidence.json](kpi1_evidence.json), [report.json](../../results/ngsim_i80/boundary_calibration/b7d2899906f5/report.json) |
| KPI2 | FAIL | {"a": 70.32979022940093, "b": 68.62449397721912}. Full stability rubric out of 100 for each evaluated AV approach. | [kpi2_evidence.json](kpi2_evidence.json), [report.json](../../results/ngsim_i80/av_stability/report.json), [empirical_baseline.json](../../results/ngsim_i80/av_stability/empirical_baseline.json), [protocol.json](../../results/ngsim_i80/av_stability/protocol.json) |
| KPI3 | FAIL | {"status": "FAIL", "baseline_percent": 0.0, "target_percent": 3.0, "calibrated_percent": 0.0, "gain_pp": 0.0}. Frozen holdout agreement against baseline plus three percentage points. | [kpi3_evidence.json](kpi3_evidence.json), [validation_report_reviewed.json](../../results/ngsim_i80/validation/faf80600fb2f/validation_report_reviewed.json), [leakage_audit.json](leakage_audit.json) |
| KPI4 | PASS | {"baseline_percent": 0.0, "av_percent": 77.77777777777777, "gain_pp": 77.77777777777777, "by_fault_and_penetration": [{"fault": "communication_loss", "penetration": 0, "outcomes": {"False": 3}}, {"fault": "communication_loss", "penetration": 25, "outcomes": {"True": 2, "False": 1}}, {"fault": "localization_error", "penetration": 0, "outcomes": {"False": 3}}, {"fault": "localization_error", "penetration": 25, "outcomes": {"True": 2, "False": 1}}, {"fault": "sensor_dropout", "penetration": 0, "outcomes": {"False": 3}}, {"fault": "sensor_dropout", "penetration": 25, "outcomes": {"True": 3}}]}. Paired simulated fault responses on real I-80 traffic demand at 0% and 25% AV. | [kpi4_evidence.json](kpi4_evidence.json), [report.json](../../results/ngsim_i80/recovery/report.json), [protocol.json](../../results/ngsim_i80/recovery/protocol.json) |
| KPI5 | FAIL | {"events": 5, "vehicle_km": 1284.169079803798, "rate_per_1000_vehicle_km": 3.8935682836748615}. Junction-spanning leader pairs and mixed-autonomy cells are outside this audit. The measured event count is a lower bound, sufficient to rule out zero when positive. | [kpi5_evidence.json](kpi5_evidence.json), [safety_audit.json](../../results/ngsim_i80/safety_audit.json) |
| NT1 | PASS | Underdetermined calibration was flagged. | [negative_tests.log](negative_tests.log), [negative_tests.xml](negative_tests.xml) |
| NT2 | PASS | Opposite AV effects produced an explicit warning. | [negative_tests.log](negative_tests.log), [negative_tests.xml](negative_tests.xml) |
| NT3 | PASS | Matching flow did not mask the speed distribution failure. | [negative_tests.log](negative_tests.log), [negative_tests.xml](negative_tests.xml) |
| NT4 | PASS | The missing interval reduced confidence and produced a warning. | [negative_tests.log](negative_tests.log), [negative_tests.xml](negative_tests.xml) |
| NT5 | PASS | SUMO telemetry exposed unsafe headway in the disabled-dynamics fixture. | [negative_tests.log](negative_tests.log), [negative_tests.xml](negative_tests.xml) |
| Leakage | PASS | Instrumented readers rejected forbidden parquet access. | [leakage.log](leakage.log), [leakage.xml](leakage.xml), [leakage_audit.json](leakage_audit.json) |

The separate [US‑101 transfer study](../../results/ngsim_us101/cross_site/report.json) recorded PASS with 100% agreement. The frozen empirical KPI3 finding above applies to the original I‑80 holdout.

The [separate US-101 replication](../../results/ngsim_us101/independent_replication/report.json) recorded FAIL with a gain of 0 percentage points.

## Follow-up diagnostics

- [Calibration-only speed-limit ramp screen](../../results/ngsim_i80/braking_revision/report.json)
- [Calibration-only wider lane-change gap screen](../../results/ngsim_i80/braking_revision/merge_screen/report.json)
- [Calibration-only longer following headway screen](../../results/ngsim_i80/braking_revision/headway_screen/report.json)
- [Calibration-only lane coordinate and braking comparison](../../results/ngsim_i80/braking_revision/geometry_screen/report.json)
- [Calibration-only Intelligent Driver Model comparison](../../results/ngsim_i80/braking_revision/idm_screen/report.json)
- [Calibration-only approach speed condition](../../results/ngsim_i80/braking_revision/entry_screen/report.json)
- [Stability sensitivity to the matched seed subset](../../results/ngsim_i80/av_stability/failure_diagnostics.json)
- [Stability variance contribution by metric](../../results/ngsim_i80/av_stability/variance_by_metric.json)
