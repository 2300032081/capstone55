# Prompt 14 pipeline verification

One command completed the ten-stage synthetic pipeline in about 84
seconds of measured stage time. The pipeline baseline calibration
scored 95.23/100, and the alternative search selected three profiles.
The fast plan took the top two profiles through Approach A at all five
penetration levels with two matched seeds. All 20 matrix cells completed.

Evaluation emitted the paired AV benefits and reported insufficient
evidence for a conclusion flip because the 650-second smoke horizon
differs from the frozen one-hour baseline. The earlier one-hour matrix
and its scientific reports provide the full-horizon evidence.

Resume reused all nine stage checkpoints after validating their hashes.
The structured log shows zero new stage executions on resume. The report
was republished from the verified checkpoints. The recovery
demonstrations recorded these outcomes:

| Demonstration | Observed behavior |
| --- | --- |
| SUMO child killed at second 3 | The first attempt failed, and the retry completed |
| Injected optimizer non-convergence | The final report retained the degraded calibration status |
| Corrupted preparation checkpoint | Resume reused the valid predecessor and rebuilt the corrupted output |
| Missing empirical inputs | NGSIM I-80 and PeMS each produced a blocked report |

The crash fault exposed a stale TraCI connection on retry. The runner
now opens and closes a separate labeled connection for each run. The
recovery test exercises an actual SUMO child process.

- [Pipeline report](../../results/sumo_example/pipeline/report.json)
- [Checkpoint and hashes](../../results/sumo_example/pipeline/state.json)
- [Structured telemetry](../../results/sumo_example/pipeline/events.jsonl)
- [Crash recovery report](../../results/sumo_example/pipeline/faults/kill_sumo/report.json)
- [Non-convergence report](../../results/sumo_example/pipeline/faults/non_convergence/report.json)
- [Corruption and resume telemetry](../../results/sumo_example/pipeline/faults/corrupt_output/events.jsonl)
- [Stage contracts and commands](../interfaces.md)
