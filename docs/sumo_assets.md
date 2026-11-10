# SUMO Asset Generation and Validation

**Document Status:** AUTHORITATIVE  
**Last Updated:** 2026-10-25  
**Phase:** Prompt 5 - SUMO Assets

## Overview

This document describes how SUMO simulation assets (networks, routes, configurations) are created, validated, and managed for each dataset in ROBO-28.

## Asset Types

Each dataset with `READY_FOR_SMOKE_TEST` status must have valid SUMO assets:

1. **Network file** (`.net.xml`): Road network geometry and topology
2. **Routes file** (`.rou.xml`): Vehicle types, flows, and route definitions
3. **Additional file** (`.add.xml`): Detectors, traffic lights, and other infrastructure
4. **Configuration file** (`.sumocfg`): SUMO simulation configuration linking all assets

## Asset Locations

Assets are stored in dataset-specific directories:

```
datasets/<dataset_id>/sumo/
├── <name>.net.xml      # Network
├── <name>.rou.xml      # Routes and vehicle types
├── <name>.add.xml      # Additional infrastructure
└── <name>.sumocfg      # Simulation configuration
```

## Network Derivation

### sumo_example (Synthetic)

**Source:** Hand-created for testing and demonstration purposes

**Derivation:**
- Generated using SUMO `netgenerate` tool
- Grid topology: 3 nodes (A0, B0, C0) in a line
- Parameters:
  - Seed: `12345` (for reproducibility)
  - Grid size: 3x1
  - Edge length: 200m
  - Speed limit: 60 km/h (16.67 m/s)
  - Lanes: 1 per direction

**Command:**
```bash
netgenerate --grid \
  --grid.x-number=3 \
  --grid.y-number=1 \
  --grid.x-length=200 \
  --default.speed=16.67 \
  --default.lanenumber=1 \
  --output-file=example.net.xml \
  --seed=12345
```

**Assumptions:**
- Idealized geometry (straight roads, uniform spacing)
- Uniform speed limits and lane counts
- No traffic signals or complex intersections
- Intended for smoke tests and basic validation only

**Limitations:**
- NOT representative of real-world road networks
- Lacks variability in geometry, speed limits, and infrastructure
- Cannot be used for empirical validation of calibration quality

### ngsim_i80 (Empirical Trajectory Data)

**Source:** NGSIM I-80 dataset (US-101 freeway section)

**Derivation:** TO BE IMPLEMENTED IN PROMPT 6
- Network geometry will be extracted from NGSIM trajectory data
- Road coordinates, lane counts, and lengths derived from vehicle positions
- Validation against NGSIM documentation and aerial imagery

**Status:** `BLOCKED_MISSING_NETWORK`

### pems (Empirical Aggregate Flow Data)

**Source:** PeMS detector stations

**Derivation:** TO BE IMPLEMENTED IN PROMPT 6
- Network topology inferred from PeMS station locations
- Road segments between detector stations
- Speed limits and lane counts from PeMS metadata

**Status:** `BLOCKED_MISSING_NETWORK`

**Limitation:** PeMS provides aggregate flow data only, not individual trajectories. Calibration will be limited to aggregate metrics (flow, occupancy, speed distributions).

## Routes and Vehicle Types

### sumo_example

**Vehicle Type:**
- ID: `car`
- Length: 5.0m
- Max speed: 60 km/h (16.67 m/s)
- Acceleration: 2.6 m/s²
- Deceleration: 4.5 m/s²
- Car-following model: Krauss
- Driver imperfection (sigma): 0.0 (deterministic for testing)
- Time headway (tau): 1.0s

**Traffic Flow:**
- Flow ID: `flow_example`
- Rate: 600 vehicles/hour
- Duration: 3600 seconds (1 hour)
- Route: A0B0 → B0C0 (full network traversal)
- Departure: `departLane="best"`, `departSpeed="max"`

**Assumptions:**
- Uniform vehicle type (homogeneous fleet)
- Constant flow rate (no temporal variation)
- Deterministic driver behavior (sigma=0.0)
- Simplified for smoke tests

