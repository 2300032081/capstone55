# NGSIM US-101 cross-site validation

The official USDOT download contains **4,802,933** published trajectory
rows from US‑101 southbound in Los Angeles on June 15, 2005. The raw CSV
preserves the published values and repeated rows. Its source record
contains the row count, timestamp range, and SHA-256.

```powershell
.\venv\Scripts\python.exe scripts/download_ngsim_i80.py --dataset ngsim_us101
.\venv\Scripts\python.exe -m src.evaluation.ngsim_us101
```

The transfer test uses 08:08–08:19 PDT from the official middle period.
It transfers the archived I‑80 baseline and safe-insertion model,
including the calibration-only 0.65 entry-speed quantile, without
training on US‑101. A separate protocol fixes the site geometry, two
five-minute scoring windows, and three matched seeds before observed
metrics are calculated.

The SUMO representation is a flat six-lane segment from 250 to 500 m,
between the ramps. Both groups start with the same measured initial
traffic and receive the same measured entries at 250 m. Both use
SUMO's maximum safe insertion speed and the archived I‑80 vehicle types.
The transferred model also uses the measured entry speeds within 50 m
of the entry plane. Scoring uses interior lane speeds from 300 to 490 m
and flow and headway at the 350 m station. The original agreement
metrics, confidence interval calculation, and improvement target are
reused. The comparison covers this bounded segment and this episode.
It leaves the original I‑80 result intact.

## Cross-site result

**Pass.** Across three matched seeds per model, the baseline agreed in
zero of two scoring windows and the transferred model agreed in both.
The gain was **100 percentage points** against the **+3** target. The disjoint
replication gain was **0 percentage points**. Each original transfer window met all eight requirements for the transferred model. All six
SUMO runs completed 6,600 steps.

The episode contained 1,055,488 distinct trajectory rows and scheduled
1,489 vehicles. The derived evaluation counted exact published repeats
once. It skipped 639,642 repeated rows in the selected input, including
the frame immediately preceding the episode. The raw CSV retains every
downloaded row. All eleven focused regression tests passed.

To view the calibrated simulation for seed 45 in SUMO-GUI, run from the
repository root:

```powershell
sumo-gui -c results/ngsim_us101/cross_site/calibrated_45/us101.sumocfg --seed 45
```

## Earlier-episode replication

The replication covers 07:51–08:02 PDT, within the first of the published
recording periods. This episode ends before the original validation begins.
The recorded protocol reuses the same raw USDOT file, pre-frozen I-80
calibrations, segment geometry, scoring and matched seeds.

**Fail.** All six SUMO runs completed and produced valid output. Both the
baseline and transferred model agreed in zero of two windows. The gain
was zero percentage points against the three-point target. The
transferred model matched flow, headway and lane 1 speed in both windows.
Simulated mean speeds in lanes 2–6 fell below the observed confidence
intervals in both windows. The episode contained 819,422 observed rows
and scheduled 1,684 vehicles.

```powershell
.\venv\Scripts\python.exe -m src.evaluation.ngsim_us101 --replicate
```

The earlier-episode result is supplemental evidence for the same transfer
model. The Prompt 15 I-80 acceptance ledger still applies to the
original I-80 holdout.

- [Replication report](../../results/ngsim_us101/independent_replication/report.json)
- [Replication protocol](../../results/ngsim_us101/independent_replication/protocol.json)
- [Observation access log](../../results/ngsim_us101/independent_replication/observation_access.jsonl)
- [USDOT US-101 recording periods](https://data.transportation.gov/api/views/8ect-6jqj/files/ddb2c29d-2ef4-4b67-94ea-b55169229bd9?download=true&filename=1-+US+101+Metadata+Documentation.pdf)

## Source records

- [Cross-site validation report](../../results/ngsim_us101/cross_site/report.json)
- [USDOT NGSIM trajectory catalog](https://data.transportation.gov/Automobiles/Next-Generation-Simulation-NGSIM-Vehicle-Trajector/8ect-6jqj)
- [FHWA US-101 site description](https://www.fhwa.dot.gov/publications/research/operations/07030/)
- [Raw source provenance](../../datasets/ngsim_us101/raw/ngsim_us101_source.json)
- [Frozen model settings](../../results/ngsim_us101/cross_site/model_freeze.json)
- [Cross-site protocol](../../results/ngsim_us101/cross_site/protocol.json)
