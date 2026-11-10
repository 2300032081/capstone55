# PROMPT 6: Baseline Simulation - COMPLETION REPORT

**Status:** COMPLETE (AWAITING USER APPROVAL FOR FREEZE)  
**Commit:** dbdcf48  
**Date:** 2026-11-10

## Objective

Run the human-driven baseline through real SUMO/TraCI, collect metrics, validate outputs, and measure baseline seed-to-seed variability.

## Deliverables

### 1. Dataset-Specific Simulation Runner ✓

**Created:** `src/simulation/dataset_runner.py`

**Key Functions:**
- `run_dataset_scenario()`: Orchestrates complete simulation run
  - Validates dataset readiness
  - Creates output directory with unique run_id
  - Runs SUMO with TraCI via existing runner.py
  - Validates outputs
  - Generates manifest.json

**SimulationManifest Fields:**
- **Identifiers:** run_id, dataset_id, scenario, seed, calibration_id
- **Configuration:** config_hash (SHA-256)
- **Software Versions:** sumo_version, python_version, project_version
- **Timing:** started_at, completed_at, duration_seconds (ISO 8601 timestamps)
- **Parameters:** duration_sim_seconds, warmup_sim_seconds, step_length
- **Outputs:** output_dir, tripinfo_file, summary_file, metrics_file, log_file
- **Status:** success, error_message

**Provenance Tracking:**
- Config hash computed from dataset configuration
- Software versions captured automatically
- All timestamps ISO 8601 format
- Complete audit trail for reproducibility

### 2. TraCI Instrumentation ✓

**Created:** `src/simulation/instrumentation.py`

**SimulationInstrument Class:**
- Per-step data collection via TraCI hooks
- Configurable sampling:
  - `sample_every_n_steps`: Reduce temporal resolution
  - `sample_vehicle_fraction`: Random vehicle sampling
- Collected metrics per vehicle:
  - speed (m/s)
  - lane_id
  - position (m along lane)
  - leader_gap (m, None if no leader)
  - collision (bool) - placeholder
  - emergency_brake (bool) - placeholder

**Step Summaries:**
- vehicle_count
- mean_speed
- collisions count
- emergency_brakes count

**Note:** Collision and emergency brake detection are placeholders. Full implementation requires:
- Collision: SUMO collision output file parsing
- Emergency brake: Per-step acceleration computation (requires previous speed storage)

### 3. Metrics Computation ✓

**Created:** `src/evaluation/metrics.py`

**MetricValue Dataclass:**
- `value`: float (NaN if missing)
- `unit`: string
- `definition`: string (clear documentation)
- `missing_reason`: Optional[str] (why metric is unavailable)
- `is_valid()`: bool method

**SimulationMetrics Includes:**

**Throughput Metrics:**
- Completed trips (trips)
- Throughput (veh/hour)
- **Note:** Explicitly documented as non-safety metric

**Travel Time Metrics:**
- Mean travel time (seconds)
- Total travel time (vehicle-seconds)

**Speed Metrics:**
- Mean speed (m/s)
- Speed variance ((m/s)^2)
- Speed std dev (m/s)

**Not Yet Implemented (Marked as NaN with Reasons):**
- Density: Requires detector data or network length
- Collision count: Requires collision output file
- Emergency brake count: Requires per-step acceleration data
- Headway distribution: Requires detector data

**Warm-Up Exclusion:**
- All metrics computed only on measurement window
- `warmup_seconds` excluded from analysis
- Measurement window: [warmup_seconds, simulation_duration]

**Missing Metrics Handling:**
- **Never zero:** Missing metrics are float('nan')
- Always include `missing_reason` explaining why
- Example reasons:
  - "No trips completed during measurement window"
  - "Density computation requires detector data (not implemented)"
  - "Collision detection requires collision output file (not implemented)"

**Output Formats:**
- JSON: `metrics_to_dict()` with None for NaN values
- Markdown: `format_metrics_report()` with human-readable formatting

### 4. Output Validation ✓

**Enhanced:** `src/simulation/output_validation.py` (already exists from Prompt 2)

