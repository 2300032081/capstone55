# ROBO-28 Architecture Overview

**Document Version:** 1.0  
**Date:** 2026-10-25  
**Status:** Foundation Complete (Prompt 1)

## Purpose

This document describes the high-level architecture of the ROBO-28 traffic simulation system for evaluating autonomous vehicle (AV) impact on traffic flow.

## System Overview

ROBO-28 is a Python-based workflow orchestration system built on top of SUMO (Simulation of Urban MObility). It manages the full lifecycle:

1. **Dataset Preparation**: Convert real-world traffic data (NGSIM, PeMS) to SUMO format
2. **Baseline Simulation**: Establish non-AV traffic metrics
3. **Calibration**: Tune SUMO parameters and AV behaviors
4. **Experimentation**: Run AV scenarios at 0%, 25%, 50%, 75%, 100% penetration
5. **Evaluation**: Compute KPIs, apply rubrics, generate reports

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         User / CLI                               │
│                  python -m src.cli.main                          │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Core Workflow Modules                       │
│                                                                  │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌──────────┐ │
│  │   Data     │  │ Simulation │  │ Calibration│  │Evaluation│ │
│  │ Preparation│→ │  Execution │→ │   (O1/O2)  │→ │  (KPIs)  │ │
│  └────────────┘  └────────────┘  └────────────┘  └──────────┘ │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Common Infrastructure                       │
│                                                                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌─────────────┐    │
│  │  Config  │  │ Logging  │  │  Errors  │  │  Manifest   │    │
│  │ (YAML +  │  │(Rotating)│  │(Exception│  │(RunManifest)│    │
│  │Pydantic) │  │   File   │  │Hierarchy)│  │  Tracking   │    │
│  └──────────┘  └──────────┘  └──────────┘  └─────────────┘    │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                       SUMO / TraCI Layer                         │
│                                                                  │
│  ┌────────────────────────────────────────────────────────┐    │
│  │  SUMO (Traffic Simulator)                              │    │
│  │  - sumolib: network/demand generation                  │    │
│  │  - traci: runtime control (AV behavior injection)      │    │
│  └────────────────────────────────────────────────────────┘    │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Data Storage Layer                          │
│                                                                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐       │
│  │ Datasets │  │  SUMO    │  │ Results  │  │  Reports │       │
│  │  (raw/   │  │(network/ │  │(simulation│ │ (markdown│       │
│  │processed)│  │ routes)  │  │ outputs) │  │   /HTML) │       │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘       │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## Module Responsibilities

### src/data/

**Dataset Preparation**

- `registry.py`: Dataset registry management (list, register, validate)
- `parsers/`: Dataset-specific parsers (NGSIM, PeMS)
- `converters/`: Convert parsed data to SUMO formats (trajectories → routes)
- `validators.py`: Validate dataset completeness and format

**Key Outputs:**
- Parsed trajectories in processed/
- SUMO-compatible route files in sumo/

### src/network/

**SUMO Network Construction**

- `builder.py`: Build SUMO network from OSM/shapefiles or NGSIM data
- `modifiers.py`: Adjust network parameters (speed limits, lane counts)
- `validators.py`: Validate network topology

**Key Outputs:**
- `*.net.xml` SUMO network files

### src/demand/

**Traffic Demand Generation**

- `generators.py`: Generate vehicle demand (routes, trips, flows)
- `calibrators.py`: Calibrate demand to match observed volumes
- `validators.py`: Validate demand completeness

**Key Outputs:**
- `*.rou.xml` SUMO route files
- `*.trips.xml` SUMO trip files

### src/simulation/

**SUMO Simulation Execution**

- `runner.py`: Execute SUMO with TraCI
- `av_controller.py`: Inject AV behaviors via TraCI (setSpeedMode, setTau, etc.)
- `output_collector.py`: Collect and parse SUMO outputs (trajectories, emissions, tripinfo)

**Key Outputs:**
- Simulation outputs in results/simulation/
- RunManifest JSON files

### src/calibration/

**Parameter Optimization**

- `optimizer.py`: Abstract optimizer interface (O1, O2)
- `objectives.py`: Objective functions for O1 (SSE) and O2 (weighted KPIs)
- `constraints.py`: Parameter bounds and constraints

**Key Outputs:**
- Best parameters in results/calibration/
- Trial history (CSV, Optuna DB)

### src/experiments/

**Experiment Matrix Execution**

- `matrix_generator.py`: Generate experiment matrix (dataset × AV level)
- `batch_runner.py`: Execute multiple simulations in batch
- `monitors.py`: Track experiment progress

**Key Outputs:**
- Experiment results in results/experiments/
- Per-run manifests

### src/evaluation/

**KPI Computation and Rubric Application**

- `kpi_calculator.py`: Compute 5 KPIs from SUMO outputs
- `rubric_evaluator.py`: Apply rubrics (PASS/FAIL with 2σ tolerance)
- `report_generator.py`: Generate markdown/HTML reports

**Key Outputs:**
- KPI and rubric CSVs in results/evaluation/
- Evaluation reports in reports/

### src/visualization/

**Plots and Charts**

