# Prompt 6 Baseline Verification

The baseline is a **SYNTHETIC** 0% AV scenario for pipeline verification.
NGSIM I-80 and PeMS remain blocked by missing empirical inputs and SUMO assets.

## Original failure

A replay of the original assets from commit `69e12c0`, with seed 1, reproduced
the degenerate baseline. After warm-up, minimum, median, and maximum travel
time were all 24 s, time loss was always 0 s, and trip-average speed was
always 16.458 m/s. Each of the three metrics had one unique value. The peak
vehicle count was four. Both the minimum and mean lane-midpoint headway
were 12 s. At that spacing the vehicles stayed near free-flow speed, so
there was little opportunity for car-following parameters to affect results.

## Repaired scenario and measurement

The regenerated assets match the checked-in lane layout, route parameters
and SUMO time settings. Dataset configuration defines a two-lane approach,
a one-lane bottleneck, a two-lane departure, demand of 2,125 vehicles per
hour and Krauss driver imperfection of 0.5. SUMO's seed controls departure
lane, speed and position and driver variation. The runner stops at 3,600 s,
and metrics exclude the first 300 s. In the seed-1 replay, at least one
vehicle on the approach was below 0.1 m/s at all 3,300 measurement steps,
with a peak of 76 such vehicles. Manual SUMO-GUI inspection was not run.

- Speed variance uses all vehicle-step speed samples in the measurement
  window and the population variance formula.
- Density is the mean per-step vehicle count on external lanes divided
  by their total lane length in kilometers.
- Headway is the time between consecutive passages at the same external
  lane midpoint. Passage times are interpolated between consecutive samples
  when a vehicle stays on the same lane. Lane changes at a midpoint can
  leave a passage unobserved.
- Collision counts come from SUMO's collision XML. An emergency braking event
  is a vehicle-step with deceleration above 6 m/s², computed from consecutive
  speed samples divided by the elapsed time.

## Same-seed tau check

All runs used seed 42 and the same network and demand. The runner wrote a
separate route file in each run folder with the tested passenger-car tau.

| Tau (s) | Throughput (veh/h) | Mean speed (m/s) | Speed variance ((m/s)²) | Mean travel time (s) | Collisions |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.8 | 2126.18 | 11.905 | 17.504 | 58.54 | 179 |
| 1.2 | 1215.27 | 2.134 | 25.302 | 130.38 | 0 |
| 1.8 | 1096.36 | 1.903 | 23.239 | 113.72 | 0 |

SUMO warned that 0.8 s is below the 1 s simulation step. It reported
collision teleports at that setting. The two collision-free runs also differed
across all four metrics. These are synthetic sensitivity checks.

## Reproduction

```powershell
.\venv\Scripts\python.exe -m src.cli.main simulation run --dataset sumo_example --scenario baseline --seed 1
.\venv\Scripts\python.exe -m scripts.sensitivity_check
.\venv\Scripts\python.exe -m src.cli.main evaluation baseline-variability --dataset sumo_example --n-seeds 10
.\venv\Scripts\python.exe -m pytest tests -q -rs
.\venv\Scripts\python.exe scripts\verify_frozen.py
```

Both `venv` and `.venv` exist and are Git-ignored. The checks used `venv`.

## Ten-seed study and approved freeze

All ten seeds completed on their first attempt. The full-duration smoke run estimated 5.04 s per simulation. The measured mean was 5.46 s.
The machine-readable study is in `results/sumo_example/baseline_variability.json`.

| Seed | Throughput (veh/h) | Mean travel time (s) | Mean speed (m/s) | Speed variance ((m/s)²) |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 1279.636 | 141.898 | 2.274 | 26.561 |
| 2 | 1251.273 | 141.744 | 2.179 | 25.681 |
| 3 | 1306.909 | 120.822 | 2.380 | 27.500 |
| 4 | 1270.909 | 150.596 | 2.306 | 26.792 |
| 5 | 1296.000 | 139.868 | 2.384 | 27.412 |
| 6 | 1277.455 | 137.779 | 2.290 | 26.625 |
| 7 | 1261.091 | 144.513 | 2.247 | 26.409 |
| 8 | 1278.545 | 147.770 | 2.355 | 27.183 |
| 9 | 1289.455 | 134.767 | 2.325 | 26.892 |
| 10 | 1299.273 | 130.205 | 2.360 | 27.265 |

The frozen rubric requires a sign change and a change greater than two
times the sample standard deviation across baseline seeds. The approved
thresholds below use the measured standard deviations without rounding
the machine-readable values.

| Metric | Unit | Sample SD | Approved 2σ threshold |
| --- | --- | ---: | ---: |
| Throughput | veh/hour | 17.333291 | 34.666582 |
| Mean Travel Time | seconds | 8.728277 | 17.456553 |
| Mean Speed | m/s | 0.064977 | 0.129954 |
| Speed Std Dev | m/s | 0.053248 | 0.106497 |
| Speed Variance | (m/s)^2 | 0.549655 | 1.099310 |
| Mean Density | veh/lane-km | 0.537272 | 1.074543 |
| Mean Headway | seconds | 0.122428 | 0.244856 |
| Collision Count | events | 0.000000 | 0.000000 |
| Emergency Brake Count | events | 0.000000 | 0.000000 |

The full suite returned 204 passed and four skipped. The skips were three
calibration-engine integration cases and one oracle comparison whose
assertion expected SUMO travel time above 3× the oracle. The observed
comparison was 136.65 s against 47.99 s. The added per-step metric unit
test also passed in a separate run.

The user approved the measured values for the 2σ rule on 2026-11-21. The
[frozen study](baseline_variability.json) is checked by the SHA-256 verifier
and identified by Git tag `baseline-variability-frozen-v1`.
