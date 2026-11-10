# PROMPT 3 COMPLETION REPORT: Dataset Registry and Schemas

**Date:** 2026-10-25  
**Status:** ✅ COMPLETE  
**Python:** 3.11.9  
**SUMO:** 1.27.1

## Objectives Achieved

1. ✅ Dataset status enumeration with clear progression and prerequisites
2. ✅ Pydantic schema for dataset configuration with validation
3. ✅ Dataset adapter interface for uniform data access
4. ✅ Readiness checking with real file/schema validation
5. ✅ Dataset registry with config discovery and loading
6. ✅ Self-contained sumo_example profile (READY_FOR_SMOKE_TEST)
7. ✅ ngsim_i80 and pems configs (BLOCKED until data procured)
8. ✅ CLI commands: datasets list, info, validate
9. ✅ Capability matrix generator and documentation
10. ✅ Comprehensive unit tests

## Deliverables

### 1. Dataset Status Enumeration (`src/data/status.py`)

**Status Values:**

**READY statuses:**
- `READY_FOR_SMOKE_TEST`: Minimum SUMO files, can run simulation
- `READY_FOR_CALIBRATION`: + real observation data for calibration
- `READY_FOR_VALIDATION`: + verified held-out split for independent validation

**BLOCKED statuses:**
- `BLOCKED_MISSING_DATA`: Raw data files do not exist
- `BLOCKED_MISSING_NETWORK`: SUMO network/routes missing or invalid
- `BLOCKED_INSUFFICIENT_OBSERVATIONS`: Data exists but inadequate coverage
- `BLOCKED_INVALID_CONFIG`: Configuration has validation errors

**Methods:**
- `is_ready()`, `is_blocked()`: Status classification
- `allows_simulation()`, `allows_calibration()`, `allows_validation()`: Usage permissions

### 2. Dataset Configuration Schema (`src/data/schema.py`)

**Main Models:**
- `DatasetConfig`: Complete dataset configuration
  - Core identity (id, description, kind)
  - Data source flags (is_synthetic, is_empirical)
  - File paths (raw_data_path, processed_data_path)
  - Expected schema (columns, units)
  - Coverage (time_coverage, spatial_coverage)
  - Observations and capabilities
  - SUMO configuration
  - Simulation parameters
  - Calibration and validation settings
  - AV scenarios allowed
  
- `ObservationDefinition`: Single observation type specification
- `DatasetCapabilities`: Boolean flags for analysis support
- `SumoSection`, `SimulationSection`, `CalibrationSection`, `ValidationSplitSection`: Nested configs
- `ReadinessCheckResult`: Validation findings

**Validation:**
- AV scenarios must be from {0, 25, 50, 75, 100}
- Kind must be "trajectory", "aggregate_flow", or "synthetic"
- synthetic and empirical flags validated for consistency

### 3. Dataset Adapter Interface (`src/data/adapter.py`)

**Abstract Base Class:**
```python
class DatasetAdapter(ABC):
    def validate_raw() -> tuple[bool, List[str]]
    def prepare(force=False) -> Path
    def observations(time_range=None, locations=None) -> DataFrame
    def describe() -> Dict[str, Any]
    def get_status() -> DatasetStatus
    def supports_analysis(analysis_type) -> bool
```

**GenericDatasetAdapter:**
- Provides default implementation
- Dataset-specific adapters can override methods
- Currently returns placeholders for observations() and describe()
- Full implementation deferred to later prompts (data processing)

### 4. Readiness Checking (`src/data/readiness.py`)

**Function:** `check_readiness(dataset_id) -> ReadinessCheckResult`

**Real Checks Performed:**
1. Configuration loads and validates
2. SUMO network file exists, non-empty, valid XML
3. SUMO routes file exists, non-empty, valid XML
4. SUMO config file exists, non-empty, valid XML
5. SUMO additional file (if specified) valid
6. Raw data path exists (for empirical datasets)
7. Raw data directory non-empty with recognized file types
8. Observation definitions present and complete

**Status Determination:**
- Synthetic + SUMO files OK → READY_FOR_SMOKE_TEST
- Empirical + SUMO files missing → BLOCKED_MISSING_NETWORK
- Empirical + data missing → BLOCKED_MISSING_DATA
- Empirical + SUMO + data + observations → READY_FOR_CALIBRATION
- + validation split defined → READY_FOR_VALIDATION (split verification in later prompts)

**Never marks READY based solely on config existence.**

### 5. Dataset Registry (`src/data/registry.py`)

