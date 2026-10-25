# ADR-003: YAML Configuration with Pydantic Validation

**Date:** 2026-10-25  
**Status:** Accepted  
**Deciders:** ROBO-28 Project Team

## Context

The project requires configuration files for:

- Dataset registry (source URLs, paths, status)
- Calibration parameters (O1, O2 objectives, bounds, iterations)
- AV scenario definitions (AV penetration levels, behavior parameters)
- Experiment matrices (dataset × AV level combinations)

Requirements:

- Human-readable and editable
- Schema validation (catch errors early)
- Version control friendly (plain text, diff-able)
- Python-native parsing

## Decision

We will use **YAML for configuration files** with **Pydantic for validation**.

### Configuration Files

Located in `configs/`:

- `datasets/registry.yaml`: Dataset metadata
- `calibration/o1_config.yaml`: O1 (network/demand) calibration settings
- `calibration/o2_config.yaml`: O2 (AV behavior) calibration settings
- `av_scenarios/av_levels.yaml`: AV penetration levels and behavior parameters
- `experiments/experiment_matrix.yaml`: Full experiment design

### Validation with Pydantic

Each configuration type has a corresponding Pydantic model in `src/common/config.py`:

```python
from pydantic import BaseModel, Field, field_validator

class DatasetEntry(BaseModel):
    name: str
    source_url: str
    version: str
    status: Literal["REGISTERED", "PREPARED", "VALIDATED"]
    raw_path: str
    processed_path: str
    sumo_path: str
    description: str
```

Functions:

- `load_yaml(path) -> dict`: Load and parse YAML
- `validate_config(data, model_class) -> model_instance`: Validate with Pydantic
- `compute_config_hash(config_dict) -> str`: SHA-256 hash for reproducibility

### Configuration Hashing

Every simulation run computes a config hash (SHA-256 of YAML content) and records it in the RunManifest. This enables:

- Detecting configuration changes between runs
- Reproducibility verification
- Grouping results by configuration

## Alternatives Considered

1. **JSON**: Less human-readable, no comments
2. **TOML**: Less widely used in Python scientific ecosystem
3. **Python files (*.py)**: Executable code risk, harder to validate statically
4. **No validation (plain YAML)**: Error-prone, late failure

## Consequences

### Positive

- YAML is readable and editable by non-programmers
- Pydantic catches schema errors at load time (not runtime)
- Pydantic provides type hints and IDE autocompletion
- Configuration hashes enable reproducibility verification
- Version control friendly (plain text diffs)

### Negative

- Requires pydantic>=2.0 dependency
- Need to maintain Pydantic models alongside YAML schemas
- YAML can be ambiguous (e.g., Norway problem: `NO` parsed as `False`)

## Implementation Notes

- Use `pydantic.BaseModel` for all config schemas
- Use `pydantic.Field(...)` for validation constraints (min/max, regex)
- Use `field_validator` for custom validation logic
- Compute and store config hash in every RunManifest
- Use `safe_load()` to prevent YAML code execution
- Store configuration snapshots alongside results for full reproducibility
