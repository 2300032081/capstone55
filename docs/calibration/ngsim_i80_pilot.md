# NGSIM I-80 engineering calibration pilot

The I-80 schematic SUMO model passed its asset checks and ran three
bounded parameter evaluations using **real NGSIM observations**. The
best fit was **54.98/100**, below the frozen **80/100** cutoff. This is
an engineering pilot. Formal empirical calibration and held-out
validation remain pending.

A separate boundary-conditioned follow-up cleared the fit cutoff on
three seeds without changing the observations or thresholds. See the
[confirmed fit report](ngsim_i80_boundary_fit.md).

## Network, demand, and data

The prototype models a 503 m, six-lane mainline and the Powell Street
ramp. The ramp joins the mainline near 128 m, consistent with the
site documentation. The modeled ramp lane ends at 205 m, using the
observed calibration extent as a guide. Geometry, lane widths, speed
limits, and junctions remain schematic. The model has a free downstream
exit. It does not yet capture downstream demand or congestion beyond
the observed corridor.

The pilot uses the first published 15-minute recording and 60 seconds
of observed warm-up. It requested the corresponding timestamp range
from the processed Parquet data. That range ends before the frozen
held-out cutoff. The source supplied 1,250,770 rows and 2,052 vehicle
arrivals with observed entry time, lane, initial position, speed, and
class. Once inserted, SUMO determines each vehicle's motion.

The objective uses the existing multi-metric weights. The five-component
rubric uses the frozen fit weights and cutoff. Both datasets are sampled
at 10 Hz using the same measurement code. Flow and passage headway are
measured at a station 350 m downstream. Lane speed statistics and
mainline lane changes use the 80–500 m segment. Only three five-minute
windows feed the temporal-correlation component, which limits how much
can be inferred from that score.

## Results

| Trial | Desired headway `tau` | Driver imperfection `sigma` | Fit | Multi-metric loss | Simulated mean speed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Default | 1.00 s | 0.50 | 54.39 | 0.5538 | 24.27 m/s |
| 2 | 0.80 s | 0.35 | 54.14 | 0.5694 | 24.76 m/s |
| 3 | 1.25 s | 0.55 | **54.98** | 0.5494 | 23.80 m/s |

The observed mean on the same lane/window aggregation was **8.66 m/s**.
The best trial reproduced downstream counts more closely than speeds.
Section-by-section samples showed consistently slower real traffic,
including at the downstream boundary. This is consistent with missing
congestion or downstream supply constraints in the schematic model.
Each trial used seed 42 and took 8.1–11.5 seconds, writing about 76–79 MB.

## Run or view

```powershell
.\venv\Scripts\python.exe -m src.calibration.ngsim_pilot --budget 3
.\venv\Scripts\python.exe -m src.calibration.ngsim_pilot --view --duration 90
```

The GUI viewer applies the saved best pilot parameters and displays its
fit result before starting the simulation. Use the SUMO-GUI capture
control for a screenshot. The saved observations and
input hashes are checked before participating in the pilot.
The 90-second native GUI preview completed with the saved parameters and
logged the inspector readings. An earlier automatic screenshot attempt
stalled, so the current preview uses manual capture.

- [FHWA I-80 site and schematic](https://www.fhwa.dot.gov/publications/research/operations/06137/)
- [FHWA merge location and NGSIM field definitions](https://ops.fhwa.dot.gov/publications/fhwahop08054/sect7.htm)
- [Pilot evidence and selected parameters](../../results/ngsim_i80/pilot/report.json)
- [Model asset hashes](../../results/ngsim_i80/pilot/assets.json)
- [Observed and simulated speeds by section](../../results/ngsim_i80/pilot/speed_profile.json)
- [Calibration-partition access log](../../results/ngsim_i80/pilot/observation_access.jsonl)
- [Live GUI preview readings](../../results/ngsim_i80/ngsim_i80_baseline_seed42_20261122_011147_952323/inspector.csv)
