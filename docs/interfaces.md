# Experiment pipeline interfaces

```powershell
.\venv\Scripts\python.exe run_experiment.py --dataset sumo_example --dry-run
.\venv\Scripts\python.exe run_experiment.py --dataset sumo_example
.\venv\Scripts\python.exe run_experiment.py --dataset sumo_example --resume
.\venv\Scripts\python.exe -m src.cli.main pipeline status --dataset sumo_example
```

The wrapper calls `pipeline run`. The default plan is
`configs/experiments/pipeline_<dataset>.yaml`. Pass `--config` to select
another plan. Dry runs print the stage order and a conservative resource
estimate. Use `--confirm` when that estimate exceeds the plan's budget.

## Stage contracts

| Stage | Inputs | Outputs |
| --- | --- | --- |
| Validate | Dataset configuration, source files, frozen definitions | Readiness status and prerequisites |
| Prepare | Synthetic metadata or empirical raw data | Copied synthetic metadata or prepared adapter output |
| Validate assets | SUMO route, network and configuration files | Asset check results, including a SUMO load check |
| Baseline | Dataset, simulation seed and horizon | Native SUMO outputs, baseline metrics and run manifest |
| Sensitivity | Dataset assets, bounds, mapping and frozen baseline variability | Verified matching gate report, optionally refreshed by plan |
| Calibration | Passed sensitivity gate, study starts, budget and seed | SQLite study, fit and convergence report, trial run manifests |
| Alternatives | Same calibration reference, approved selection rule, separate study seeds | Accepted and rejected profiles with fit and distance evidence |
| AV matrix | Accepted profiles, AV settings, seeds and penetration levels | Cell checkpoints, simulation outputs, metric table |
| Evaluation | Saved cells and matched 0% runs, frozen variability | Paired AV benefits and flip report where the horizon matches |
| Report | Completed stage records and manifest links | Pipeline status and run manifest chain |

Stage records live in `results/<dataset>/pipeline/state.json`. Each record
includes the cache key, input and output hashes, attempts and duration.
The cache key incorporates the dataset files, YAML plan, Python and SUMO
versions, source code, frozen scientific inputs and upstream artifacts.
Resume reuses a stage only after validating all of its recorded output
hashes. The event log records reuse, invalidation, faults, retry attempts
and final status. A fresh run creates a separate work directory.

A blocked prerequisite blocks its dependents. Independent stages can
continue when the plan explicitly allows it. The report still records
blocked outcomes. An optimizer budget or fit failure marks the run
`DEGRADED`, and the later stages can use their own independently
verified evidence. The published report retains that degraded status.
SUMO errors in the baseline stage use configurable bounded retries
with backoff. Matrix cells also preserve their own retry results.

## Recovery demonstrations

The fault option stores demonstrations under
`results/sumo_example/pipeline/faults/<fault>/`.

```powershell
$plan = 'configs/experiments/pipeline_recovery_sumo_example.yaml'
.\venv\Scripts\python.exe run_experiment.py --dataset sumo_example --config $plan --fault kill_sumo
.\venv\Scripts\python.exe run_experiment.py --dataset sumo_example --config $plan --fault non_convergence
.\venv\Scripts\python.exe run_experiment.py --dataset sumo_example --config $plan --fault corrupt_output
.\venv\Scripts\python.exe run_experiment.py --dataset sumo_example --config $plan --fault corrupt_output --resume
```

The crash hook stops the SUMO child owned by that baseline run after
three simulated seconds. The optimizer hook marks the calibration stage
degraded and preserves the measured trial evidence. The corruption hook
changes the pipeline's own preparation checkpoint after writing it and
interrupts the run. Resume verifies the stored hashes before reuse and
rebuilds the invalid artifacts.