### ngsim_i80 and pems

**Status:** TO BE IMPLEMENTED IN PROMPT 6

Routes and vehicle types will be derived from:
- NGSIM: Vehicle trajectories → route distributions, vehicle type mix
- PeMS: Detector counts → estimated flow rates and temporal patterns

## Additional Infrastructure

### sumo_example

**Detectors:**
- `det_0`: Lane A0B0_0, position 100m
- `det_1`: Lane B0C0_0, position 100m
- Type: Induction loop (e1Detector)
- Sampling frequency: 300 seconds (5 minutes)
- Output: `file="NUL"` (suppressed during validation)

**Assumptions:**
- Detectors placed mid-segment for flow/speed measurement
- No traffic signals or dynamic infrastructure
- Minimal set for demonstration purposes

### ngsim_i80 and pems

**Status:** TO BE IMPLEMENTED IN PROMPT 6

Additional infrastructure will include:
- Detectors matching empirical measurement locations
- Traffic signals if present in source data
- Lane-change restrictions if applicable

## Simulation Configuration

### Common Settings

All `.sumocfg` files include:

```xml
<time>
    <begin value="0"/>
    <end value="3600"/>           <!-- 1 hour simulation -->
    <step-length value="1.0"/>     <!-- 1-second time step -->
</time>

<random>
    <seed value="..."/>            <!-- Dataset-specific seed -->
</random>

<processing>
    <time-to-teleport value="-1"/> <!-- Disable teleporting -->
</processing>

<report>
    <verbose value="false"/>
    <no-step-log value="true"/>
</report>
```

**Output Paths:**

Output paths (tripinfo, summary, detector files) are **NOT** specified in `.sumocfg` files. They are provided at runtime via command-line arguments to write to `results/<run_id>/` directories, ensuring:
- No conflicts between concurrent runs
- Clear provenance tracking (run_id links to config and seed)
- Separation of assets (static) from results (dynamic)

### Dataset-Specific Seeds

| Dataset       | Seed  | Rationale                          |
|---------------|-------|------------------------------------|
| sumo_example  | 12345 | Fixed seed for reproducible tests |
| ngsim_i80     | TBD   | To be set during network creation  |
| pems          | TBD   | To be set during network creation  |

## Validation Workflow

Assets are validated using the CLI command:

```bash
python -m src.cli.main simulation validate-assets --dataset <dataset_id>
```

### Validation Checks

1. **File Existence:**
   - Network, routes, sumocfg must exist
   - Additional file is optional but warned if missing

2. **XML Well-Formedness:**
   - All XML files must parse without errors
   - Schema validation against SUMO XSD schemas

3. **Cross-Reference Consistency:**
   - sumocfg file references must point to existing files
   - Paths must be correct (relative to sumocfg location)

4. **Network Validity:**
   - `netconvert` can load the network without errors
   - Verifies edge connectivity and topology

5. **SUMO Load Test:**
   - SUMO can load the configuration
   - 1-step simulation runs successfully
   - No runtime errors (detector IDs, route validity, etc.)

### Exit Codes

- `0`: All validation checks passed
- `1`: One or more checks failed (see findings for details)
- `2`: Configuration error (dataset not found, invalid config)

### Example Output (Passing)

```
Validating SUMO assets: sumo_example
======================================================================
  ✓ Config loaded: sumo_example
  ✓ Network file exists: datasets\sumo_example\sumo\example.net.xml
  ✓ Routes file exists: datasets\sumo_example\sumo\example.rou.xml
  ✓ Config file exists: datasets\sumo_example\sumo\example.sumocfg
  ✓ Additional file exists: datasets\sumo_example\sumo\example.add.xml
  ✓ Network is valid XML
  ✓ Routes is valid XML
  ✓ Config is valid XML
  ✓ Additional is valid XML
  ✓ sumocfg net-file reference correct
  ✓ sumocfg route-files reference correct
  ✓ sumocfg additional-files reference correct
  ✓ netconvert can load network
  ✓ SUMO 1-step test run succeeded
  → All validation checks passed
[OK] All asset validation checks passed
```

