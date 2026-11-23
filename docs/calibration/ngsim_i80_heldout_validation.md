# NGSIM I-80 held-out validation

**Independent data agreement (KPI3) failed.** The calibrated model and
the default baseline both achieved agreement in **0 of 2** five-minute
held-out windows. The observed gain was 0 percentage points against
the frozen requirement of at least 3.

## Protocol and access audit

The confirmed calibration, original baseline, initial vehicle types,
calibration-period downstream speed schedule, frozen metric definitions,
and chronological split were recorded in the calibration closure before
the held-out trajectories were opened. The closure also verified the
calibration access logs. The held-out request returned 1,138,262 official
NGSIM observations between absolute timestamps 1113438022600 and
1113438682600 milliseconds, with the end excluded. It contained a
60-second warm-up and two five-minute validation windows.

The baseline ran first, followed by the confirmed calibration. All six
SUMO runs completed using the same held-out entry demand and the same
three matched seeds. The calibrated runs reused the boundary schedule
learned during calibration. Held-out downstream speeds served only as
observations. The same measured entry demand and initial state were
supplied to both profiles.

## Findings and limitations

Throughput fell inside the observed intervals in both windows for both
profiles. The confirmed model substantially reduced the original
baseline's speed error, while still overestimating the observed mean
speed on every lane with sufficient interval evidence. For example,
lane 2 averaged 9.33 m/s in the calibrated simulations in window 1,
against an observed mean of 3.65 m/s and an interval of 1.48–5.81 m/s.

The diagnostic held-out rubric scores were 52.88–55.78/100 for the
calibrated model and 49.38–49.61/100 for the baseline. These are separate
from KPI3 and from the 84.88/100 mean calibration-window fit.

Five one-minute blocks per window provided approximate 95% intervals.
Window 2 lacked enough blocks for headway and mean speed in lanes 1
and 6, which remain missing in the report. Enough measured speed misses
exist to rule out joint agreement in both windows. The result covers
two windows and the modeled I-80 corridor. An empirical safety or
AV-benefit claim would require separate evidence.

Some warm-up vehicle insertions landed at the SUMO lane end after an
initial position exceeded the modeled lane length. Those messages are
preserved in the run logs. The validation was evaluated with the frozen
calibration settings and the documented schematic geometry.

```powershell
.\venv\Scripts\python.exe -m src.cli.main evaluation validate --dataset ngsim_i80 --calibration best
```

- [Reviewed validation and KPI3 report](../../results/ngsim_i80/validation/faf80600fb2f/validation_report_reviewed.json)
- [Calibration closure](../../results/ngsim_i80/validation/calibration_closure.json)
- [Logged held-out access](../../results/ngsim_i80/validation/heldout_access.jsonl)
- [Calibration-window fit](ngsim_i80_boundary_fit.md)
