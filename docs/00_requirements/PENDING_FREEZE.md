# Pending Freeze Items — ROBO-28

**Date:** 2026-10-25  
**Status:** DOCUMENTED — Awaiting Measurement

---

## Two-Stage Freeze Process

ROBO-28 requirements use a **two-stage freeze** to prevent data-driven tuning while allowing necessary empirical baseline measurements:

### Stage 1: Prompt 1 (Repository Foundation) — IMMEDIATE

**What Gets Frozen (Git Tag: `kpi-rubric-frozen-v1`):**
- ✅ KPI targets from plan (80, 80, baseline+3pp, baseline+3pp, 0)
- ✅ KPI measurement definitions (metrics, units, denominators, aggregation)
- ✅ Rubric structures (5 components for fit, 4 for stability)
- ✅ Rubric component weights (30/25/20/15/10 and 40/35/15/10)
- ✅ Conclusion-flip rule **form** (2σ multiplier)
- ✅ AC-1 to AC-4 acceptance criteria definitions
- ✅ Negative test specifications (NT1-NT5)
- ✅ AV penetration levels (0/25/50/75/100%)

**Rationale:** These are design decisions and plan requirements that do not depend on measurements. They are frozen to prevent post-hoc changes after seeing results.

**Git Tag:** `kpi-rubric-frozen-v1`  
**Config Hash:** Will be computed over approved definition files  
**Immutable:** Cannot be changed after tag creation

---

### Stage 2: Post-Baseline Measurement — FUTURE

**What Gets Frozen (Git Tag: `baseline-frozen`, after Prompt 6 human-only baseline):**
- ⏳ **Baseline seed-to-seed variability (σ values)** — Measured from human-only baseline runs (Prompt 6)
- ⏳ **2σ threshold absolute values** — Computed from measured σ
- ⏳ **KPI3 baseline** (independent data agreement percentage) — Measured on baseline
- ⏳ **KPI4 baseline** (safe-recovery rate percentage) — Measured on baseline
- ⏳ **Held-out data split** — Defined and frozen in Prompt 4
- ⏳ **Number of seed runs** — PROPOSED value is 10 seeds per scenario

**Why Not Frozen Now:**
These values require running the human-only baseline simulation (Prompt 6) to measure. They cannot be invented or guessed.

**When They Get Frozen:**
1. Prompt 6: Human-only baseline complete (0% AV) with multiple seed runs
2. Baseline variability measured from seed study (PROPOSED: 10 seed runs per scenario)
3. Baseline metrics recorded
4. Values committed and git-tagged: `baseline-frozen`
5. **From this point forward:** Frozen baseline variability is used for all AV experiments (Prompt 11)

**Git Tag:** `baseline-frozen` (Prompt 6, before Prompt 11 AV matrix)  
**Freeze Point:** After Prompt 6 baseline, before Prompt 11 AV experiments begin

---

## Critical Timing Constraint

**RULE:** Baseline variability parameters (Stage 2) must be frozen **BEFORE** any of these activities:

❌ AV penetration experiments (25%, 50%, 75%, 100%) — Prompt 11  
❌ Examination of any AV-related simulation output  
❌ Conclusion stability analysis  
❌ Sensitivity analysis  

**Why:** If baseline parameters are measured or tuned after seeing AV results, the flip-detection threshold could be unconsciously adjusted to produce desired findings. This would violate scientific integrity.

---

## What Is NOT Being Frozen (Ever)

The following are **exploratory** and do not require freezing:

- 🔬 Calibration parameter search space exploration (O3)
- 🔬 Debugging and smoke tests
- 🔬 Visualization and plotting choices
- 🔬 Report organization and narrative
- 🔬 Code refactoring and optimization

**Rationale:** These activities do not affect the scientific validity of conclusions.

---

## Baseline Variability Measurement Protocol (For Stage 2)

**When Stage 2 freeze occurs, this protocol will be followed:**

### 1. Reference Configuration Selection
- Select one calibration from O2 that achieves KPI1 ≥ 80
- Document as "reference calibration" for variability study
- Do not cherry-pick — use first acceptable calibration or specify selection rule in advance

### 2. Seed Study Execution
- Run ≥10 simulation runs per scenario (PROPOSED: 10 seeds)
- Each run uses different random seed
- Scenarios: 0% AV penetration (human-only baseline), all defined traffic scenarios
- Record all key metrics: throughput, delay, safety violations, etc.

