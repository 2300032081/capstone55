# KPI Definitions — PROPOSED

**Date:** 2026-10-25

**STATUS:** ⚠️ **PROPOSED — AWAITING USER APPROVAL** ⚠️

**Do not implement or measure KPIs using these definitions until user approves or modifies them.**

---

## KPI1: Calibration Fit Quality

### Metric
0-100 score based on weighted rubric (see `rubrics_PROPOSED.md`)

### Units
Dimensionless score (0 = poorest fit, 100 = perfect fit)

### Denominator
Per calibration parameter set

### Aggregation
- Computed separately for each calibration
- Must be computed on training data (never on held-out data)
- Averaged across multiple runs with different random seeds

### Baseline
**How Measured:** Compare simulated vs observed traffic metrics on training corridor
- Speed distributions (per lane, per time window)
- Flow rates (vehicles per hour)
- Headway distributions
- Lane change frequencies

**Baseline Representation:** Empirical data from NGSIM I-80 training subset

### Pass Threshold
**FROM PLAN:** ≥ 80 out of 100

**Plan Source:** Section 8 (KPI Tracking Table) specifies "Calibration fit to observed flow: ≥ 80/100 rubric score"

### Evidence File
`results/calibration/fit_quality_log.md`

**Required Contents:**
- Calibration ID
- Score (0-100)
- Component scores (see rubric)
- Training data identifier
- Random seed(s)
- Timestamp
- SUMO version
- Configuration hash

---

## KPI2: Conclusion Stability

### Metric
0-100 score based on weighted rubric (see `rubrics_PROPOSED.md`)

### Units
Dimensionless score (0 = highly unstable, 100 = perfectly stable)

### Denominator
Across all alternative calibrations × all AV penetration levels

### Aggregation
- Measures consistency of AV impact conclusions across different calibrations
- Computed after full experiment matrix execution
- Includes seed-to-seed variability within each calibration

### Baseline
**How Measured:**
- Compare AV impact metrics (throughput change, delay change, safety metrics) across calibrations
- Measure variance in conclusions relative to seed-to-seed variance baseline
- Detect conclusion flips (e.g., "AV improves throughput" vs "AV degrades throughput")

**Baseline for Variance:** Seed-to-seed variability measured in preliminary runs (≥10 seeds per calibration-scenario pair)

### Pass Threshold
**FROM PLAN:** ≥ 80 out of 100

**Plan Source:** Section 8 (KPI Tracking Table) specifies "Conclusion stability across calibrations: ≥ 80/100 rubric score"

### Evidence File
`results/analysis/stability_scores.md`

**Required Contents:**
- Overall stability score
- Component scores (see rubric)
- Per-calibration metrics
- Detected conclusion flips (if any)
- Seed-to-seed variance baseline
- All scenario configurations
- Timestamp

---

## KPI3: Independent Data Agreement

### Metric
**PROPOSED:** Percentage of held-out validation scenarios where simulated metrics fall within 95% confidence interval of observed data

### Units
Percentage (0-100%)

### Denominator
Number of held-out validation scenarios tested

### Aggregation
- Computed only on held-out data never used in calibration
- Per-scenario agreement: simulated metric within CI of observed
- Overall: percentage of scenarios achieving agreement

### Baseline
**What:** Held-out subset of NGSIM I-80 (or TAPASCologne if used)

**How Measured:**
1. Reserve 20-30% of available data segments as held-out validation set
2. Never use held-out data for calibration parameter tuning
3. For each held-out scenario, compare simulated vs observed:
   - Mean speed (per lane)
   - Flow rate (vehicles/hour)
   - Mean headway
4. Compute 95% confidence interval from observed data
5. Check if simulated value falls within CI

### Pass Threshold
**FROM PLAN:** ≥ baseline + 3 percentage points

**Plan Source:** Section 8 (KPI Tracking Table) specifies "Independent data agreement: ≥ baseline + 3pp"

**Note:** Baseline must be measured first on O2 reference before this threshold can be evaluated.

### Evidence File
`results/validation/agreement_scores.md`

**Required Contents:**
- Percentage agreement
- Per-scenario pass/fail results
- Observed data CIs
- Simulated values
- Held-out scenario identifiers
- Calibration used
- Timestamp

---

## KPI4: Safe-Recovery Success Rate

### Metric
**PROPOSED:** Percentage of injected fault scenarios where AV successfully executes safe recovery maneuver

### Units
Percentage (0-100%)

### Denominator
Number of fault injection events executed

### Aggregation
- Per fault type
- Per AV penetration level
- Overall across all fault scenarios

### Baseline
**What:** Predefined set of fault injection scenarios

