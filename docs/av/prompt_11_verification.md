# Prompt 11 full matrix verification

All **150 synthetic SUMO cells completed**, with zero failed cells. The
matrix includes five standard calibrations, two AV approaches, five
penetration levels, and three matched seeds. The audit verified all 150
cell-to-run links and **900 output hashes**. It also checked the vehicle
assignment counts, the shared demand, and the application of the
calibrated parameters to the run-specific vehicle definitions.

## Identical-metric findings

The matrix flagged 14 cross-calibration pairs within Approach A.

| CACC penetration | Flagged pairs |
| --- | ---: |
| 50% | 3 |
| 75% | 1 |
| 100% | 10 |

The flagged pairs differed in `lcStrategic`, `lcSpeedGain`, or both. The
intended parameter values appeared in both the human and CACC vehicle
types for every applicable cell. Each pair had separate run manifests
and outputs. After removing SUMO's XML configuration comments, the
trajectory data were byte-identical in the 300–3,600 second measurement
window for every flagged pair. Ten pairs showed trajectory differences
before the measurement window. Four pairs had identical trajectories
throughout.

The flags identify measurement-window equivalence for those profiles,
penetrations, and seeds in this scenario. The evidence supports using
the affected pairs as an identifiability diagnostic. They provide no
evidence of a calibration effect in those comparisons. The automated
matrix report retains its `PARTIAL` status and the original flags.

- [Full matrix manifest](../../results/sumo_example/matrix/full/matrix.json)
- [Cell and metric table](../../results/sumo_example/matrix/full/cells.csv)
- [Summary statistics](../../results/sumo_example/matrix/full/summary.json)
- [Pair-by-pair output audit](../../results/sumo_example/matrix/full/audit.json)