### 3. Statistical Measurement
- For each metric, compute:
  - Mean (μ)
  - Standard deviation (σ)
  - 95% confidence interval
- Document seed list, timestamps, SUMO version, all configurations

### 4. Threshold Computation
- For each metric: `flip_threshold = 2 × σ`
- Record in `results/baseline/variability_baseline.json`
- Commit and tag: `baseline-frozen`

### 5. KPI Baseline Recording
- **KPI3 baseline:** Independent data agreement percentage on reference calibration
- **KPI4 baseline:** Safe-recovery success rate on 0% AV scenarios with fault injection
- Record in `results/baseline/kpi_baselines.json`
- Include in `baseline-frozen` tag

---

## Stage 2 Freeze Checklist (Prompt 6, before Prompt 11)

Before creating `baseline-frozen` tag, verify:

- [ ] Prompt 6 human-only baseline (0% AV) complete
- [ ] Seed study complete (PROPOSED: 10 runs per scenario documented)
- [ ] All σ values measured and recorded
- [ ] All 2σ thresholds computed
- [ ] KPI3 baseline measured
- [ ] KPI4 baseline measured
- [ ] Held-out data split defined in Prompt 4 and documented
- [ ] No AV experiment results examined yet
- [ ] All measurements committed to git
- [ ] Configuration hashes computed
- [ ] Git tag `baseline-frozen` created
- [ ] Tag pushed to remote repository

**After this checklist completes:** Proceed to Prompt 11 AV experiment matrix.

---

## Version Control Strategy

### Prompt 1 Tag: `kpi-rubric-frozen-v1`
```bash
git add docs/00_requirements/*.md
git add docs/00_requirements/*.csv
git commit -m "Prompt 1: Frozen KPI targets, rubrics, AC definitions"
git tag -a kpi-rubric-frozen-v1 -m "Stage 1 freeze: KPI targets, rubric form, and 2-sigma tolerance"
git push origin kpi-rubric-frozen-v1
```

**Hash:** Computed over:
- `kpi_definitions.md`
- `rubrics.md`

### Future Tag (Prompt 6): `baseline-frozen`
```bash
# After Prompt 6 human-only baseline and seed study
git add results/baseline/variability_baseline.json
git add results/baseline/kpi_baselines.json
git add data/datasets/holdout_split_log.md
git commit -m "Freeze baseline variability and KPI baselines"
git tag -a baseline-frozen -m "Freeze: Baseline σ values (from 10-seed runs, PROPOSED), KPI baselines, held-out split"
git push origin baseline-frozen
```

**Hash:** Computed over:
- `variability_baseline.json` (σ values)
- `kpi_baselines.json` (KPI3, KPI4 baseline percentages)
- `holdout_split_log.md` (held-out data identifiers)

---

## Audit Trail

**Stage 1 (Prompt 1):**
- Date frozen: TBD (Prompt 1 execution)
- Tag: `phase0-approved`
- Frozen by: Kiro AI under user approval
- Approval date: 2026-10-25

**Stage 2 (Prompt 6, before Prompt 11):**
- Date frozen: TBD (after Prompt 6 human-only baseline complete)
- Tag: `baseline-frozen`
- Prerequisites: Prompt 6 human-only baseline complete, seed study done (PROPOSED: 10 seeds), held-out split defined (Prompt 4), no AV results examined
- Frozen by: Kiro AI following Stage 2 checklist

---

## Scientific Integrity Statement

**Why Two Stages?**

1. **Stage 1 freeze** prevents changing *how* we measure and *what thresholds* we target after seeing results.

2. **Stage 2 freeze** prevents changing *baseline parameters* after seeing results, but allows measuring them empirically (which requires running simulations).

**Key Principle:** The **form** of the decision rule (2σ multiplier, component weights) is frozen now. The **parameters** of that rule (baseline σ, baseline percentages) are measured later but frozen before seeing AV results.

**This two-stage approach:**
- ✅ Allows necessary empirical measurements
- ✅ Prevents post-hoc tuning
- ✅ Maintains scientific rigor
- ✅ Is fully auditable via git history

---

**Document Created:** 2026-10-25  
**Stage 1 Freeze:** Pending (Prompt 1)  
**Stage 2 Freeze:** Pending (Post-O2)  
**Status:** DOCUMENTED