**How Measured:**
1. Define fault types:
   - Sensor dropout (perception failure)
   - Communication loss (V2V/V2I)
   - Localization error (GPS/map mismatch)
2. Inject fault at random time during simulation
3. Observe AV response for T=10 seconds post-fault
4. **Safe recovery = TRUE if:**
   - No collision occurs
   - AV executes fallback behavior (e.g., slow to stop, pull over)
   - Safety margins maintained (TTC > 3 sec, safe following distance)
5. **Safe recovery = FALSE if:**
   - Collision occurs
   - AV maintains unsafe behavior
   - Loss of vehicle control

### Pass Threshold
**FROM PLAN:** ≥ baseline + 3 percentage points

**Plan Source:** Section 8 (KPI Tracking Table) specifies "Safe-recovery success rate under injected faults: ≥ baseline + 3 percentage points"

**Note:** Baseline must be measured first on human-driver-only (0% AV) scenarios before this threshold can be evaluated.

### Evidence File
`results/experiments/safety_log.md`

**Required Contents:**
- Success rate percentage
- Per-fault-type breakdown
- Fault injection timestamps
- Recovery outcomes (success/failure)
- Collision events (if any)
- AV behavior logs
- Scenario identifiers

---

## KPI5: Safety-Envelope Violations

### Metric
**PROPOSED:** Count and rate of safety-envelope violations per 1000 vehicle-kilometers

### Units
- **Count:** Total number of violations
- **Rate:** Violations per 1000 vehicle-km

### Denominator
Total vehicle-kilometers traveled in simulation

### Aggregation
- Per AV penetration level
- Per calibration
- Per scenario

### Baseline
**What:** Baseline (0% AV) violation rate

**How Measured:**

**Safety-Envelope Violation = TRUE if any:**
1. **Collision:** Physical contact between vehicles
2. **Critical TTC:** Time-to-collision < 1.5 seconds
3. **Emergency Braking:** Deceleration > 6 m/s²
4. **Unsafe Following Distance:** Headway < 0.5 seconds at speed > 20 m/s

**Counting:**
- Each violation event counted once (even if multiple criteria met)
- Per-vehicle violations aggregated across fleet
- Rate normalized by total distance traveled

### Pass Threshold
**FROM PLAN:** 0

**Plan Source:** Section 8 (KPI Tracking Table) specifies "Safety-envelope violation count: 0"

**Note:** This is a strict requirement — any safety-envelope violations are unacceptable.

### Evidence File
`results/experiments/violation_log.md`

**Required Contents:**
- Total violation count
- Violation rate (per 1000 vehicle-km)
- Baseline rate (0% AV)
- Per-violation event logs:
  - Vehicle ID
  - Timestamp
  - Violation type
  - Scenario identifier
  - Calibration used
- Total vehicle-kilometers traveled

---

## Summary Table

| KPI | Metric | Units | Pass Threshold | Status |
|-----|--------|-------|----------------|--------|
| KPI1 | Calibration Fit Quality | 0-100 score | ≥ 80 | FROM PLAN |
| KPI2 | Conclusion Stability | 0-100 score | ≥ 80 | FROM PLAN |
| KPI3 | Independent Data Agreement | Percentage | ≥ baseline + 3pp | FROM PLAN |
| KPI4 | Safe-Recovery Success Rate | Percentage | ≥ baseline + 3pp | FROM PLAN |
| KPI5 | Safety-Envelope Violations | Count | 0 | FROM PLAN |

**Important:** All thresholds are from the project plan (Section 8, KPI Tracking Table) and must not be changed.

---

## User Action Required

**Metric definitions (what/how to measure) remain PROPOSED:**
- Specific metrics, units, denominators, aggregation methods
- Baseline measurement procedures
- Evidence file formats

**Thresholds from plan (will be frozen in Prompt 1):**
- KPI1: ≥ 80/100
- KPI2: ≥ 80/100  
- KPI3: ≥ baseline + 3 percentage points
- KPI4: ≥ baseline + 3 percentage points
- KPI5: 0 violations

**Please review and either:**
1. ✅ **APPROVE** the proposed metric definitions (measurement methods)
2. ✏️ **MODIFY** specific measurement approaches
3. ❓ **CLARIFY** ambiguous terms (e.g., what constitutes a "safety-envelope violation")

**Note:** Thresholds will be frozen (hashed and tagged) in Prompt 1 before any measurements.

---

## Notes

- All thresholds are proposed based on typical traffic simulation accuracy and safety requirements
- Thresholds may be adjusted based on pilot runs or domain expert input
- Once approved, thresholds **must not be changed** after seeing experimental results (per Global Rule)
- Evidence files must contain real data, not fabricated results
