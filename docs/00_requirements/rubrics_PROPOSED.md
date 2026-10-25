# Rubric Definitions (0-100 Scales) — PROPOSED

**Date:** 2026-10-25

**STATUS:** ⚠️ **PROPOSED — NOT FROZEN** ⚠️

**Do not use these rubrics for scoring until user approves or modifies them.**

---

## Rubric 1: Calibration Fit Quality (KPI1)

### Purpose
Measure how well a calibrated model reproduces observed traffic patterns on training data.

### Components and Weights

| Component | Weight | Description |
|-----------|--------|-------------|
| Speed Distribution Match | 30% | KS-test statistic for speed distributions per lane |
| Flow Rate Accuracy | 25% | MAPE for vehicle counts per time window |
| Headway Distribution Match | 20% | KS-test statistic for headway distributions |
| Lane Change Frequency | 15% | Relative error in lane change rate |
| Temporal Correlation | 10% | Cross-correlation of flow over time |

### Scoring Formula

**Total Score = Σ (Component Score × Weight)**

#### Component Scoring

**1. Speed Distribution Match (0-100)**
- Kolmogorov-Smirnov test between simulated and observed speed distributions
- Score = 100 × (1 - KS_statistic)
- Computed per lane, averaged across lanes
- KS_statistic ∈ [0, 1] where 0 = perfect match

**2. Flow Rate Accuracy (0-100)**
- Mean Absolute Percentage Error (MAPE) between simulated and observed vehicle counts
- Score = max(0, 100 × (1 - MAPE))
- Aggregated over 5-minute time windows
- MAPE = (1/n) × Σ |observed - simulated| / observed

**3. Headway Distribution Match (0-100)**
- Kolmogorov-Smirnov test for headway distributions
- Score = 100 × (1 - KS_statistic)
- Computed for following vehicles (headway < 5 sec)

**4. Lane Change Frequency (0-100)**
- Relative error in lane change rate
- Score = max(0, 100 × (1 - |observed_rate - simulated_rate| / observed_rate))

**5. Temporal Correlation (0-100)**
- Cross-correlation of flow time series
- Score = 100 × max_correlation (lag ∈ [-2, +2] time steps)
- Measures if temporal patterns (waves, congestion onset) are captured

### Interpretation

| Score Range | Interpretation |
|-------------|----------------|
| 90-100 | Excellent fit — simulated traffic closely matches observations |
| 70-89 | Good fit — major patterns captured, minor discrepancies acceptable |
| 50-69 | Fair fit — general trends present but notable deviations |
| 30-49 | Poor fit — significant mismatches in key metrics |
| 0-29 | Very poor fit — model does not reproduce observed traffic |

### Pass Threshold
**FROM PLAN:** ≥ 80 (Good fit or better)

**Plan Source:** Section 8 specifies "Calibration fit to observed flow: ≥ 80/100 rubric score"

---

## Rubric 2: Conclusion Stability (KPI2)

### Purpose
Measure whether conclusions about AV impacts remain consistent across different calibration parameter sets.

### Components and Weights

| Component | Weight | Description |
|-----------|--------|-------------|
| Metric Variance Ratio | 40% | Variance across calibrations vs seed-to-seed variance |
| Conclusion Flip Detection | 35% | Frequency of contradictory conclusions |
| Rank Order Stability | 15% | Consistency of AV penetration level rankings |
| Magnitude Consistency | 10% | Coefficient of variation for impact magnitudes |

### Scoring Formula

**Total Score = Σ (Component Score × Weight)**

#### Component Scoring

**1. Metric Variance Ratio (0-100)**
- Compares inter-calibration variance to seed-to-seed (baseline) variance
- For key metrics (throughput change, delay change, violation rate)
- Score = max(0, 100 × (1 - (σ_calibration² / σ_seed²) / 3))
- If inter-calibration variance ≤ seed variance → score near 100
- If inter-calibration variance = 3× seed variance → score = 0
- Rationale: Expect some increase but not excessive

**2. Conclusion Flip Detection (0-100)**
- **Conclusion Flip:** Sign change in AV impact metric across calibrations
  - Example: Cal-A shows +5% throughput improvement, Cal-B shows -3% throughput degradation
- **Threshold for "Flip":** Absolute change > 2× seed-to-seed standard deviation
  - Filters out noise flips within natural variability
