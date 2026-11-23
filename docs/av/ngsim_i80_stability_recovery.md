# NGSIM I-80 AV stability and safe recovery

Both evaluations reuse SUMO inputs from the confirmed I‑80 calibration
window, with real NGSIM entry demand. The AV behavior and fault responses
are simulated. The original I‑80 holdout and its acceptance result are
preserved.

## Conclusion stability

The reference profile and the four distinct alternatives identified in
the calibration-only study use the same network, demand cohort, one-minute
boundary speed schedule, and matched seeds for the AV comparisons. The
matrix covers CACC and TraCI ACC at 0, 25, 50, 75, and 100 percent. One
0% simulation supplies both approach labels for a given profile and seed.

Ten 0% reference seeds measured the empirical variability of throughput,
trip delay, and safety-envelope violation rate before the AV runs began.
The baseline is recorded under this study. Paired differences use the
same profile and seed. The score uses the frozen 40/35/15/10 component
weights, the strict two-standard-deviation flip threshold, and the
80-point acceptance cutoff.

The safety observer samples SUMO motion, in-route leaders, and collision
status every 0.1 seconds after warm-up. Each continuous violation for a
vehicle counts once, and distance is integrated from vehicle speeds.
Trip delay comes from SUMO's `timeLoss` for completed trips.

**KPI2 failed.** All 150 matrix cells completed, using 135 distinct
simulations and shared 0% controls. CACC scored **70.33/100** and TraCI
ACC scored **68.62/100**, against the required 80. The frozen flip rule
flagged zero of 24 comparisons. The variance components scored 35.65
and 35.35 respectively, showing that effect estimates varied across
calibrations relative to seed-to-seed variability.

## Safe recovery

Nine paired scenes use three fault types and three seeds. Each pair
starts with identical human traffic before a shared lead-vehicle
slowdown. The comparison retains native human driving at 0% and enables
the 25% TraCI ACC cohort in the matched run. The test interface injects
range-sensor dropout, loss of a simulated heartbeat, and inconsistent
road localization. The AV controller commands a bounded slowdown after
detecting the affected input. Both arms require actual speed reduction,
continued control, no collision, and the approved TTC and following
distance criteria over ten seconds.

**KPI4 passed for these simulated cases.** The matched human-driver arm
recovered in **0 of 9** cases and the AV fallback recovered in **7 of 9**.
The gain was **77.78 percentage points**, against the +3 target. Each
sensor-dropout case recovered. One communication-loss case and one
localization-error case violated the following-distance criterion.

## Follow-up checks on the failed criteria

Each safety setting used the same two I‑80 training episodes and
three matched seeds. All settings used maximum safe insertion speed.
Lower lane-change assertiveness increases the gaps SUMO requires
for lane changes under its standard model.

| Setting | Training fit by episode | Simulated violation events |
| --- | ---: | ---: |
| Existing one-minute speed steps | 86.03 and 82.62 | 41 |
| Speed-limit changes limited to 1 m/s² | 86.69 and 83.49 | 53 |
| Wider lane-change gaps | 81.98 and 81.56 | 56 |

Both model revisions failed the zero-violation screen and were rejected
before held-out testing. The observed traffic, frozen split, and KPI
thresholds were preserved.

Recomputing conclusion stability for each two-seed subset gave
**66.46–67.43** for CACC and **62.56–65.25** for TraCI ACC. This was a
diagnostic using the recorded baseline. The official scores use all
three seeds. The original I‑80 holdout has only 51.5 unused seconds,
so a new independent I‑80 test needs more eligible observations.

### Longer following headways

Two longer Krauss following headways were evaluated on the same two
calibration episodes, with three seeds per setting and episode. The
matched control was the archived one-minute speed schedule. Longer
desired headways give simulated drivers more following space.

| Desired following headway | Mean fit by episode | Violation events |
| --- | --- | ---: |
| 1.30 s, reference | 86.03 and 82.62 | 41 |
| 1.55 s | 75.30 and 76.46 | 21 |
| 1.80 s | 69.09 and 71.47 | 19 |

Both candidates reduced the measured event count and fell below the
80-point fit threshold in both episodes. They also missed the zero-event
target. Neither qualified for mixed-AV or holdout testing.

The archived stability variance component was weakest for throughput
under CACC and for violation rate under TraCI ACC. This decomposition
uses the existing metric and penetration groups. The official overall
scores remain 70.33 and 68.62, respectively.

- [Following-headway screen](../../results/ngsim_i80/braking_revision/headway_screen/report.json)
- [Variance component by metric](../../results/ngsim_i80/av_stability/variance_by_metric.json)
- [SUMO car-following model reference](https://eclipse.dev/sumo/docs/Car-Following-Models/)

- [Speed-limit ramp screen](../../results/ngsim_i80/braking_revision/report.json)
- [Wider lane-change gap screen](../../results/ngsim_i80/braking_revision/merge_screen/report.json)
- [Stability seed sensitivity](../../results/ngsim_i80/av_stability/failure_diagnostics.json)
- [SUMO lane-change gap parameters](https://eclipse.dev/sumo/docs/Definition_of_Vehicles,_Vehicle_Types,_and_Routes.html#lane-changing_models)

## Reproduce

Use the archived project inputs and SUMO 1.27.1. Run from the repository
root in the project environment.

```powershell
.\venv\Scripts\python.exe -m pip install libsumo==1.27.1 sumo-data==1.27.1 traci==1.27.1 sumolib==1.27.1
.\venv\Scripts\python.exe -m src.evaluation.ngsim_av_stability --workers 8
.\venv\Scripts\python.exe -m src.evaluation.ngsim_recovery --workers 4
.\venv\Scripts\python.exe -m src.cli.main evaluation acceptance --dataset ngsim_i80
```

- [Empirical stability protocol](../../results/ngsim_i80/av_stability/protocol.json)
- [Ten-seed empirical baseline](../../results/ngsim_i80/av_stability/empirical_baseline.json)
- [Completed stability matrix and scores](../../results/ngsim_i80/av_stability/report.json)
- [Recovery protocol](../../results/ngsim_i80/recovery/protocol.json)
- [Matched recovery report and telemetry index](../../results/ngsim_i80/recovery/report.json)
- [SUMO libsumo documentation](https://eclipse.dev/sumo/docs/Libsumo.html)
