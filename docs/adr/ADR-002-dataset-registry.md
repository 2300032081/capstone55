# ADR-002: Dataset Registry and Versioning

**Date:** 2026-10-25  
**Status:** Accepted  
**Deciders:** ROBO-28 Project Team

## Context

The project uses multiple datasets (NGSIM I-80, PeMS, synthetic SUMO examples) at different processing stages:

- Raw data (downloaded trajectories, sensor readings)
- Processed data (cleaned, converted to SUMO format)
- SUMO artifacts (network files, route files, trip definitions)

We need a system to:

- Track dataset identity, source, and version
- Distinguish raw vs processed vs SUMO-ready data
- Prevent mixing of datasets across experiments
- Enable reproducibility (dataset_id in RunManifest)

## Decision

We will maintain a **dataset registry** at `configs/datasets/registry.yaml` with the following structure:

```yaml
datasets:
  ngsim_i80:
    name: "NGSIM I-80"
    source_url: "https://data.transportation.gov/..."
    version: "2005"
    status: "REGISTERED | PREPARED | VALIDATED"
    raw_path: "datasets/ngsim_i80/raw/"
    processed_path: "datasets/ngsim_i80/processed/"
    sumo_path: "sumo/ngsim_i80/"
    description: "NGSIM I-80 freeway dataset, 5:15-5:30pm"
    
  pems:
    name: "PeMS District 4"
    source_url: "https://pems.dot.ca.gov/"
    version: "2024-Q1"
    status: "REGISTERED"
    raw_path: "datasets/pems/raw/"
    processed_path: "datasets/pems/processed/"
    sumo_path: "sumo/pems/"
    description: "PeMS loop detector data, District 4, Q1 2024"
```

### Registry Schema

Each dataset entry contains:

- **name**: Human-readable name
- **source_url**: Origin of data
- **version**: Version or date range
- **status**: Lifecycle stage (REGISTERED → PREPARED → VALIDATED)
- **raw_path**, **processed_path**, **sumo_path**: Directory paths
- **description**: Brief summary

### Lifecycle

1. **REGISTERED**: Entry created, raw data may not yet exist
2. **PREPARED**: Raw data downloaded, processed, SUMO artifacts generated
3. **VALIDATED**: Dataset passed validation checks (file existence, format, required columns)

## Alternatives Considered

1. **DVC (Data Version Control)**: Overkill for 2-3 datasets, adds dependency
2. **Database (SQLite)**: More complex than YAML for this scale
3. **No registry (hardcoded paths)**: Brittle, hard to extend

## Consequences

### Positive

- Single source of truth for dataset metadata
- CLI commands can list/validate datasets easily
- dataset_id in RunManifest enables traceability
- Easy to add new datasets

### Negative

- Manual maintenance of registry.yaml
- No automatic detection of dataset changes (user must update version/status)

## Implementation Notes

- `datasets register` command adds entries to registry.yaml
- `datasets list` command reads and displays registry
- `datasets prepare` updates status: REGISTERED → PREPARED
- `datasets validate` updates status: PREPARED → VALIDATED
- All simulation commands require dataset_id from registry
- RunManifest records dataset_id to link outputs to data source
