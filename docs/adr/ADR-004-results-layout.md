# ADR-004: Results Directory Layout and Manifest System

**Date:** 2026-10-25  
**Status:** Accepted  
**Deciders:** ROBO-28 Project Team

## Context

Each simulation run produces multiple outputs:

- SUMO output files (trajectories, emissions, tripinfo, summary)
- Calibration results (best parameters, objective values, trial history)
- KPI values and rubric evaluations
- Plots and visualizations
- Metadata (dataset, config, seed, versions, timestamps)

Requirements:

- Organize outputs by run identity (avoid collisions)
- Enable traceability (link outputs to inputs)
- Support reproducibility (record all parameters and versions)
- Allow querying and filtering (find runs by dataset, AV level, calibration)

## Decision

We will use a **structured directory layout** in `results/` with **JSON manifests** tracking every run.

### Directory Structure

```
results/
├── manifests/
│   ├── run_20261025_143022_ngsim_i80_av0_baseline.json
│   ├── run_20261025_144511_ngsim_i80_av25_cal_o2_001.json
│   └── ...
├── simulation/
│   ├── baseline/
│   │   ├── ngsim_i80_av0_seed1234/
│   │   │   ├── trajectories.xml
│   │   │   ├── emissions.xml
│   │   │   ├── tripinfo.xml
│   │   │   └── summary.xml
│   ├── calibration/
│   │   ├── o1_ngsim_i80_trial_001/
│   │   └── o2_ngsim_i80_trial_015/
│   ├── experiments/
│   │   ├── ngsim_i80_av25_seed1234/
│   │   └── ngsim_i80_av50_seed5678/
├── calibration/
│   ├── o1_ngsim_i80_20261025/
│   │   ├── best_params.json
│   │   ├── objective_history.csv
│   │   └── trials.db (Optuna)
│   ├── o2_ngsim_i80_20261025/
├── evaluation/
│   ├── kpi_results.csv
│   ├── rubric_results.csv
│   └── report_20261025.md
└── plots/
    ├── kpi_comparison.png
    └── calibration_convergence.png
```

### Run Manifest Schema

Every run creates a JSON manifest at `results/manifests/run_<run_id>.json`:

```json
{
  "run_id": "run_20261025_143022_ngsim_i80_av0_baseline",
  "dataset_id": "ngsim_i80",
  "config_hash": "a3f8b9c...",
  "scenario": "baseline",
  "calibration_id": null,
  "seed": 1234,
  "versions": {
    "sumo": "1.15.0",
    "python": "3.11.5",
    "traci": "1.15.0",
    "robo28": "0.1.0"
  },
  "timestamps": {
    "start": "2026-10-25T14:30:22Z",
    "end": "2026-10-25T14:35:18Z"
  },
  "output_paths": {
    "trajectories": "results/simulation/baseline/ngsim_i80_av0_seed1234/trajectories.xml",
    "emissions": "results/simulation/baseline/ngsim_i80_av0_seed1234/emissions.xml",
    "tripinfo": "results/simulation/baseline/ngsim_i80_av0_seed1234/tripinfo.xml",
    "summary": "results/simulation/baseline/ngsim_i80_av0_seed1234/summary.xml"
  },
  "status": "completed"
}
```

### Run ID Generation

Format: `run_<YYYYMMDD>_<HHMMSS>_<dataset_id>_<scenario>[_<detail>]`

Examples:
- `run_20261025_143022_ngsim_i80_av0_baseline`
- `run_20261025_144511_ngsim_i80_av25_cal_o2_001`
- `run_20261025_150033_pems_av50_exp_trial_05`

### Manifest Lifecycle

1. **Created**: At simulation start with status="running"
2. **Updated**: Timestamps and output_paths filled as files are written
3. **Completed**: status set to "completed" or "failed" at end

### Querying Manifests

CLI commands can query manifests:

```bash
# Find all baseline runs for NGSIM I-80
grep -l '"dataset_id": "ngsim_i80"' results/manifests/*.json | grep baseline

# Find all runs with a specific calibration
grep -l '"calibration_id": "cal_o2_001"' results/manifests/*.json
```

Python functions in `src/common/manifest.py`:

- `create_run_manifest(...) -> RunManifest`
- `save_manifest(manifest, path)`
- `load_manifest(path) -> RunManifest`
- `query_manifests(filter_dict) -> List[RunManifest]`

## Alternatives Considered

1. **Flat directory**: Collision risk, hard to organize
2. **Database (SQLite)**: More complex, requires migration scripts
3. **Git-based versioning**: Not designed for binary outputs (SUMO XML files)
4. **DVC**: Overkill for this scale, adds complexity

## Consequences

### Positive

- Clear organization by scenario type (baseline, calibration, experiments)
- Manifests enable traceability and reproducibility
- Easy to query and filter runs
- Human-readable JSON for debugging
- Directory names encode key metadata (dataset, AV level, seed)

### Negative

- Manual management of manifests (no automatic cleanup)
- Large number of files in results/ (may need archiving)
- JSON manifests duplicated with SUMO config files

## Implementation Notes

- Generate run_id with UTC timestamps to avoid collisions
- Write manifest at start with status="running"
- Update manifest at end with status="completed" or "failed"
- Store config_hash to link runs to configuration snapshots
- Record all software versions for reproducibility
- Use structured logging to record manifest creation
- CLI pipeline commands query manifests to resume interrupted runs