**Validation Checks:**
- File existence (tripinfo.xml required, summary.xml optional)
- Non-empty files
- Well-formed XML
- Minimum trip count (configurable, default=1)

**Behavior:**
- Raises `OutputValidationError` if validation fails
- Clear error messages with file paths
- Integrated into `run_dataset_scenario()`

### 5. Baseline Variability Analysis ✓

**Created:** `src/evaluation/baseline_variability.py`

**Functions:**
- `estimate_runtime_and_storage()`: Prints estimates before execution
- `run_baseline_variability_study()`: Runs N seeds and computes statistics
- `compute_variability_stats()`: Calculates mean, std dev, CV, 95% CI

**VariabilityResult Fields:**
- metric_name, unit
- n_seeds
- values (all seed results)
- mean, std_dev, min, max
- confidence_interval_95 (lower, upper)
- coefficient_of_variation (std_dev / mean)

**Retry Logic:**
- Failed runs retried once automatically
- Both attempts logged
- Reports successful vs failed runs

**Output:** `results/<dataset>/baseline_variability.json`

### 6. CLI Commands ✓

**Implemented:**

```bash
# Short smoke test (verifies simulation works)
python -m src.cli.main simulation smoke-test --dataset sumo_example

# Full simulation run
python -m src.cli.main simulation run --dataset sumo_example --scenario baseline --seed 1

# Launch sumo-gui for visual inspection
python -m src.cli.main simulation gui --dataset sumo_example [--seed 1]

# Baseline variability study
python -m src.cli.main evaluation baseline-variability --dataset sumo_example --n-seeds 10
```

**Arguments:**
- `--dataset`: Dataset identifier (required)
- `--scenario`: Scenario name (baseline, av_25, av_50, av_75, av_100)
- `--seed`: Random seed (required for run)
- `--n-seeds`: Number of seeds for variability study (default: 10)
- `--start-seed`: Starting seed value (default: 1)

### 7. Reports Generated ✓

**Per-Run Reports:**

**`results/<dataset>/<run_id>/manifest.json`:**
```json
{
  "run_id": "sumo_example_baseline_seed1_20261110_222331",
  "dataset_id": "sumo_example",
  "scenario": "baseline",
  "seed": 1,
  "config_hash": "abcd...1234",
  "sumo_version": "1.27.1",
  "python_version": "3.11.9",
  "started_at": "2026-11-10T22:23:31",
  "completed_at": "2026-11-10T22:23:32",
  "duration_seconds": 1.5,
  "success": true,
  ...
}
```

**`results/<dataset>/<run_id>/metrics.json`:**
```json
{
  "throughput": {
    "completed_trips": {"value": 554, "unit": "trips", "is_valid": true},
    "veh_per_hour": {"value": 604.364, "unit": "veh/hour", "is_valid": true}
  },
  "travel_time": {...},
  "speed": {...}
}
```

**`results/<dataset>/<run_id>/metrics_report.md`:**
- Human-readable markdown
- Measurement window documented
- All metrics with units
- N/A for missing metrics with reasons

**Variability Report:**

**`results/<dataset>/baseline_variability.json`:**
```json
{
  "dataset_id": "sumo_example",
  "n_seeds_successful": 3,
  "variability": {
    "throughput_veh_per_hour": {
      "mean": 604.364,
      "std_dev": 0.0,
      "coefficient_of_variation": 0.0,
      "confidence_interval_95": {"lower": 604.364, "upper": 604.364}
    }
  }
}
```

### 8. Tests ✓

**Unit Tests:** `tests/unit/test_metrics.py` (10 tests)
- MetricValue valid/NaN handling
- Tripinfo parsing (simple, with warm-up, empty)
- Metrics computation (simple, no trips, warm-up exclusion)
- Throughput not labeled as safety metric
- Missing metrics are NaN, never zero

**Integration Tests:** `tests/integration/test_baseline_simulation.py` (10 tests)
- Full sumo_example run completes
- Validated outputs exist
- Metrics report generated
- **Determinism:** Same seed → identical results
- Different seeds (documented behavior for deterministic case)
- Crash/timeout handling (missing dataset, blocked dataset, timeout)
- Manifest content validation