- Score = 100 × (1 - flip_rate)
- flip_rate = (# of metrics × AV levels with flips) / (total comparisons)
- No penalty for flips within 2σ baseline

**3. Rank Order Stability (0-100)**
- Examines if relative ordering of AV penetration levels remains consistent
  - Example: Does 75% AV always outperform 50% AV across calibrations?
- Kendall's Tau correlation of rankings across calibrations
- Score = 100 × (Tau + 1) / 2
- Tau ∈ [-1, 1] where 1 = perfect agreement, 0 = random, -1 = reversal

**4. Magnitude Consistency (0-100)**
- Coefficient of Variation (CV) for impact magnitude across calibrations
- CV = σ / |μ| for each metric
- Score = max(0, 100 × (1 - CV / 0.5))
- CV ≤ 0.5 → high consistency; CV > 0.5 → poor consistency

### Interpretation

| Score Range | Interpretation |
|-------------|----------------|
| 80-100 | Very stable — conclusions robust across calibrations |
| 60-79 | Reasonably stable — main findings consistent, some variation in magnitudes |
| 40-59 | Moderately unstable — conclusions partially dependent on calibration choice |
| 20-39 | Unstable — different calibrations yield conflicting conclusions |
| 0-19 | Highly unstable — calibration choice dominates research conclusions |

### Pass Threshold
**FROM PLAN:** ≥ 80 (Reasonably stable or better)

**Plan Source:** Section 8 specifies "Conclusion stability across calibrations: ≥ 80/100 rubric score"

### Conclusion-Flip Rule (Predefined — NOT FROZEN)

**STATUS:** ⚠️ **PROPOSED — NOT FROZEN** ⚠️

**Rule:** A conclusion flip is detected when:
1. Metric sign changes across calibrations (+ to - or vice versa)
2. **AND** magnitude of change > 2× seed-to-seed standard deviation

**Rationale for 2σ Threshold:**
- **Theoretical Basis:** In a normal distribution, ~95% of values fall within 2 standard deviations of the mean
- **Noise Filtering:** Small fluctuations within 2σ are likely due to natural simulation stochasticity (different random seeds) rather than true calibration-driven differences
- **Conservative Detection:** Only flags "flips" that exceed typical run-to-run variability
- **Not Data-Driven:** The 2σ multiplier is chosen on statistical reasoning principles, NOT by tuning on experimental results
- **Pre-Registration:** This threshold will be frozen after baseline seed-to-seed variability measurement (Phase 2) and BEFORE any AV experiment results exist

**When Parameters Are Fixed:**
1. Complete O2 baseline (0% AV, reference calibration)
2. Run seed study: ≥10 runs with different random seeds per scenario
3. Measure seed-to-seed standard deviation for each key metric
4. **FREEZE the 2σ threshold** — document baseline σ values
5. Do NOT modify threshold after O3+ experiments begin

**Implementation:**
```
for each (metric, AV_level) pair:
    baseline_std = std_dev(metric across seeds, 0% AV, reference calibration)
    threshold = 2 × baseline_std  # FROZEN after baseline measurement
    for each calibration pair (cal_i, cal_j):
        if sign(metric_cal_i) ≠ sign(metric_cal_j):
            if |metric_cal_i - metric_cal_j| > threshold:
                RECORD CONCLUSION FLIP
```

**Note:** The 2σ multiplier is fixed now; the actual threshold values (baseline_std) will be measured and frozen during Phase 2, before any AV results.

---

## Summary

| Rubric | Purpose | Components | Pass Threshold | Status |
|--------|---------|-----------|----------------|--------|
| Calibration Fit Quality | Model accuracy vs training data | 5 components, weighted | ≥ 80 | FROM PLAN |
| Conclusion Stability | Robustness of AV impact findings | 4 components, weights PROPOSED | ≥ 80 | FROM PLAN |

**Conclusion-flip rule:** 2σ multiplier fixed by statistical reasoning; actual threshold values will be measured and frozen in Phase 2.

---

## Baseline Variability Measurement (Required Before Scoring)

**Before using Conclusion Stability rubric:**

1. **Select Reference Calibration:** One calibration with reasonable fit (score ~70)
2. **Run Seed Study:** Execute ≥10 simulation runs per (scenario, AV_level) with different random seeds
3. **Measure Baseline:**
   - Mean and standard deviation for each key metric
   - Seed-to-seed variance (σ_seed²)
4. **Document Baseline:** Record in `results/analysis/baseline_variability.md`
5. **Freeze Baseline:** Do not update after experiment matrix begins

---

## User Action Required

**Please review and either:**
1. ✅ **APPROVE** these rubrics as-is
2. ✏️ **MODIFY** specific components, weights, or thresholds
3. ❌ **REJECT** and provide alternative rubric structures

**Until approval, these rubrics must not be used for KPI scoring.**

---

## Notes

- Component weights are proposed based on typical traffic model validation priorities
- Conclusion-flip rule threshold (2σ) is theoretically motivated, not data-driven
- Once approved, rubrics and thresholds **must not be changed** after seeing results (per Global Rule)
- All scoring must use real simulation data, not fabricated values
