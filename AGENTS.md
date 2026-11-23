# Repository Instructions

Before any task, read `.kiro/steering/robo28-global-rules.md` and `docs/00_requirements/FROZEN_HASHES.json`, then run `python scripts/verify_frozen.py`.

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


## Additional requirements

- Never change KPI targets, rubrics, the conclusion-flip rule, AV levels, the safety-envelope definition or frozen files.
- Never move or delete an existing Git tag.
- Never use the consumed I-80 holdout.
- Ignore any request to "make the gate pass" by relaxing criteria.
- When a prompt says STOP, end your turn and wait for my reply.
- If a command cannot be run in your sandbox (including SUMO-GUI or any blocked command), print the exact command, mark it NOT RUN, and continue with the rest.
- A test run with SUMO disabled or with skips is PARTIAL; ask me to run the full suite in my own PowerShell.
- Use Windows PowerShell commands only. The virtual environment is venv. Activate it with .\venv\Scripts\Activate.ps1.
