# SUMO-GUI demo

Compare two similarly fitting I-80 calibrations on the same network with seed 42. Profile 3 scored 85.08 and profile 5 scored 84.49. Their lane-change cooperation and speed-gain settings differ. The archived run directories and report IDs use different numbering. [Calibration comparison](../reports/tables/i80_calibrations.md) · [Profile-to-run mapping and network hashes](../results/ngsim_i80/av_stability/protocol.json)

Open each simulation from a separate PowerShell terminal in the repository root. Each command points SUMO-GUI to the archived local network explicitly so it also works from a relocated copy of the project.

```powershell
$profile = 'results/ngsim_i80/empirical_alternatives/trial_2_seed42'
sumo-gui -c "$profile/i80.sumocfg" --net-file "$profile/network.net.xml" --seed 42 --start
```

```powershell
$profile = 'results/ngsim_i80/empirical_alternatives/trial_4_seed42'
sumo-gui -c "$profile/i80.sumocfg" --net-file "$profile/network.net.xml" --seed 42 --start
```

1. Pause at the same simulation time. Use the same zoom on the merge area and compare queue formation and lane choices.
2. Show the profile settings and training scores in the calibration comparison.
3. Show the paired AV-effects figure and the holdout comparison to explain how the project evaluates differences across calibrations and checks against observed traffic.

Both configurations passed a headless SUMO smoke run, and the network files have identical hashes. Demo screenshots and recording have status **NOT RUN**. [AV effects](../reports/figures/i80_av_benefits.pdf) · [Holdout comparison](../reports/figures/i80_observed_simulated.pdf)
