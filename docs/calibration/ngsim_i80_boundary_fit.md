# NGSIM I-80 confirmed calibration fit

The selected boundary-conditioned SUMO model passed the frozen fit cutoff
of 80/100 on all three seeds. Its mean fit was **84.88/100**.

| Seed | Role | Frozen rubric fit |
| ---: | --- | ---: |
| 42 | Search | 84.54 |
| 43 | Confirmation | 85.30 |
| 44 | Confirmation | 84.81 |

The first schematic pilot represented the corridor with a free
downstream exit. The follow-up used NGSIM speeds beyond 500 m to
estimate an external downstream traffic condition, separate from the
interior measurements used for scoring. The empirical boundary speed
percentiles were applied as scenario speed conditions for each lane
at 60-second intervals. The observed departure schedule, initial lane,
and position were preserved. In the simulation inputs, insertion speed
was capped at the modeled lane limit.

The HOV variant represented the documented leftmost HOV lane. Vehicles
observed in that lane on entry were used as a proxy for HOV eligibility.
Occupancy is absent from the trajectory input, so this approximation
does not establish who was legally eligible.

The unrestricted boundary campaign finished with a best fit of
79.33/100. The HOV campaign evaluated 12 profiles within the existing
vehicle-parameter bounds and retained the highest frozen rubric score.
That profile used desired time headway `tau = 1.30 s`, driver
imperfection `sigma = 0.50`, `minGap = 2.00 m`, `lcSpeedGain = 1.25`,
and `lcCooperative = 1.00`, with the observed 85th-percentile boundary
speed profile.

The raw trajectories, processed trajectories, and split manifest
matched their previously recorded SHA-256 hashes. The frozen-definition
verifier also passed. Both confirmation seeds used the same
calibration observations and selected settings. This result verifies
fit and repeatability on the NGSIM calibration window. Performance on
other recordings and empirical AV effects remain unverified.

The subsequent [held-out validation](ngsim_i80_heldout_validation.md)
failed the independent data agreement KPI. The calibration-window fit
and held-out result are recorded separately.

## View the selected settings

```powershell
$latest = Get-Content results/ngsim_i80/boundary_calibration/latest_hov.json -Raw | ConvertFrom-Json
.\venv\Scripts\python.exe -m src.calibration.ngsim_boundary --view $latest.report --duration 90
```

- [Confirmed HOV fit report](../../results/ngsim_i80/boundary_calibration/b7d2899906f5/report.json)
- [Unrestricted boundary comparison](../../results/ngsim_i80/boundary_calibration/9fe236a568e2/report.json)
- [Source and fit audit](../../results/ngsim_i80/boundary_calibration/audit.json)
- [GUI preview live readings](../../results/ngsim_i80/boundary_calibration/b7d2899906f5/trial_03/preview_1f7f039c/inspector.csv)
- [FHWA I-80 site and lane definitions](https://ops.fhwa.dot.gov/publications/fhwahop08054/sect7.htm)
- [SUMO variable speed signs](https://sumo.dlr.de/docs/Simulation/Variable_Speed_Signs.html)
