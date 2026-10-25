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
| `datasets` | `list` | NOT IMPLEMENTED | Phase 2 | List registered datasets and their status |
| `datasets` | `register` | NOT IMPLEMENTED | Phase 2 | Register a new dataset in the registry |
| `datasets` | `validate` | NOT IMPLEMENTED | Phase 2 | Validate dataset structure and contents |
| `datasets` | `prepare` | NOT IMPLEMENTED | Phase 2 | Prepare dataset for SUMO (conversion, network build) |
| `simulation` | `run` | NOT IMPLEMENTED | Phase 3 | Execute a single SUMO simulation |
| `simulation` | `batch` | NOT IMPLEMENTED | Phase 4 | Execute multiple simulations in batch |
| `calibration` | `run` | NOT IMPLEMENTED | Phase 3 | Run calibration procedure (O1, O2) |
| `calibration` | `status` | NOT IMPLEMENTED | Phase 3 | Show calibration progress and results |
| `experiments` | `generate` | NOT IMPLEMENTED | Phase 4 | Generate experiment configuration matrix |
| `experiments` | `run` | NOT IMPLEMENTED | Phase 4 | Execute experiment matrix |
| `evaluation` | `compute-kpis` | NOT IMPLEMENTED | Phase 5 | Compute KPIs from simulation outputs |
| `evaluation` | `report` | NOT IMPLEMENTED | Phase 5 | Generate evaluation report |
| `pipeline` | `full` | NOT IMPLEMENTED | Phase 5 | Run end-to-end pipeline for a scenario |
| `pipeline` | `status` | NOT IMPLEMENTED | Phase 5 | Show pipeline execution status |

## Command Group Details

### datasets

Manage dataset registration, validation, and preparation for SUMO.

- **list**: Display all registered datasets with status (REGISTERED, PREPARED, VALIDATED)
- **register**: Add a new dataset to `configs/datasets/registry.yaml`
- **validate**: Check dataset integrity (file existence, format, required columns)
- **prepare**: Convert raw data to SUMO format, build network, generate demand

### simulation

Execute SUMO simulations with TraCI control.

- **run**: Single simulation with specified config, dataset, scenario, seed
- **batch**: Multiple simulations from experiment configuration

### calibration

Run calibration procedures O1 (network/demand) and O2 (AV behavior).

- **run**: Execute calibration with Optuna, record best parameters
- **status**: Display calibration progress, objective values, trial history

### experiments

Generate and execute experimental design (AV levels × datasets).

- **generate**: Create experiment matrix YAML from template
- **run**: Execute all experiments, save outputs and manifests

### evaluation

Compute KPIs and generate reports from simulation outputs.

- **compute-kpis**: Parse SUMO outputs, compute 5 KPIs, apply rubrics
- **report**: Generate markdown/HTML report with pass/fail status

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
