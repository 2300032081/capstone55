# Prompt 9 verification

The synthetic alternatives search exceeded its target of three distinct
standard profiles. The NT1 experiment is blocked at the sensitivity gate.
The approved rules are recorded at tag `diversity-rule-frozen-v1`.

| Study group | Completed trials | Selected profiles | Mean selected fit |
| --- | ---: | ---: | ---: |
| Standard | 9 | 5 | 94.60/100 |
| Hidden-parameter pilot | 6 | 3 | 89.08/100 |
| NT1 | 0 | Unavailable | Unavailable |

The standard profiles scored 95.23, 94.99, 94.55, 94.28, and 93.93.
The smallest pairwise normalized distance was 0.267 against the 0.25
threshold. The largest fit gap was 1.29 points against the 5-point
tolerance. Four standard trials scored below 80. Two pilot trials scored
below 80, and one was too close to a selected pilot profile.

Changing emergency deceleration from 7.5 to 10.5 with other parameters,
demand, and the simulation seed held fixed produced an identical flow
loss of 0.185207 in both runs. The result applies at the two tested points
under those simulation conditions. The report includes pairwise distances,
parameter spreads, and descriptive correlations. Variables that stayed
constant across selected profiles have undefined correlations.

The pilot generated its observations from a hidden synthetic profile.
The best flow-loss candidate scored 91.41/100 and was 0.1524 in normalized
distance from the generating parameters. That met the pilot criterion of
an accepted fit and a distance below 0.25. Other diverse pilot candidates
also fit the same synthetic reference.

The literal unconstrained bounds file permits `sigma=2.0`. SUMO 1.27.1
stopped before the first step with a schema error because the upper valid
value for `sigma` is 1. The NT1 sensitivity report records the failure.
The NT1 flag logic passed tests with constructed profiles. Its value for
the blocked synthetic experiment is unavailable.

All 15 completed trials matched their manifest IDs, seeds, and run-local
vehicle parameters. Each comparison group shared a single reference, and
its access logs contained only synthetic calibration reads. A rerun
reused all saved trials and probe runs. This study provides synthetic
evidence. Real-world fit still requires matching data and network assets.
All 230 tests passed, and the frozen-definition check passed.

## Reproduction from the repository root

```powershell
.\venv\Scripts\python.exe scripts/verify_frozen.py
.\venv\Scripts\python.exe -m src.cli.main calibration alternatives --dataset sumo_example --config configs/calibration/alternatives.yaml --confirm
.\venv\Scripts\python.exe -m src.cli.main evaluation parameter-report --dataset sumo_example
```

The estimate including retries and reference runs was 4.8 minutes and
2.15 GB. The search exits with code 2 while NT1 is blocked and preserves
the completed groups in the report.

- [Saved alternatives and pilot report](../../results/calibration/sumo_example_alternatives.json)
- [NT1 gate evidence](../../results/sumo_example/sensitivity_report_c81097ce31ea6192.json)
- [NT1 failed simulation manifest](../../results/sumo_example/sumo_example_baseline_seed42_20261121_225229_475670/manifest.json)
- [Approvals and thresholds](alternative_rules.md)