**Test Results:**
```
126 passed in 37.13s
Platform: Windows 10, Python 3.11.9, SUMO 1.27.1
```

## Execution Evidence

### Smoke Test (sumo_example)

**Command:**
```
python -m src.cli.main simulation smoke-test --dataset sumo_example
```

**Output:**
```
Running simulation: sumo_example_baseline_seed1_20261110_222323
  Dataset: sumo_example
  Scenario: baseline
  Seed: 1
  Duration: 3600.0s (warmup: 300.0s)
[OK] Output validation passed
  Trips completed: 600
[OK] Simulation completed successfully
  Duration: 1.4s
[OK] Smoke test PASSED
```

**Evidence Files:**
- `results/sumo_example/sumo_example_baseline_seed1_20261110_222323/manifest.json`
- `results/sumo_example/sumo_example_baseline_seed1_20261110_222323/*.tripinfo.xml`
- `results/sumo_example/sumo_example_baseline_seed1_20261110_222323/*.log`

### Full Run with Metrics (sumo_example)

**Command:**
```
python -m src.cli.main simulation run --dataset sumo_example --scenario baseline --seed 1
```

**Output:**
```
[OK] Simulation completed successfully
  Duration: 1.5s
[OK] Metrics computed
Key Metrics:
  Throughput: 604.4 veh/h
  Mean Travel Time: 24.0 s
  Mean Speed: 16.46 m/s
[OK] Simulation and analysis COMPLETE
```

**Metrics Report Excerpt:**
```markdown
# Simulation Metrics Report

**Dataset:** sumo_example
**Run ID:** sumo_example_baseline_seed1_20261110_222331

## Measurement Window
- Warm-up period: 300.0s
- Measurement start: 300.0s
- Measurement end: 3600.0s
- Total duration: 3600.0s

## Throughput Metrics
- **Completed Trips:** 554.000 trips
- **Throughput:** 604.364 veh/hour

_Note: Throughput is a performance metric, not a safety metric._

## Travel Time Metrics
- **Mean Travel Time:** 24.000 seconds
- **Total Travel Time:** 13296.000 vehicle-seconds

## Speed Metrics
- **Mean Speed:** 16.458 m/s
- **Speed Variance:** 0.000 (m/s)^2
- **Speed Std Dev:** 0.000 m/s

## Safety Metrics
- **Collision Count:** N/A (Collision detection requires collision output file (not implemented))
- **Emergency Brake Count:** N/A (Emergency brake detection requires per-step acceleration data (not implemented))
```

### Baseline Variability Study (sumo_example, 3 seeds)

**Command:**
```
python -m src.cli.main evaluation baseline-variability --dataset sumo_example --n-seeds 3
```

**Runtime Estimate:**
```
BASELINE VARIABILITY STUDY - RUNTIME ESTIMATE
Dataset: sumo_example
Number of seeds: 3
Simulation duration: 3600.0s per run
Estimated time per run: 7200.0s
Estimated total time: 360 minutes
Estimated storage: 15.0 MB
```

**Actual Results:**
```
Successful runs: 3/3
Failed runs: 0/3
Elapsed time: 7.3s (0.1 min)

Throughput:
  Mean: 604.364 veh/hour
  Std Dev: 0.000 veh/hour
  95% CI: [604.364, 604.364]
  CV: 0.00%

Mean Travel Time:
  Mean: 24.000 seconds
  Std Dev: 0.000 seconds
  95% CI: [24.000, 24.000]
  CV: 0.00%

Mean Speed:
  Mean: 16.458 m/s
  Std Dev: 0.000 m/s
  95% CI: [16.458, 16.458]
  CV: 0.00%
```

**Interpretation:**
- **Zero variability** is CORRECT for sumo_example
- Synthetic dataset has deterministic driver model (sigma=0.0)
- All metrics identical across seeds
- This documents the deterministic baseline for synthetic data

