# Ambiguity Register — ROBO-28

**Date:** 2026-10-25

This document tracks undefined, ambiguous, or incomplete requirements that must be clarified before implementation.

---

## G1: Independent Data Agreement Metric — UNDEFINED

**Requirement:** KPI3 specifies "Independent data agreement: percentage as defined"

**Ambiguities:**
- **Metric:** What specific metric? (RMSE, MAE, correlation, classification accuracy?)
- **Denominator:** Agreement relative to what baseline or ground truth?
- **Threshold:** What percentage constitutes "agreement"?
- **Aggregation:** Per vehicle? Per time step? Per scenario?

**Impact:** Cannot implement validation until metric is defined

**Status:** AWAITING USER APPROVAL

---

## G2: Safe-Recovery Success Rate — UNDEFINED

**Requirement:** KPI4 specifies "Safe-recovery success rate under injected faults: percentage"

**Ambiguities:**
- **Fault Types:** Which faults will be injected? (sensor failures, communication loss, actuator faults?)
- **Recovery Criteria:** What constitutes "safe recovery"? (collision avoidance? return to normal operation within X seconds?)
- **Denominator:** Success rate per fault instance? Per vehicle? Per scenario?
- **Baseline:** What is the expected rate for human drivers or non-AV systems?

**Impact:** Cannot design fault injection tests or measure KPI4

**Status:** AWAITING USER APPROVAL

---

## G3: Safety-Envelope Violation — UNDEFINED

**Requirement:** KPI5 specifies "Safety-envelope violations: count/rate"

**Ambiguities:**
- **Definition:** What constitutes a "safety-envelope violation"?
  - Collision?
  - Near-collision (time-to-collision < X)?
  - Emergency braking event?
  - Speed limit violation?
  - Lane departure?
  - Following distance below threshold?
- **Severity Levels:** Are all violations weighted equally?
- **Rate Calculation:** Per vehicle-mile? Per hour? Per scenario?

**Impact:** Cannot detect or count violations without clear definition

**Status:** AWAITING USER APPROVAL

---

## G4: Rubric Definitions (0-100 Scales) — UNDEFINED

**Requirements:**
- KPI1: "Calibration fit quality: minimum score on 0-100 rubric"
- KPI2: "Conclusion stability: minimum score on 0-100 rubric"

**Ambiguities:**

### Calibration Fit Quality Rubric (KPI1)
- **Components:** What factors contribute? (RMSE, speed distribution match, headway match, flow accuracy?)
- **Weights:** How are components weighted?
- **Scale:** What score represents "good" vs "excellent" vs "poor" fit?
- **Threshold:** What minimum score is required for acceptance?

### Conclusion Stability Rubric (KPI2)
- **Components:** What factors contribute? (sensitivity to calibration, seed-to-seed variability, robustness across scenarios?)
- **Weights:** How are components weighted?
- **Threshold:** What minimum score indicates "stable" conclusions?
- **Comparison Baseline:** Stability relative to what?

**Impact:** Cannot measure KPI1 or KPI2 without rubric definitions

**Status:** PROPOSED RUBRICS CREATED (see `rubrics_PROPOSED.md`) — AWAITING USER APPROVAL

---

## G5: Acceptance Criteria AC-1 through AC-4 — UNDEFINED

**Requirement:** D5 specifies "Acceptance harness: AC-1 to AC-4, all KPIs, all five negative tests, automated"

**Plan References:**
1. **D5 (Table 7, DOCX line 137; PDF page 7):** "Acceptance harness: AC-1 to AC-4, all KPIs, all 5 negative tests, automated"
2. **O5, Week 10 (PDF page 5):** "Split your traffic dataset — hold out a portion never used in calibration (AC-3 independent evidence)"

**What is in Plan:**
- **AC-3 is named** in O5 Week 10 as "AC-3 independent evidence" referring to held-out data split
- **AC-1 to AC-4 are referenced** in D5 but never defined
- **Context:** AC-1 to AC-4 are acceptance criteria that D5 deliverable must automate
- **Scope:** Related to O5 independent acceptance and validation phase (Weeks 10-13)

**What is Undefined:**
- **AC-1:** Not defined in plan
- **AC-2:** Not defined in plan
- **AC-3:** Named but not defined in plan (what constitutes "independent evidence"?)
- **AC-4:** Not defined in plan

**Proposed Definitions (ALL PROPOSED — AWAITING USER APPROVAL):**

Based on O5 context (Weeks 10-13) and D5 deliverable requirements:

**AC-1:** **Baseline calibration acceptance**
- Proposed: Baseline (O2) calibration achieves KPI1 (calibration fit) ≥ 80/100
- Rationale: Before testing alternatives, baseline must meet quality threshold
- Evidence: Baseline calibration-fit score from O2

