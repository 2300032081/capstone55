# ROBO-28 CLI Command Reference

## Overview

The ROBO-28 CLI provides a unified interface for all project tasks: dataset preparation, SUMO simulation, calibration, experiments, evaluation, and full pipeline execution.

## Entry Point

```bash
python -m src.cli.main [command] [subcommand] [options]
```

## Command Status Table

| Command Group | Subcommand | Status | Implementation Phase | Description |
|---------------|------------|--------|---------------------|-------------|
| `datasets` | `list` | IMPLEMENTED | Phase 2 | List registered datasets and their status |
| `datasets` | `register` | NOT IMPLEMENTED | Phase 2 | Register a new dataset in the registry |
| `datasets` | `validate` | IMPLEMENTED | Phase 2 | Validate dataset structure and contents |
| `data` | `prepare` | IMPLEMENTED | Phase 2 | Prepare dataset inputs |
| `simulation` | `run` | IMPLEMENTED | Phase 3 | Execute a single SUMO simulation |
| `simulation` | `batch` | NOT IMPLEMENTED | Phase 4 | Execute multiple simulations in batch |
| `calibration` | `run` | IMPLEMENTED | Phase 3 | Execute a calibration run |
| `calibration` | `list`, `show` | IMPLEMENTED | Phase 3 | Read calibration results |
| `experiments` | `generate` | NOT IMPLEMENTED | Phase 4 | Generate experiment configuration matrix |
| `experiments` | `run` | IMPLEMENTED | Phase 4 | Execute the synthetic experiment matrix |
| `evaluation` | `acceptance` | IMPLEMENTED | Prompt 15 | Evaluate recorded evidence and write acceptance reports |
| `pipeline` | `full` | NOT IMPLEMENTED | Phase 5 | Run end-to-end pipeline for a scenario |
| `pipeline` | `run` | IMPLEMENTED | Prompt 14 | Execute or resume a dataset pipeline |
| `pipeline` | `status` | IMPLEMENTED | Prompt 14 | Read the saved stage checkpoint |

## Command Group Details

### datasets

Manage dataset registration, validation, and preparation for SUMO.

- **list**: Display all registered datasets with status (REGISTERED, PREPARED, VALIDATED)
- **register**: Add a new dataset to `configs/datasets/registry.yaml`
- **validate**: Check dataset integrity (file existence, format, required columns)
- **data prepare**: Prepare the configured dataset's inputs

### simulation

Execute SUMO simulations with TraCI control.

- **run**: Single simulation with specified config, dataset, scenario, seed
- **batch**: Multiple simulations from experiment configuration

### calibration

Run calibration procedures O1 (network/demand) and O2 (AV behavior).

- **run**: Execute calibration with Optuna, record best parameters
- **list**, **show**: Display saved calibration progress, objective values and trial history

### experiments

Generate and execute experimental design (AV levels × datasets).

- **generate**: Create experiment matrix YAML from template
- **run**: Execute all experiments, save outputs and manifests

### evaluation

Compute KPIs and generate reports from simulation outputs.

- **acceptance**: Compute the available KPIs and write the Markdown and JSON acceptance reports

### pipeline

End-to-end execution and monitoring.

- **full**: Run complete pipeline for a scenario (prepare → calibrate → experiment → evaluate)
- **status**: Query pipeline state from manifests

## Exit Codes

- **0**: Success
- **1**: Runtime error (simulation failed, calibration failed, etc.)
- **2**: Command not implemented or invalid configuration

## Future Extensions

- `--dry-run` flag for all commands
- `--resume` flag for interrupted batch/pipeline runs
- `--report-format` choice (markdown, html, json)
- Progress bars for long-running operations

## Notes

- All commands check SUMO_HOME environment variable and raise SumoNotFoundError if not set
- All simulation and calibration commands write RunManifest to results/manifests/
- All commands use structured logging to logs/robo28.log
- Configuration hashes are computed and stored with every run for reproducibility

## Prompt 15 acceptance

```powershell
.\venv\Scripts\python.exe -m src.cli.main evaluation acceptance --dataset ngsim_i80
```

The command checks the frozen definitions, executes the leakage and
negative tests, then writes Markdown, JSON, and evidence files to
`reports/<dataset>/`. Exit code 2 means an acceptance finding failed,
was blocked, or was never run. `sumo_example` is a synthetic harness
check. The separate US‑101 transfer study is included as supporting
evidence in the I‑80 report.