- `kpi_plots.py`: KPI comparison bar charts
- `calibration_plots.py`: Convergence plots for O1/O2
- `trajectory_plots.py`: Spatiotemporal diagrams

**Key Outputs:**
- PNG/SVG plots in results/plots/

### src/cli/

**Command-Line Interface**

- `main.py`: Argument parsing and command dispatch
- `commands/`: Command implementations (datasets, simulation, calibration, etc.)

**Entry Point:**
```bash
python -m src.cli.main [command] [subcommand] [options]
```

### src/common/

**Shared Infrastructure**

- `config.py`: YAML loading, Pydantic validation, hashing
- `logging_setup.py`: Rotating file + console logging
- `errors.py`: Exception hierarchy (Robo28Error, SimulationError, etc.)
- `manifest.py`: RunManifest dataclass and persistence

## Data Flow

### Phase 2: Dataset Preparation

```
Raw Data (NGSIM/PeMS)
  → parsers.py
  → processed/
  → converters.py
  → SUMO network (.net.xml) + routes (.rou.xml)
  → sumo/
```

### Phase 3: Baseline + Calibration

```
SUMO artifacts
  → runner.py (baseline simulation)
  → SUMO outputs (trajectories, emissions)
  → kpi_calculator.py
  → Baseline KPIs (σ measurement)
  
  → O1 calibration: optimize network/demand parameters
  → O2 calibration: optimize AV behavior parameters
  → best_params.json
```

### Phase 4: Experiments

```
Calibrated parameters
  → matrix_generator.py (5 AV levels × N datasets)
  → batch_runner.py
  → SUMO outputs
  → kpi_calculator.py
  → KPI results
```

### Phase 5: Evaluation

```
KPI results
  → rubric_evaluator.py (apply frozen rubrics)
  → PASS/FAIL determinations
  → report_generator.py
  → Final evaluation report
```

## Configuration System

All configuration stored in `configs/`:

- `datasets/registry.yaml`: Dataset metadata
- `calibration/o1_config.yaml`, `o2_config.yaml`: Calibration settings
- `av_scenarios/av_levels.yaml`: AV penetration levels
- `experiments/experiment_matrix.yaml`: Full experiment design

Loaded via:
```python
from src.common.config import load_yaml, validate_config

data = load_yaml("configs/datasets/registry.yaml")
registry = validate_config(data, DatasetRegistry)
```

## Error Handling

All errors inherit from `Robo28Error`:

- `ConfigError`: Invalid configuration
- `DatasetNotReadyError`: Dataset not prepared
- `SumoNotFoundError`: SUMO_HOME not set
- `SimulationError`: SUMO crashed or timed out
- `OutputValidationError`: Unexpected output format
- `CalibrationError`: Optimization failed

Errors are logged to `logs/robo28.log` with full tracebacks.

## Reproducibility Strategy

Every simulation run records:

- `run_id`: Unique identifier with timestamp
- `dataset_id`: Source dataset
- `config_hash`: SHA-256 of configuration YAML
- `seed`: Random seed
- `versions`: SUMO, Python, traci, robo28 versions
- `timestamps`: Start and end times
- `output_paths`: All output files

Stored in RunManifest JSON at `results/manifests/run_<run_id>.json`.

To reproduce a run:
1. Retrieve manifest
2. Restore config from config_hash
3. Use same dataset_id, seed, SUMO version
4. Re-run with `simulation run --manifest <path>`

## Extensibility Points

1. **New datasets**: Add entry to registry.yaml, implement parser in `src/data/parsers/`
2. **New calibration algorithms**: Subclass `Optimizer` in `src/calibration/optimizer.py`
3. **New KPIs**: Extend `kpi_calculator.py` and update frozen `kpi_definitions.md`
4. **New visualization**: Add functions to `src/visualization/`
5. **New CLI commands**: Add subparsers in `src/cli/main.py`

## Dependencies

**Core:**
- Python >= 3.11
- SUMO >= 1.15 (traci, sumolib)
- pyyaml, pydantic >= 2.0

**Data Processing:**
- pandas, numpy, scipy

**Visualization:**
- matplotlib, seaborn

**Calibration (Phase 3):**
- optuna (tentative choice, see ADR-005)

**Testing:**
- pytest, pytest-cov

## Current Status (Prompt 1 Complete)

**Implemented:**
- ✅ Directory structure (30 directories)
- ✅ Common infrastructure (config, logging, errors, manifest)
- ✅ CLI skeleton (all command groups defined)
- ✅ Frozen KPI definitions and rubrics (hashed with SHA-256)
- ✅ ADRs documenting key decisions

**Not Yet Implemented:**
- Dataset preparation (Phase 2)
- SUMO simulation execution (Phase 3)
- Calibration (Phase 3)
- Experiments (Phase 4)
- Evaluation (Phase 5)

**Next Steps:**
- Prompt 2: Dataset procurement and preparation (NGSIM I-80, SUMO example)
- Prompt 3: Baseline simulation and O1 calibration
- Prompt 4: O2 calibration and experiment matrix
- Prompt 5: Evaluation and final report