**AC-2:** **Alternative calibration diversity**
- Proposed: At least 2 alternative calibrations found that differ from baseline by >ε in parameter space AND both achieve KPI1 ≥ 80/100
- Rationale: O3 contribution requires genuinely different calibrations, not trivial variations
- Evidence: Parameter-space distance metrics, fit scores for all calibrations

**AC-3:** **Independent evidence validation**
- Proposed: Held-out data split (never used in calibration) validates that robust conclusions also hold on unseen data
- Rationale: Plan names "AC-3 independent evidence" in O5 Week 10; this operationalizes it
- Evidence: Validation results on held-out dataset meeting KPI3 threshold

**AC-4:** **Negative test suite pass**
- Proposed: All five negative tests (NT1-NT5) execute successfully with documented safe/recovery behaviors
- Rationale: O5 Week 11 requires "Run all 5 mandatory negative tests (NT1–NT5) as scripted fixtures"
- Evidence: NT1-NT5 test execution logs showing pass/fail and recovery behaviors

**Impact:** Cannot structure D5 deliverable or O5 acceptance harness without defining AC-1 through AC-4

**Status:** ALL PROPOSED — AWAITING USER APPROVAL (approved 2026-10-25)

---

## G6: Conclusion-Flip Rule — PARTIALLY DEFINED

**Requirement:** Master prompt references a "conclusion-flip rule" for detecting when calibration changes lead to opposite conclusions about AV benefits

**Defined:**
- Concept: detect when different calibrations produce contradictory conclusions

**Undefined:**
- **Threshold:** How large a change in outcome metrics constitutes a "flip"?
- **Metrics:** Which specific metrics determine the conclusion (throughput? safety? efficiency?)
- **Directionality:** Is it only sign changes (positive → negative) or magnitude reversals?

**Proposed Solution:** Define rule based on seed-to-seed variability baseline (to be measured); avoid tuning on actual experimental data

**Impact:** Cannot implement automated conclusion-flip detection

**Status:** PROPOSED DEFINITION IN RUBRICS — AWAITING USER APPROVAL

---

## G7: Minimum Acceptable KPI Targets — NOT FULLY SPECIFIED

**Requirements:** KPI1-KPI5 define metrics but some lack explicit pass/fail thresholds

**Partially Defined:**
- Each KPI has a measurement method (once ambiguities above are resolved)

**Undefined:**
- **KPI1:** Minimum calibration fit score = ? (see G4)
- **KPI2:** Minimum conclusion stability score = ? (see G4)
- **KPI3:** Minimum independent data agreement = ? (see G1)
- **KPI4:** Minimum safe-recovery rate = ? (see G2)
- **KPI5:** Maximum safety violations = ? (see G3)

**Impact:** Cannot determine if KPIs pass or fail acceptance gates

**Status:** PROPOSED THRESHOLDS IN `kpi_definitions_PROPOSED.md` — AWAITING USER APPROVAL

---

## G8: "Multiple" Calibrations — RESOLVED

**Original Ambiguity:** Master prompt requires "multiple" calibrations; plan allows "2-3 when solo"

**Resolution:** Minimum 3 alternative calibration parameter sets, configurable count (see C3 in source_hierarchy.md)

**Status:** RESOLVED (logged in conflicts)

---

## G9: Plan Document Discrepancies (DOCX vs PDF) — NOT YET ANALYZED

**Issue:** Both plan files are binary; content comparison not yet performed

**Ambiguities:**
- Are there differences in requirements between the two documents?
- If different, which takes precedence?

**Impact:** Unknown until comparison complete

**Status:** HIGH PRIORITY — requires document extraction

---

## Summary

| ID | Ambiguity | Category | Status |
|----|-----------|----------|--------|
| G1 | Independent data agreement metric | KPI Definition | AWAITING APPROVAL |
| G2 | Safe-recovery success rate | KPI Definition | AWAITING APPROVAL |
| G3 | Safety-envelope violation | KPI Definition | AWAITING APPROVAL |
| G4 | Rubric definitions (0-100) | KPI Definition | PROPOSED |
| G5 | AC-1 through AC-4 criteria | Deliverable | AWAITING CLARIFICATION |
| G6 | Conclusion-flip rule | Scientific Method | PROPOSED |
| G7 | Minimum KPI targets | Acceptance | PROPOSED |
| G8 | "Multiple" calibrations count | Resolved | RESOLVED |
| G9 | DOCX vs PDF differences | Source Authority | NOT ANALYZED |

---

## Resolution Process

1. **AWAITING APPROVAL:** User must approve proposed definitions in `kpi_definitions_PROPOSED.md` and `rubrics_PROPOSED.md`
2. **AWAITING CLARIFICATION:** User must provide missing information (especially AC-1..AC-4)
3. **PROPOSED:** Draft definitions exist but are not frozen; user may modify
4. **RESOLVED:** Ambiguity clarified and documented in requirements
5. **NOT ANALYZED:** Investigation required before status can be determined

**Next Action:** User review and approval of proposed definitions before proceeding to Phase 1.
