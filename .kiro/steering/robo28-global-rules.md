# ROBO-28 Global Rules

**These rules apply to all phases of the ROBO-28 project.**

- Never invent dataset contents, measurements, simulation metrics, citations, test results, screenshots or calibration outcomes.

- Never claim a simulation ran without execution evidence (log + output files).

- Skipped, blocked or not-run tests are never PASS; report PASSED / FAILED / BLOCKED / NOT RUN separately.

- Never treat missing metrics as zero.

- Held-out validation data must never influence calibration.

- Never silently switch datasets; never present synthetic results as empirical evidence.

- Never change KPI targets, rubrics, the conclusion-flip rule or AV levels (0/25/50/75/100) after seeing results.

- Never edit a failing test merely to make it pass.

- Real SUMO/TraCI output only; no fabricated simulation output.

- Keep raw data, processed data and results in separate directories; every run records dataset ID, config hash, seed, software versions, timestamps, output paths.

- No expensive calibration or full experiment matrix until smoke and end-to-end gates pass.

- If a command cannot be executed, print the exact command and mark NOT RUN.

- Stop and report when a critical acceptance criterion fails.