**Functions:**
- `discover_datasets()`: Scans `configs/datasets/*.yaml`
- `load_dataset_config(dataset_id)`: Loads and validates config, raises ConfigError if not found
- `get_dataset_adapter(dataset_id)`: Returns adapter instance
- `list_datasets_with_status()`: All datasets with current status

**Unknown Dataset Handling:**
- Raises `ConfigError` with actionable message
- Lists available dataset IDs

**Caching:**
- Config and adapter caching for performance
- `clear_cache()` for testing

### 6. Dataset Configurations

#### **sumo_example.yaml**
- **Kind:** synthetic
- **Status:** READY_FOR_SMOKE_TEST ✅
- **is_synthetic:** true
- **is_empirical:** false
- **Capabilities:** flow_counts, speed_distribution, occupancy
- **Observations:** 2 (flow_veh_per_5min, mean_speed_m_per_s)
- **Network:** 3x1 grid, 600m, 2 lanes
- **Demand:** 600 veh/hour for 1 hour
- **Purpose:** Smoke testing, NOT for empirical claims

#### **ngsim_i80.yaml**
- **Kind:** trajectory
- **Status:** BLOCKED_MISSING_NETWORK ❌
- **is_synthetic:** false
- **is_empirical:** true
- **Capabilities:** All (trajectories, flow, speed, headway, occupancy, lane_changes)
- **Observations:** 3 (trajectories, lane_changes, headway)
- **Validation split:** temporal (first 75% calibration, last 25% held out)
- **Notes:** Fields marked `null` where real data needed (to be discovered in Prompt 4)

#### **pems.yaml**
- **Kind:** aggregate_flow
- **Status:** BLOCKED_MISSING_NETWORK ❌
- **is_synthetic:** false
- **is_empirical:** true
- **Capabilities:** flow_counts, occupancy — **NO trajectories** (aggregate only)
- **Observations:** 3 (flow_5min, occupancy_5min, speed_5min)
- **Validation split:** spatial (25% of detector stations held out)
- **Critical limitation:** Aggregate only, cannot calibrate car-following/lane-changing

### 7. SUMO Example Generator (`scripts/make_sumo_example.py`)

**Generated Files:**
1. `example.net.xml`: 3x1 grid network (netgenerate, seed=12345)
2. `example.rou.xml`: 600 veh/hour flow with deterministic parameters (sigma=0.0)
3. `example.add.xml`: 3 induction loop detectors
4. `example.sumocfg`: SUMO configuration
5. `metadata.json`: Dataset metadata with SYNTHETIC warning
6. `README.md`: Documentation

**Deterministic:**
- Seed=12345 for reproducibility
- All parameters fixed
- No randomness in vehicle behavior (sigma=0.0)

**Verification:**
```powershell
python scripts/make_sumo_example.py
# ✓ SUMO Example Dataset Generated Successfully
```

### 8. CLI Commands

#### **datasets list**
```powershell
python -m src.cli.main datasets list
```

Output:
```
ID                   Kind            Status                         Description
=========================================================================================================
ngsim_i80            trajectory      [!] BLOCKED_MISSING_NETWORK     NGSIM I-80 freeway trajectory dataset...
pems                 aggregate_flow  [!] BLOCKED_MISSING_NETWORK     PeMS aggregate flow and occupancy dat...
sumo_example         synthetic       [OK] READY_FOR_SMOKE_TEST        Synthetic SUMO scenario for smoke tes...

Total: 3 dataset(s)
```

#### **datasets validate --dataset sumo_example**
```powershell
python -m src.cli.main datasets validate --dataset sumo_example
```

Output:
```
Dataset Validation: sumo_example
======================================================================
  ✓ Configuration loaded for 'sumo_example'
  ✓ SUMO network file valid: datasets\sumo_example\sumo\example.net.xml
  ✓ SUMO routes file valid: datasets\sumo_example\sumo\example.rou.xml
  ✓ SUMO config file valid: datasets\sumo_example\sumo\example.sumocfg
  ✓ SUMO additional file valid: datasets\sumo_example\sumo\example.add.xml
  ✓ Synthetic dataset, no raw empirical data required
  ✓ 2 observation type(s) defined
  ✓ All observations have required fields
  → Status: READY_FOR_SMOKE_TEST (synthetic, not for empirical claims)

Status: READY_FOR_SMOKE_TEST
Checked at: 2026-10-25T...

✓ Dataset is ready for use
```
Exit code: 0

#### **datasets validate --dataset ngsim_i80**
```powershell
python -m src.cli.main datasets validate --dataset ngsim_i80
```

