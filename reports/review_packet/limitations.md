# Limitations and residual risks

- The frozen I‑80 acceptance run had two five-minute windows on one
  corridor. The model missed observed lane-speed intervals. The later
  safe-insertion model met the available intervals on a recheck, but
  one window still lacked observed headway and speeds in two lanes.
  The untouched remainder within the I‑80 holdout covers 51.5 seconds.
  [I‑80 validation and recheck](../../docs/calibration/ngsim_i80_transfer_revision.md)
- The US‑101 result covers one 11-minute episode on a schematic
  six-lane segment with observed boundary inputs. It evaluates traffic
  agreement at that site. The observations contain no measured AV
  outcomes to verify the projected benefits.
  [US‑101 evidence](../../docs/datasets/ngsim_us101.md)
- The I‑80 AV stability experiment covers the observed calibration
  episode, both simulated controllers, and the five scheduled AV
  levels. Stability scores apply to that traffic and those calibrations.
  [Empirical AV experiment](../../docs/av/ngsim_i80_stability_recovery.md)
- The fault-recovery comparison covers nine matched scenes at 0% and
  25% AV. It uses simulated sensor, heartbeat, and localization
  failures. Two AV runs violated the following-distance criterion.
  [Fault-recovery report](../../results/ngsim_i80/recovery/report.json)
- Archived 0% AV simulations of real I‑80 demand contain safety
  violations. The original calibrated runs recorded at least five
  events, and the safe-insertion recheck recorded at least fifteen.
  The audit covers same-lane leaders and logged collisions. A full
  safety rate requires data from the mixed-autonomy scenarios.
  [Safety trace audit](../../results/ngsim_i80/safety_audit.json)
