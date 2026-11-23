# Prompt 12 ablation and Explorer verification

The synthetic calibration ablation completed 18 trials per objective.
Both objectives used the same three optimizer seeds, initial profiles,
evaluation budgets, bounds, and synthetic reference. The six-trial
budget per study includes one TPE proposal after the startup phase. The
resource estimate was printed before execution. It reserved up to
10.1 minutes and 4.54 GB, including retry and reference runs.

Both objectives selected the same five parameter vectors under the
approved 80/100 fit, five-point similarity and 0.25 normalized-distance
rules. All selected vectors were starting points and matched the
profiles already evaluated in the 150-cell matrix. The measured parameter
spread and AV-benefit spread were therefore identical for the two
accepted sets. The result applies to this search budget, these start
profiles, and the synthetic network.

## Conclusion flips

Each effect compares the same calibration, approach, and simulation seed
at a given penetration and at 0%. Positive values mean increased
throughput or travel time saved. The report includes 80 effect estimates
across the five calibrations and their paired 95% t intervals. Each effect
has three matched seeds.

The frozen rule found **no qualifying flip in 16 comparisons** across
approach, penetration, and metric. It requires opposite nonzero signs
and a pairwise effect gap strictly above two frozen baseline standard
deviations. The thresholds are 34.6666 veh/h for throughput and 17.4566 s
for travel time. There were 24 opposite-sign calibration-pair comparisons
for travel time, and their largest gap was 17.08 s. The report preserves
those disagreements and their uncertainty.

The two-metric stability scores were **87.77/100 for CACC** and
**85.61/100 for TraCI ACC**. These use the frozen component formulas and
weights for throughput and travel time, with component inputs averaged
over the relevant comparisons per approach. The full rubric score is
unavailable because the baseline freeze has no safety-envelope violation
rate or corresponding variability threshold.

## Evidence and reproduction

The Explorer CSV and JSON files include the parameter values, fit, flow
against the synthetic reference, paired AV effects, and source manifests.
Both plots are exported as PNG and PDF. The matrix's 14 identical-metric
flags are retained in the output, with their prior matrix audit available.
The case covers one synthetic network and simulated AV behavior.

```powershell
.\venv\Scripts\python.exe -m src.cli.main evaluation ablation --dataset sumo_example --confirm
.\venv\Scripts\python.exe -m src.cli.main evaluation compare --dataset sumo_example
.\venv\Scripts\python.exe -m src.cli.main evaluation flip-report --dataset sumo_example
```

- [Objective ablation evidence](../../results/calibration/sumo_example_ablation.json)
- [Explorer comparison](../../results/sumo_example/explorer/comparison.json)
- [Flip report](../../results/sumo_example/explorer/flip_report.json)
- [AV effects plot](../../results/sumo_example/explorer/av_benefits.pdf)
- [Calibration flow plot](../../results/sumo_example/explorer/calibration_flow.pdf)