Output:
```
Dataset Validation: ngsim_i80
======================================================================
  ✓ Configuration loaded for 'ngsim_i80'
  ✗ SUMO network file not found: datasets\ngsim_i80\sumo\i80.net.xml
  ✗ SUMO routes file not found: datasets\ngsim_i80\sumo\i80.rou.xml
  ✗ SUMO config file not found: datasets\ngsim_i80\sumo\i80.sumocfg
  ⚠ SUMO additional file not found: datasets\ngsim_i80\sumo\i80.add.xml
  ✗ Raw data path does not exist: datasets\ngsim_i80\raw
     Remediation: Procure data and place in datasets\ngsim_i80\raw
  ✓ 3 observation type(s) defined
  ✓ All observations have required fields
  → Status: BLOCKED_MISSING_NETWORK

Status: BLOCKED_MISSING_NETWORK
Checked at: 2026-10-25T...

✗ Dataset is blocked (see findings above)
```
Exit code: 1

#### **datasets validate --dataset pems**
Same as ngsim_i80 (blocked on missing network and data).
Exit code: 1

#### **datasets validate --dataset does_not_exist**
```powershell
python -m src.cli.main datasets validate --dataset does_not_exist
```

Output:
```
✗ Configuration Error: Dataset 'does_not_exist' not found. Available datasets: 'ngsim_i80', 'pems', 'sumo_example'
```
Exit code: 1

### 9. Capability Matrix (`docs/dataset_capability_matrix.md`)

**Generator:** `scripts/generate_capability_matrix.py`

**Analyses Evaluated:**
1. Smoke Test
2. Flow Calibration
3. Speed Distribution Calibration
4. Headway Calibration
5. Trajectory-Based Car-Following Calibration
6. Held-Out Validation
7. AV Penetration Experiments

**Support Levels:**
- ✅ SUPPORTED: Dataset ready and capable
- ❌ BLOCKED: Missing data/network/capability
- ⊘ NOT_APPLICABLE: Analysis not applicable to dataset type

**Key Findings:**
- **sumo_example:** Only smoke test and AV experiments supported (synthetic, not for calibration)
- **ngsim_i80:** All analyses supported once data procured
- **pems:** Flow/speed calibration only (NO trajectory-based analysis — aggregate data limitation)

**Generated Command:**
```powershell
python scripts/generate_capability_matrix.py
# ✓ Capability matrix written to: docs\dataset_capability_matrix.md
```

### 10. Dataset Documentation (`docs/datasets/*.md`)

**Created:**
- `sumo_example.md`: Synthetic dataset, valid use cases, limitations
- `ngsim_i80.md`: Trajectory data, role, procurement instructions
- `pems.md`: **Critical section on aggregate-only limitation**

**Key Messages:**
- Synthetic data is NEVER empirical evidence
- PeMS is aggregate only: cannot calibrate car-following/lane-changing
- NGSIM is primary dataset for trajectory-based calibration
- Hierarchy: NGSIM (trajectory) > PeMS (aggregate) > Synthetic (testing only)

## Test Results

### Unit Tests: 69 PASSED

```
tests/unit/test_cli.py: 7 passed
tests/unit/test_config.py: 12 passed
tests/unit/test_dataset_readiness.py: 6 passed (NEW)
tests/unit/test_dataset_registry.py: 7 passed (NEW)
tests/unit/test_dataset_schema.py: 10 passed (NEW)
tests/unit/test_dataset_status.py: 5 passed (NEW)
tests/unit/test_errors.py: 9 passed
tests/unit/test_manifest.py: 3 passed
tests/unit/test_verify_frozen.py: 3 passed

Integration tests: 7 passed

Total: 69 passed, 0 failed, 0 skipped
```

**New Tests (28 added):**
- Dataset status enumeration
- Pydantic schema validation
- Config loading and caching
- Unknown dataset error handling
- Readiness checks (real file validation)
- All blocked statuses
- Example profile ready

## Acceptance Criteria

✅ **datasets list shows 3 datasets with correct statuses**
- sumo_example: READY_FOR_SMOKE_TEST
- ngsim_i80: BLOCKED_MISSING_NETWORK
- pems: BLOCKED_MISSING_NETWORK

✅ **datasets validate --dataset ngsim_i80 exits nonzero with actionable text**
- Exit code: 1
- Shows missing files
- Provides remediation instructions

✅ **Unit tests: schema validation, unknown dataset, malformed config, blocked statuses, example profile ready**
- All tests passing
- Coverage of status progression, capabilities, readiness checks

✅ **Capability matrix generated**
- docs/dataset_capability_matrix.md created
- Shows supported/blocked/N/A for each analysis type
- Documents PeMS aggregate-only limitation

## Compliance with Global Rules

