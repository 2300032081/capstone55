# PROMPT 4 Progress Tracker

## Current Status

The held-out split definition is recorded in [split_definition.md](split_definition.md)
and verified by `scripts/verify_frozen.py`. The `split-frozen-v1` tag identifies
the freeze commit. Fixture integration tests verify that NGSIM separates whole
timestamps and PeMS holds out whole stations reproducibly.

Real-data checks are **NOT RUN**. The checkout has no NGSIM or PeMS source
observations, so the empirical cutoff and held-out station IDs are unknown.

The sections below preserve the original Prompt 4 progress record.

## Completed ✅

### Core Infrastructure
- ✅ `docs/datasets/DATA_ACQUISITION.md` - Complete procurement guide
- ✅ Test fixtures created:
  - `tests/fixtures/ngsim_tiny.csv` (18 rows, 4 vehicles, FIXTURE labeled)
  - `tests/fixtures/pems_tiny.csv` (12 rows, 3 stations, FIXTURE labeled)
  - README files for each fixture
- ✅ `src/data/split.py` - Split strategies (temporal, spatial, random) with SplitManifest
- ✅ `src/data/ngsim.py` - Complete NGSIM adapter with unit conversion, quality checks
- ✅ `src/data/pems.py` - Complete PeMS adapter with schema detection
- ✅ CLI commands:
  - `data prepare --dataset <id>` - Implemented
  - `data inspect --dataset <id>` - Implemented  
- ✅ Registry updated to use specific adapters
- ✅ Dependencies: pyarrow installed for parquet support

### Testing
- ✅ `sumo_example` preparation tested and working
- ⏸️ Unit tests for fixtures (not yet written)
- ⏸️ Integration tests with fixtures (not yet written)

## Remaining Work (Addendum) ❌

### Split Freezing Requirements

From addendum: "After the split is defined and seeded, write `docs/00_requirements/split_definition.md`, record its SHA-256 in `FROZEN_HASHES.json`, and (after user approval) create git tag `split-frozen-v1`. `scripts/verify_frozen.py` must check it."

#### Required Steps:

1. **Create `split_definition.md`**
   - Document the split strategy for each dataset
   - Include: method (temporal/spatial), seed, ratios, rational
   - State that this defines held-out data boundaries
   - Mark as FROZEN after user approval

2. **Update `FROZEN_HASHES.json`**
   - Add entry for `split_definition.md`
   - Compute and record SHA-256 hash

3. **Update `scripts/verify_frozen.py`**
   - Add check for `split_definition.md`
   - Verify hash matches

4. **Create git tag `split-frozen-v1`** (after user approval)
   - Tag the commit that freezes split definition
   - Document in `PENDING_FREEZE.md` or similar

5. **Unit Tests**
   - Test fixture-based parsing
   - Test unit conversions
   - Test quality checks
   - Test split reproducibility (seed-based)
   - Test held-out access guard

6. **Integration Tests**
   - Mark real-data tests with `@requires_real_data`
   - Report as NOT RUN when files absent

## Datasets List Status

Current (before real data):
- `sumo_example`: READY_FOR_SMOKE_TEST (synthetic)
- `ngsim_i80`: BLOCKED_MISSING_DATA
- `pems`: BLOCKED_MISSING_DATA

After real data procurement:
- `ngsim_i80`: Should become READY_FOR_CALIBRATION or READY_FOR_VALIDATION
- `pems`: Should become READY_FOR_CALIBRATION or READY_FOR_VALIDATION

## Files Created This Session

1. `docs/datasets/DATA_ACQUISITION.md`
2. `tests/fixtures/ngsim_tiny.csv` + README
3. `tests/fixtures/pems_tiny.csv` + README
4. `src/data/split.py`
5. `src/data/ngsim.py`
6. `src/data/pems.py`
7. Updated `src/cli/main.py` (data commands)
8. Updated `src/data/registry.py` (adapter selection)

## Next Actions

1. **User decision**: Approve split definition approach
2. **Implement split freezing**: Create split_definition.md, update FROZEN_HASHES.json, update verify_frozen.py
3. **Write unit tests**: For fixtures, quality checks, split reproducibility
4. **Test with real data** (if user provides): Run full pipeline
5. **Completion report**: Document what was tested, what's blocked

## Token Usage Note

Current session has used 128k/200k tokens. The split freezing implementation and comprehensive testing should be completed in a follow-up session or commit to avoid running out of context.