### Example Output (Failing)

```
Validating SUMO assets: ngsim_i80
======================================================================
  ✓ Config loaded: ngsim_i80
  ✗ Network file not found: datasets\ngsim_i80\sumo\i80.net.xml
  ✗ Routes file not found: datasets\ngsim_i80\sumo\i80.rou.xml
  ✗ Config file not found: datasets\ngsim_i80\sumo\i80.sumocfg
  ⚠ Additional file not found: datasets\ngsim_i80\sumo\i80.add.xml
[!] Asset validation failed (see findings above)
```

## GUI Settings (For Manual Inspection)

To facilitate visual inspection and debugging of simulations, GUI settings files can be created:

```xml
<!-- sumo_example/sumo/gui-settings.xml -->
<viewsettings>
    <viewport zoom="100.0" x="200.0" y="0.0"/>
    <delay value="100.0"/>
    <scheme name="real world"/>
</viewsettings>
```

**Usage:**
```bash
sumo-gui -c datasets/sumo_example/sumo/example.sumocfg \
         --gui-settings-file datasets/sumo_example/sumo/gui-settings.xml
```

**Note:** GUI settings are optional and not required for automated validation or experiments.

## Launch Commands

### Command-Line Simulation

```bash
# Basic run
sumo -c datasets/sumo_example/sumo/example.sumocfg \
     --seed 12345 \
     --tripinfo-output results/run_001/tripinfo.xml \
     --summary-output results/run_001/summary.xml

# With custom duration
sumo -c datasets/sumo_example/sumo/example.sumocfg \
     --seed 12345 \
     --end 1800 \
     --tripinfo-output results/run_002/tripinfo.xml \
     --summary-output results/run_002/summary.xml
```

### GUI Simulation

```bash
sumo-gui -c datasets/sumo_example/sumo/example.sumocfg \
         --seed 12345 \
         --gui-settings-file datasets/sumo_example/sumo/gui-settings.xml
```

### Validation (1-Step Test)

```bash
python -m src.cli.main simulation validate-assets --dataset sumo_example
```

## Testing

### Unit Tests

Asset validation logic is tested in:
- `tests/unit/test_validate_assets.py`: Validation function unit tests
- `tests/integration/test_sumo_assets.py`: End-to-end asset validation

### Deliberately Broken Configs

The test suite includes deliberately broken configurations to verify that validation correctly rejects invalid assets:

- Missing network file
- Malformed XML
- Invalid detector lane IDs
- Incorrect file references in sumocfg
- Non-existent routes

These tests ensure that validation is strict and catches common errors.

## Maintenance

### When to Update Assets

Assets should be updated when:
1. Network topology changes (road geometry, lane counts)
2. Traffic patterns are refined (flow rates, temporal distributions)
3. Vehicle types are added or modified
4. Detector infrastructure changes
5. SUMO version upgrades require schema updates

### Versioning

- Assets are versioned with the repository (git tracked)
- Changes to assets trigger re-validation via hooks (if configured)
- Provenance tracking: Metadata files document asset derivation and parameters

### Reproducibility

All assets are created with:
- Documented seeds for random processes
- Recorded commands or scripts for generation
- Source data provenance (NGSIM, PeMS, synthetic parameters)
- Version-controlled configuration files

This ensures that assets can be regenerated if needed and that results are traceable to specific asset versions.

## References

- SUMO Documentation: https://sumo.dlr.de/docs/
- NGSIM Data: https://ops.fhwa.dot.gov/trafficanalysistools/ngsim.htm
- PeMS: https://pems.dot.ca.gov/

## Completion Status

- [x] sumo_example: READY_FOR_SMOKE_TEST - All assets valid
- [ ] ngsim_i80: BLOCKED_MISSING_NETWORK - Awaiting Prompt 6 implementation
- [ ] pems: BLOCKED_MISSING_NETWORK - Awaiting Prompt 6 implementation