- ✅ No invented dataset contents or measurements
- ✅ Synthetic data explicitly flagged with is_synthetic=true
- ✅ PeMS documented as aggregate-only (no trajectories)
- ✅ "to_be_discovered" fields set to null (not fabricated)
- ✅ Real file existence checks, not config-only validation
- ✅ Blocked datasets report BLOCKED, not fallback to synthetic
- ✅ Tests report PASSED/FAILED, no skips

## Scientific Integrity

**Config vs. Measured Facts:**
- Configs state intended roles and structure
- Actual data properties (time range, sensor IDs, exact columns) marked null
- Will be discovered from real files in Prompt 4

**Synthetic Data Handling:**
- is_synthetic flag in config
- SYNTHETIC label in metadata.json
- NOT allowed in calibration-ready status for empirical claims
- Documentation emphasizes: "never empirical evidence"

**PeMS Aggregate-Only:**
- Clearly documented in config and docs
- supports_trajectories = false
- Capability matrix shows N/A for trajectory-based analyses
- Documentation states: "PeMS is NOT a substitute for trajectory data"

## Files Created/Modified

### New Files (27):
1. `src/data/status.py` - Status enumeration
2. `src/data/schema.py` - Pydantic models
3. `src/data/adapter.py` - Adapter interface
4. `src/data/readiness.py` - Readiness checking
5. `src/data/registry.py` - Config discovery and loading
6. `configs/datasets/sumo_example.yaml` - Synthetic dataset config
7. `configs/datasets/ngsim_i80.yaml` - NGSIM config
8. `configs/datasets/pems.yaml` - PeMS config
9. `scripts/make_sumo_example.py` - Example generator
10. `scripts/generate_capability_matrix.py` - Matrix generator
11. `datasets/sumo_example/sumo/example.net.xml` - Network
12. `datasets/sumo_example/sumo/example.rou.xml` - Routes
13. `datasets/sumo_example/sumo/example.add.xml` - Detectors
14. `datasets/sumo_example/sumo/example.sumocfg` - Config
15. `datasets/sumo_example/data/metadata.json` - Metadata
16. `datasets/sumo_example/README.md` - Documentation
17. `docs/dataset_capability_matrix.md` - Capability matrix
18. `docs/datasets/sumo_example.md` - Dataset doc
19. `docs/datasets/ngsim_i80.md` - Dataset doc
20. `docs/datasets/pems.md` - Dataset doc (with aggregate-only warning)
21. `tests/unit/test_dataset_status.py` - Status tests
22. `tests/unit/test_dataset_schema.py` - Schema tests
23. `tests/unit/test_dataset_registry.py` - Registry tests
24. `tests/unit/test_dataset_readiness.py` - Readiness tests

### Modified Files (1):
1. `src/cli/main.py` - Implemented datasets list/validate commands
2. `tests/unit/test_cli.py` - Updated dataset command tests

## Known Limitations

1. **Adapter methods not fully implemented**: `observations()` and `describe()` return placeholders. Full implementation deferred to Prompt 4 (data processing).

2. **Validation split verification**: Configs define splits, but actual verification of held-out data separation deferred to later prompts.

3. **No dry-run SUMO checks**: Readiness checks XML validity but doesn't run `netconvert --check` or `sumo --dry-run`. These are optional enhancements.

4. **PeMS specific limitations documented**: Aggregate-only nature clearly stated in config and docs, but no code enforcement preventing misuse (relying on documentation and capability flags).

## Next Steps: Prompt 4

**Objective:** Dataset Procurement and Network Generation

Focus areas:
1. NGSIM I-80 data procurement and processing
2. SUMO network generation from NGSIM trajectory data
3. Demand generation (routes) from observations
4. Updating configs with discovered properties (time range, columns, coverage)
5. Advancing ngsim_i80 to READY_FOR_CALIBRATION status

**Not included in Prompt 4:**
- PeMS procurement (optional, may be deferred)
- Baseline simulation execution (that's later)

## Conclusion

✅ **Prompt 3 complete.**

Dataset registry with schemas, capabilities, and readiness checks implemented. Three datasets configured:
- **sumo_example**: READY_FOR_SMOKE_TEST (synthetic, deterministic, reproducible)
- **ngsim_i80**: BLOCKED until data procurement (trajectory, empirical)
- **pems**: BLOCKED until data procurement (aggregate-only, empirical)

Capability matrix documents analysis support. All 69 tests pass. CLI commands functional. Scientific integrity enforced: synthetic data explicitly flagged, PeMS documented as aggregate-only.

**Status:** READY FOR PROMPT 4

---

**Report Generated:** 2026-10-25  
**Python:** 3.11.9  
**SUMO:** 1.27.1  
**Tests:** 69 PASSED, 0 FAILED, 0 SKIPPED
