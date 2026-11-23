# ROBO-28 independent review packet

## Scope and findings

Review the I‑80 calibration and held-out validation, the separate
US‑101 transfer study, and the five scripted negative tests. The
synthetic AV matrix and fault-injection runs provide software evidence.

| Evidence | Observed outcome |
| --- | --- |
| I‑80 training fit, three seeds | 84.88/100 against an 80/100 target |
| I‑80 empirical alternative calibrations | Four distinct alternatives passed, with three-seed fits of 83.44–85.08/100 |
| I‑80 independent agreement | Baseline 0/2 and calibrated 0/2, a gain of 0 percentage points against a +3 target |
| US‑101 independent segment transfer | Baseline 0/2 and transferred model 2/2 |
| I‑80 safety envelope | At least five violations in the original calibrated runs against the zero-violation target |
| I‑80 AV conclusion stability | CACC 70.33/100 and TraCI ACC 68.62/100, both below the 80/100 target |
| I‑80 fault recovery | 7/9 recoveries with the 25% AV setup and 0/9 with the human-driver baseline |
| Negative tests | NT1–NT5 passed |
| Leakage checks | Instrumented readers rejected forbidden accesses, and the archived access audit passed |

## Reproduce and review

1. Run `python scripts/verify_frozen.py` and record the result.
2. Run `python -m pytest tests/negative -q -rs` and compare the outcomes
   with the acceptance report. NT5 requires SUMO.
3. Run `python -m src.cli.main evaluation acceptance --dataset ngsim_i80`.
   The recorded I‑80 decision is FAIL, so the expected exit code is 2.
4. Inspect the parameter closure, original holdout access log, and each
   window's simulated values and observed intervals. Check that the
   US‑101 result is limited to a separate bounded segment and episode.
5. Record the findings and outstanding evidence in the blank sign-off
   form.

- [I‑80 acceptance and evidence index](../ngsim_i80/acceptance_report.md)
- [I‑80 empirical calibration alternatives](../../results/ngsim_i80/empirical_alternatives/report.json)
- [I‑80 simulation safety audit](../../results/ngsim_i80/safety_audit.json)
- [I‑80 AV stability and recovery methods](../../docs/av/ngsim_i80_stability_recovery.md)
- [US‑101 protocol and results](../../docs/datasets/ngsim_us101.md)
- [Limitations and residual risks](limitations.md)
- [Reviewer sign-off form](sign_off.md)
