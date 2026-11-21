# Prompt 7 Calibration Verification

Prompt 7 uses the approved held-out split and baseline freeze. The objective
check uses `sumo_example` as a **SYNTHETIC** reference. It compares two actual
SUMO baseline runs with the same configuration and different seeds. Reference
seed 42 and check seed 1 come from the observation mapping.

## Observation mapping and scoring

The synthetic mapping covers all five induction loops. Detector counts and
mean speeds are aligned by detector and complete five-minute window after
warm-up. The bottleneck speed variance comes from per-vehicle-step speeds in
each window. Per-lane speed distributions and lane-midpoint passage headways
come from SUMO vehicle-step output. The lane-change rate uses completed SUMO
lane-change events per measurement second. Windows without a speed
measurement are missing values.

The optimizer losses use flow MAPE, mean-speed normalized RMSE, and
Kolmogorov–Smirnov distance for speed variance and headway distributions.
The multi-metric weights are 0.40, 0.30, 0.20 and 0.10, respectively, as in
the existing objective configuration. Undefined components cannot yield a
perfect fit.

The frozen fit rubric is scored independently using its five component
weights. The flow score uses detector-window MAPE. The speed score averages
per-lane KS scores. The headway score uses passage intervals below five
seconds. Lane changes use relative rate error. Temporal correlation uses the
maximum Pearson correlation across lags −2 through +2 of the aggregate
mapped detector counts. An undefined required component makes the overall
rubric score unavailable. The cutoff remains 80/100.

| Synthetic objective check | Result |
| --- | ---: |
| Flow-only MAPE | 0.163938 |
| Multi-metric loss | 0.112800 |
| Frozen rubric fit | 94.7767 / 100 |

The [objective evidence](../../results/sumo_example/sumo_example_baseline_seed1_20261121_223304_648022/objective_check.json)
identifies both run manifests and their SUMO logs and outputs.

## Independent oracle fixture

SUMO ran a deterministic, one-lane 1 km fixture with homogeneous Krauss cars,
a speed of 15 m/s, a 1 s desired headway, 5 m vehicle length and 2.5 m minimum
gap. Attempted demand was 3,600 vehicles per hour. The oracle predicts
`3600 / (tau + (length + minGap) / speed)`, or **2,400 veh/h/lane**. SUMO
completed 200 trips in the 300-second measurement interval, also
**2,400 veh/h/lane**. Mean departure delay was 62.399 s, confirming the
saturated fixture. The difference was 0% against the 15% tolerance.
[Oracle evidence](../../results/sumo_example/oracle_fixture_20261121_223256_809699/oracle_check.json)

The earlier comparison used free-flow travel time to predict a congested,
multi-lane simulation, outside the free-flow formula's assumptions. The
capacity fixture exercises car-following under the assumptions of the
capacity formula.

## Scope and reproduction

NGSIM I-80 and PeMS are **BLOCKED** for empirical comparison. Both raw
observations and SUMO assets are missing. Empirical training reads use the
calibration partition, and the guard rejects holdout requests before calling
the adapter. The existing plausible bounds and separate unconstrained NT1
bounds remain the inputs. The Optuna trial engine's integration with mapped
observations and rubric evidence belongs to Prompt 8.

The full test suite returned **210 passed, 0 failed, and 3 skipped**. The skips
were the Optuna engine's three integration cases. All four frozen hashes matched.

```powershell
.\venv\Scripts\python.exe scripts\verify_frozen.py
.\venv\Scripts\python.exe -m src.cli.main calibration validate-mapping --dataset sumo_example
.\venv\Scripts\python.exe -m src.cli.main calibration objective-check --dataset sumo_example
.\venv\Scripts\python.exe -m src.cli.main calibration oracle-test --dataset sumo_example
.\venv\Scripts\python.exe -m pytest tests -q -rs
```
