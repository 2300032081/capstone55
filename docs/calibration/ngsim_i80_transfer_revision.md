# NGSIM I-80 congestion transfer revision

The original independent held-out result remains a **KPI3 failure**.
The entry-conditioned revision achieved **50% agreement** on a
recheck of those two previously examined windows, up from **0%** for
the original default baseline. The numeric gain cleared the frozen
**+3 percentage-point** target. The recheck measures the repair on the
known failure cases. Fresh independent agreement remains unverified.

## Model change

The first model replayed a fixed speed schedule from the 4 p.m.
calibration period. The revision applies contemporaneous NGSIM entry
conditions. It uses speeds observed in the first 50 m to set a lane
speed condition for each one-minute interval. Scored interior speeds,
station flow, and passage headway use their original definitions.
Sparse entry intervals use the quantile for the same lane over the
available episode. No interior observations enter the boundary rule.

Candidate quantiles 0.50, 0.65, and 0.80 were ranked by the unchanged
fit rubric across two 15-minute episodes from the frozen calibration
partition. The 0.65 quantile ranked first with fits **86.83/100** and
**84.45/100**. The model kept the selected car-following parameters
and HOV representation. The saved revision parameters preceded the
new access to the validation partition.

## Recheck result

The recheck used the original held-out demand, the original baseline,
and the same three matched seeds. The adaptive model's boundary inputs
came from observations in the entry zone. The comparison used the
previously archived interior measurements and confidence intervals.

| Validation window | Outcome | Main evidence |
| ---: | --- | --- |
| 1 | Pass | All eight required metrics agreed. Lane 2 mean speed fell from the earlier 9.33 m/s prediction to 4.80 m/s, within the observed 1.48–5.81 m/s interval. |
| 2 | Fail | Lane 4 mean speed was 3.58 m/s, above the observed interval's 3.43 m/s upper bound. Headway and lane 1 and 6 speed intervals remained unavailable. |

The raw trajectories, processed trajectories, split manifest, and
frozen scoring files matched their previously recorded hashes. The
recheck report records the missing intervals and the measured miss.
The observed sample provides two test windows on one corridor.

## Safe-insertion comparison

In the first revision, delayed insertion occasionally caused SUMO to
increase an individual speed factor to honor a numeric departure speed.
The separate safe-insertion variant uses SUMO's maximum safe speed at
the actual insertion time. It retains the observed departure schedule
and uses the same entry-zone conditions. Its best training quantile
was also 0.65, with fits of 86.37/100 and 82.52/100.

The variant passed window 1 and met every measurable interval in
window 2. Lane 4 mean speed was 3.28 m/s, within the observed
1.22–3.43 m/s interval. The three unavailable intervals make its
complete window 2 and aggregate KPI3 status indeterminate. The
acceptance threshold and all missing interval values are preserved.
All 294 automated tests passed.

## Independent validation coverage check

The USDOT trajectory catalog returned 4,566,387 I-80 rows and the same
first and last timestamps as the local extract. The local source,
processed trajectories, split, and frozen scoring manifest hashes
matched their recorded values.

The FHWA study inventory and the separate USDOT video archive both
document the same three 15-minute periods from April 13, 2005. The raw
and processed views from seven cameras cover those same periods, so
they add no independent recording period. The trajectory catalog's
I-80 attachments list video, metadata, and an aerial image.

The original evaluation used 1,138,262 of the frozen holdout's
1,141,702 rows. The remaining 3,440 rows contain 515 consecutive 10 Hz
timestamps, covering 51.5 seconds after the previously examined data.
The scoring protocol uses five-minute windows with a 60-second
warm-up. The remainder cannot supply even one fresh scoring window.

All three missing observed intervals in window 2 originate in its
last one-minute block. That block has no qualifying headway estimate
or interior speed samples for lanes 1 and 6. The safe-insertion
recheck therefore establishes agreement of at least 50% on the known
windows, even if window 2 were to fail every missing metric. The exact
recheck percentage remains indeterminate and independent acceptance
remains open.

- [USDOT NGSIM trajectory catalog](https://data.transportation.gov/Automobiles/Next-Generation-Simulation-NGSIM-Vehicle-Trajector/8ect-6jqj)
- [FHWA I-80 study inventory](https://www.fhwa.dot.gov/publications/research/operations/06137/)
- [USDOT I-80 video archive](https://data.transportation.gov/Automobiles/Next-Generation-Simulation-NGSIM-Program-I-80-Vide/2577-gpny)
- [Calibration-only comparison](../../results/ngsim_i80/transfer_revision/37a99e12354a/calibration_screen.json)
- [Recheck report](../../results/ngsim_i80/transfer_revision/37a99e12354a/recheck_report.json)
- [Safe-insertion recheck](../../results/ngsim_i80/transfer_revision/f46183959c3e/recheck_report.json)
- [Data integrity and access audit](../../results/ngsim_i80/transfer_revision/audit.json)
- [Revision closure](../../results/ngsim_i80/transfer_revision/37a99e12354a/revision_closure.json)
- [Partition access log](../../results/ngsim_i80/transfer_revision/37a99e12354a/observation_access.jsonl)
- [Original independent validation](ngsim_i80_heldout_validation.md)
- [SUMO insertion-speed rules](https://sumo.dlr.de/docs/Definition_of_Vehicles,_Vehicle_Types,_and_Routes.html#departspeed)
