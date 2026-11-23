# Prompt 8 Calibration Engine Verification

This verification covers the **SYNTHETIC** SUMO calibration ladder. NGSIM I-80
and PeMS require matching empirical observations and SUMO assets before an
empirical calibration can be verified.

## Sensitivity gate

The sweep held seed 42 and demand fixed. It ran SUMO at the low, midpoint,
and high bound for each of the nine free parameters, leaving the other
vehicle parameters at their baseline settings. A metric responds when its
range across those three runs exceeds the frozen seed-to-seed sample standard
deviation. The sensitivity report records every run, metric range, baseline
noise level, and input fingerprint.

| Parameter | Metrics above seed noise |
| --- | --- |
| tau | Throughput, mean speed, speed variance, mean travel time |
| accel | Throughput, mean speed, speed variance, mean travel time |
| decel | Throughput, speed variance, mean travel time |
| emergencyDecel | None. Non-identifiable in this sweep. |
| minGap | Throughput, mean speed, speed variance, mean travel time |
| sigma | Throughput, mean speed, speed variance, mean travel time |
| lcStrategic | Mean speed |
| lcCooperative | Throughput, mean speed, speed variance, mean travel time |
| lcSpeedGain | Speed variance |

The gate passed with eight responsive parameters and distinct metric
signatures. The non-identifiable result is specific to this one-factor,
fixed-seed sweep. It does not establish identification under other demand,
different parameter combinations, or empirical conditions.

## Engine and reproducibility

Optuna TPE runs sequentially and stores each trial in SQLite. Each trial
applies its parameters to a run-local SUMO route file and derives a simulation
seed from the calibration seed and trial number. The engine validates the
outputs, computes the configured loss against a fixed synthetic reference,
and records the independent five-component rubric score. The study ID
incorporates asset content, bounds, observation mapping, scoring configuration,
software versions, objective, and seed. Raising the trial budget extends the
same study.

One writer holds the study lock. A reopened study recovers a running trial
and preserves completed trials. Two exhausted attempts mark a trial
`FAIL` without a numeric loss. The observation access log records the
synthetic calibration reference. Validation observations are unavailable to
the synthetic engine.

The automated interruption test terminated a separate calibration process
after two completed trials and during the third. The resumed eight-trial
sequence matched the uninterrupted sequence exactly. The failure-injection
test verified two attempts, a persistent `FAIL` state, and a null objective.
The repeatability test reproduced a separate seven-trial sequence. These
tests used a controlled evaluator with the real Optuna and SQLite backend.

## Synthetic smoke ladder results

| Stage | Completed | Failed | Best flow loss | Highest rubric fit |
| --- | ---: | ---: | ---: | ---: |
| 3-trial smoke run | 3 | 0 | 0.711748 | 55.41 / 100 |
| Same study resumed to 20 trials | 20 | 0 | 0.355808 | 62.32 / 100 |

The resumed run evaluated trials 3 through 19 and retained the first three.
All 20 stored parameter sets matched their SUMO route overrides and run
manifests. The reference access log recorded two reads of the same synthetic
calibration reference. The multi-metric scoring path was replayed against
the best flow trial's real outputs and returned 0.395336. No additional
optimization trials were run for that replay.

The best trial was trial 19 under both flow loss and the rubric. There were
**zero** acceptable trials at the frozen 80/100 cutoff. The study establishes
engine operation, while the alternative calibration analysis still needs
acceptable candidates. Earlier proxy-based reports are labeled legacy in
the CLI and are unsuitable as evidence of a rubric pass.

Mean trial runtime was **9.64 seconds**, including scoring. The sensitivity
measurements projected 7.7 seconds per trial before calibration. For a smoke
check, use 3 trials. For the Prompt 8 verification ladder, extend that same
study to 20 trials. The 20-trial storage projection was about 1.16 GB, above
the configured 500 MB threshold. The CLI rejected the run without
`--confirm`.

The full suite passed **213 tests** with zero failures or skips. The
interruption, retry, and repeatability tests also passed in the targeted rerun.
All four frozen hashes verified.

[Sensitivity report](../../results/sumo_example/sensitivity_report.json) ·
[SQLite trial store](../../results/calibration/cal_sumo_example_flow_only_8452b4a0a8e5bf40.db) ·
[Convergence report](../../results/calibration/cal_sumo_example_flow_only_8452b4a0a8e5bf40_report.json) ·
[Trial and access-log audit](../../results/calibration/cal_sumo_example_flow_only_8452b4a0a8e5bf40_verification.json)

## Commands

```powershell
.\venv\Scripts\python.exe scripts\verify_frozen.py
.\venv\Scripts\python.exe -m src.cli.main calibration sensitivity --dataset sumo_example
.\venv\Scripts\python.exe -m src.cli.main calibration run --dataset sumo_example --objective flow_only --seed 1 --budget 3
.\venv\Scripts\python.exe -m src.cli.main calibration run --dataset sumo_example --objective flow_only --seed 1 --budget 20 --confirm
.\venv\Scripts\python.exe -m src.cli.main calibration list
.\venv\Scripts\python.exe -m pytest tests -q -rs
```

## Follow-up against the frozen acceptance threshold

A separate local search started from the documented defaults and used the same
seed-42 synthetic reference and five-component rubric as the 20-trial study.
The default control scored 94.30 on seed 101. Setting only the desired headway
to 0.95 seconds scored 42.82 and produced 416 SUMO collision events at the
one-second simulation step.

Setting the headway to **1.05 seconds** scored **92.88** on the same screening
seed. With those identical parameters, seeds 102, 103 and 104 scored **93.10,
92.94 and 92.52**. All four runs cleared 80 and recorded zero collision events.
All six run-local vehicle definitions and manifest seeds matched the recorded
inputs. These four passing runs count as one non-default calibration. Prompt
9 still requires evidence of distinct alternatives under its diversity rule.

Reproduce with `python -m scripts.confirm_synthetic_fit` from the repository
root using the project environment. The [local search evidence](../../results/calibration/synthetic_local_fit_confirmation.json)
records the reference, each parameter set, seeds, component scores and manifests.
