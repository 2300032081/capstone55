# Acceptance report for sumo_example

**SYNTHETIC — BLOCKED**

| Check | Status | Result | Evidence |
| --- | --- | --- | --- |
| AC1 | PASS | 92.86. Mean training fit out of 100. Synthetic pipeline evidence. | [synthetic_local_fit_confirmation.json](../../results/calibration/synthetic_local_fit_confirmation.json) |
| AC2 | BLOCKED | Two alternatives with distinct parameter vectors and multi-seed KPI1 confirmation on the selected dataset are required. |  |
| AC3 | BLOCKED | The synthetic dataset has no empirical holdout. |  |
| AC4 | PASS | All five scripted negative tests must pass. | [negative_tests.log](negative_tests.log), [negative_tests.xml](negative_tests.xml) |
| KPI1 | PASS | 92.86. Mean training fit out of 100. Synthetic pipeline evidence. | [kpi1_evidence.json](kpi1_evidence.json), [synthetic_local_fit_confirmation.json](../../results/calibration/synthetic_local_fit_confirmation.json) |
| KPI2 | BLOCKED | The complete frozen rubric, including the safety rate, is unavailable. | [kpi2_evidence.json](kpi2_evidence.json), [flip_report.json](../../results/sumo_example/explorer/flip_report.json) |
| KPI3 | BLOCKED | The synthetic dataset has no empirical holdout. | [kpi3_evidence.json](kpi3_evidence.json) |
| KPI4 | BLOCKED | Measured 0% and AV fault responses with complete telemetry are required. | [kpi4_evidence.json](kpi4_evidence.json) |
| KPI5 | BLOCKED | Complete collision, TTC, braking, headway and mileage evidence is required. | [kpi5_evidence.json](kpi5_evidence.json) |
| NT1 | PASS | Underdetermined calibration was flagged. | [negative_tests.log](negative_tests.log), [negative_tests.xml](negative_tests.xml) |
| NT2 | PASS | Opposite AV effects produced an explicit warning. | [negative_tests.log](negative_tests.log), [negative_tests.xml](negative_tests.xml) |
| NT3 | PASS | Matching flow did not mask the speed distribution failure. | [negative_tests.log](negative_tests.log), [negative_tests.xml](negative_tests.xml) |
| NT4 | PASS | The missing interval reduced confidence and produced a warning. | [negative_tests.log](negative_tests.log), [negative_tests.xml](negative_tests.xml) |
| NT5 | PASS | SUMO telemetry exposed unsafe headway in the disabled-dynamics fixture. | [negative_tests.log](negative_tests.log), [negative_tests.xml](negative_tests.xml) |
| Leakage | PASS | Instrumented readers rejected forbidden parquet access. | [leakage.log](leakage.log), [leakage.xml](leakage.xml) |