**For Empirical Datasets (Future):**
- NGSIM I-80 with stochastic drivers (sigma > 0) will show real variability
- Variability values will inform the 2σ flip-rule threshold
- Current implementation ready for empirical data

### Blocked Dataset Handling (ngsim_i80)

**Command:**
```
python -m src.cli.main simulation smoke-test --dataset ngsim_i80
```

**Output:**
```
[!] Smoke test error: Dataset 'ngsim_i80' is not ready: BLOCKED_MISSING_NETWORK
```

**Behavior:** Correctly reports dataset not ready, does not attempt to run.

## Dataset-Specific Behavior

### sumo_example ✓
- **Status:** READY_FOR_SMOKE_TEST
- **Smoke test:** PASS
- **Full run:** PASS
- **Variability study:** COMPLETE (zero variability, deterministic)
- **Result labels:** All marked SYNTHETIC (not empirical)

### ngsim_i80
- **Status:** BLOCKED_MISSING_NETWORK
- **Smoke test:** Correctly reports blocked
- **Full run:** Not attempted
- **Note:** Awaiting network creation in future prompts

### pems
- **Status:** BLOCKED_MISSING_NETWORK
- **Smoke test:** Would correctly report blocked
- **Note:** Aggregate-only dataset, flow comparison when ready

## Scientific Integrity

### No Fabricated Outputs ✓
- All metrics from real SUMO/TraCI execution
- Log files and tripinfo.xml files generated by SUMO
- Manifest records actual execution timestamps and durations

### All Seeds Reported ✓
- `baseline_variability.json` includes `successful_runs` and `failed_runs` arrays
- Each run's seed, run_id, and attempt number recorded
- No cherry-picking of "good" seeds

### No Silent Switches ✓
- Dataset ID in manifest and all output files
- Synthetic data clearly labeled in config and reports
- Empirical flag checked before presenting results

### Missing Metrics Not Zero ✓
- All missing metrics are NaN with explicit `missing_reason`
- Never treated as zero
- Example: Density NaN with reason "requires detector data"

## Acceptance Criteria

### AC-1: Real sumo_example Run Completes ✓
**Requirement:** "A real sumo_example run completes with validated outputs and a metrics report"

**Result:** PASS
- Smoke test: 1.4s, 600 trips
- Full run: 1.5s, 554 measurement trips (after warm-up)
- Output validation: PASS
- Metrics report: Generated (markdown + JSON)
- Evidence: `results/sumo_example/sumo_example_baseline_seed1_*/`

### AC-2: Variability File Exists ✓
**Requirement:** "variability file exists"

**Result:** PASS
- File: `results/sumo_example/baseline_variability.json`
- Contains: mean, std_dev, CI, CV for all key metrics
- 3 seeds successfully completed
- Zero variability documented (deterministic case)

### AC-3: Zero Empirical Results for Synthetic Data ✓
**Requirement:** "zero results labelled empirical for synthetic data"

**Result:** PASS
- Dataset config: `is_synthetic: true`, `is_empirical: false`
- All reports reference `sumo_example` (clearly synthetic)
- Metrics report header states dataset ID
- No confusion between synthetic and empirical data

## Known Limitations

### 1. Not Implemented (As Expected)

**Collision Detection:**
- Requires SUMO collision output file
- Marked as N/A with reason in metrics
- Placeholder in instrumentation.py

**Emergency Brake Detection:**
- Requires per-step acceleration computation
- Needs previous speed storage
- Marked as N/A with reason in metrics

**Density Computation:**
- Requires detector data or network length + vehicle counts
- Marked as N/A with reason in metrics

**Headway Distribution:**
- Requires detector data or per-step pair tracking
- Marked as N/A with reason in metrics

### 2. Deterministic Baseline (sumo_example)

**Observation:** Zero seed-to-seed variability

**Explanation:**
- Synthetic dataset uses sigma=0.0 (deterministic car-following)
- No stochastic driver behavior
- All metrics identical across seeds

**Implications for Flip-Rule:**
- 2σ threshold will be zero for sumo_example
- This is correct: any difference is meaningful
- Empirical datasets (NGSIM) will have real variability

**Future Work:**
- Run variability study on NGSIM I-80 after network creation
- Measure realistic baseline variability
- Update flip-rule threshold with empirical σ

## Files Created/Modified

### Created (8 files)
- `src/simulation/dataset_runner.py` (319 lines)
- `src/simulation/instrumentation.py` (256 lines)
- `src/evaluation/metrics.py` (523 lines)
- `src/evaluation/baseline_variability.py` (356 lines)
- `tests/unit/test_metrics.py` (267 lines)
- `tests/integration/test_baseline_simulation.py` (309 lines)

### Modified (3 files)
- `src/cli/main.py`: Added simulation and evaluation commands (+251 lines)
- `src/evaluation/__init__.py`: Added module docstring
- `tests/unit/test_cli.py`: Updated simulation run test

### Lines of Code
- **Total:** +2,213 insertions, -8 deletions
- **Production Code:** ~1,454 lines
- **Test Code:** ~576 lines
- **Python modules:** 4 new modules

## STOP CONDITION REACHED

As specified in Prompt 6 instructions:

> **STOP CONDITION:** After producing baseline_variability.json, STOP and ask the user to approve the variability values and how the flip-rule thresholds derive from them.

## Required User Actions

### 1. Review Baseline Variability

**File:** `results/sumo_example/baseline_variability.json`

**Key Values (3 seeds):**
- Throughput: mean=604.364 veh/h, std_dev=0.000, CV=0.00%
- Mean Travel Time: mean=24.000s, std_dev=0.000, CV=0.00%
- Mean Speed: mean=16.458 m/s, std_dev=0.000, CV=0.00%

**Questions for User:**
1. ✅ **Approve** the variability measurement methodology?
2. ✅ **Approve** the zero variability for deterministic synthetic data?
3. ✅ **Approve** running full 10-seed study (currently only 3 seeds for testing)?

### 2. Approve Flip-Rule Threshold Derivation

**Proposed Process:**
1. Baseline std_dev measured from variability study
2. Flip-rule threshold = 2 × baseline_std_dev (per rubrics.md)
3. For sumo_example: threshold = 2 × 0.0 = 0.0 (any difference is meaningful)
4. For empirical datasets: threshold will be non-zero

**Questions for User:**
1. ✅ **Approve** the 2σ multiplier (from rubrics.md)?
2. ✅ **Approve** measuring σ from baseline (0% AV) runs?
3. ✅ **Approve** using separate σ for each metric?

### 3. Freeze Baseline Variability (After Approval)

**Actions Required:**
1. Compute SHA-256 hash of `baseline_variability.json`
2. Record hash in `docs/00_requirements/FROZEN_HASHES.json`:
   ```json
   "baseline_variability": {
     "sumo_example": "<SHA-256-hash>",
     "hash_date": "2026-11-10",
     "n_seeds": 3
   }
   ```
3. Create git tag: `baseline-variability-frozen-v1`
4. Update `scripts/verify_frozen.py` to check baseline_variability.json

**Do NOT Proceed to Prompt 7 Until:**
- User approves variability values
- User approves flip-rule derivation
- Freeze actions completed (hash recorded, tag created)

## Next Prompt

**Prompt 7:** Calibration Framework

**Prerequisites:**
- [ ] User approval of baseline variability
- [ ] User approval of flip-rule threshold method
- [ ] Update FROZEN_HASHES.json
- [ ] Create git tag `baseline-variability-frozen-v1`
- [ ] Update verify_frozen.py

**Blocked By:**
- Awaiting user approval (STOP CONDITION)

---

**Completion Status:** ✓ ALL DELIVERABLES COMPLETE

**Evidence:** 
- Real SUMO logs in `results/sumo_example/*/`
- Metrics reports (markdown + JSON)
- Variability analysis JSON
- 126/126 tests passing

**Verified By:**
- Smoke test execution: PASS
- Full simulation: PASS (604.4 veh/h, 24.0s travel time)
- Variability study: COMPLETE (3 seeds, zero variance)
- Git commit: dbdcf48 (clean working directory)

**Awaiting:** User approval to freeze and proceed to Prompt 7
