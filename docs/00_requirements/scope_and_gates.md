# Scope and Acceptance Gates — ROBO-28

**Date:** 2026-10-25

---

## Project Scope

### In Scope

**Core Research Question:**
Can different microscopic traffic-model calibrations fit the same observed traffic data similarly well yet produce substantially different conclusions about autonomous-vehicle (AV) benefits?

**Technical Implementation:**
1. ✅ SUMO-based microscopic traffic simulation
2. ✅ TraCI API for programmatic control
3. ✅ Python 3.11 implementation
4. ✅ Multiple calibration parameter sets (minimum 3, configurable)
5. ✅ Two AV behavior modeling approaches (A and B)
6. ✅ Five AV penetration levels (0%, 25%, 50%, 75%, 100%)
7. ✅ NGSIM I-80 dataset as primary corridor
8. ✅ Held-out validation data split
9. ✅ Independent oracle for validation
10. ✅ Command-line interface for experiments
11. ✅ Sensitivity analysis and conclusion-stability measurement
12. ✅ Full reproducibility documentation

**Scientific Deliverables:**
1. ✅ Calibration fit quality assessment (KPI1)
2. ✅ Conclusion stability measurement (KPI2)
3. ✅ Independent validation (KPI3)
4. ✅ Safety metrics (KPI4, KPI5)
5. ✅ Analysis of calibration-to-conclusion sensitivity
6. ✅ Documentation of AV approach trade-offs
7. ✅ Final project report with reproducibility evidence

**Process Requirements:**
1. ✅ Git version control
2. ✅ Smoke tests before expensive experiments
3. ✅ Acceptance gates after each phase
4. ✅ Separation of raw/processed/results data
5. ✅ Comprehensive logging (config, seed, versions, timestamps)

---

### Out of Scope

**Explicitly Excluded:**
1. ❌ Real-world deployment or hardware testing
2. ❌ Multi-agent reinforcement learning for AV control
3. ❌ Detailed emission or fuel consumption modeling (unless SUMO native)
4. ❌ Economic cost-benefit analysis
5. ❌ Human factors or acceptance studies
6. ❌ Legal or regulatory compliance analysis
7. ❌ Network optimization or signal timing design
8. ❌ Public transit or multi-modal transportation
9. ❌ Weather or environmental condition modeling
10. ❌ Cybersecurity or adversarial attack scenarios

**Optional/Nice-to-Have (Not Required for Acceptance):**
1. 🔶 GUI for visualization (CLI sufficient for acceptance)
2. 🔶 TAPASCologne dataset (NGSIM I-80 is primary; TAPASCologne optional)
3. 🔶 More than 3 calibration alternatives (3 is minimum)
4. 🔶 Additional AV penetration levels beyond 0/25/50/75/100
5. 🔶 Real-time visualization during simulation
6. 🔶 Advanced statistical analysis beyond required KPIs
7. 🔶 Publication-ready figures (basic plots sufficient)

**Deferred to Future Work:**
1. 📅 Comparison with other simulation platforms (VISSIM, Aimsun)
2. 📅 Machine learning surrogate models
3. 📅 Large-scale network (city-wide) simulation
4. 📅 Mixed-autonomy platooning strategies
5. 📅 Connected vehicle (V2V/V2I) communication detail beyond fault injection

---

## Acceptance Gates

### Gate 1: Dataset & Baseline (End of Phase 2)

**Requirements:**
- [ ] NGSIM I-80 dataset procured and documented
- [ ] Held-out validation split defined and isolated (never used in calibration)
- [ ] SUMO network created for primary corridor
- [ ] Baseline (0% AV) simulation runs successfully
- [ ] Smoke tests pass: 5 simulation runs with different seeds complete without crashes
- [ ] Directory structure established (raw data / processed data / results separated)
- [ ] Git repository initialized with all code version-controlled

**Evidence Required:**
- `data/datasets/ngsim_i80/README.md` — dataset documentation
- `data/datasets/holdout_split_log.md` — validation split definition
- `results/baseline/smoke_test_log.md` — smoke test results (5 runs, logs, no crashes)
- Git commit log showing version control

**Exit Criteria:**
✅ All requirements checked
✅ Smoke tests: PASSED (not BLOCKED, not NOT RUN)
✅ No fabricated data or results

**If Gate 1 Fails:** Do not proceed to calibration. Fix issues and re-test.

---

### Gate 2: Calibration Framework (End of Phase 5)

**Requirements:**
- [ ] Calibration framework implemented (Python + SUMO/TraCI)
- [ ] At least 3 alternative calibration parameter sets defined and documented
- [ ] Each calibration runs successfully on training data
- [ ] Calibration fit quality (KPI1) measured for all 3 calibrations
- [ ] Each calibration achieves KPI1 ≥ 70 (or user-approved threshold)
- [ ] Parameter ranges scientifically justified in documentation
- [ ] CLI interface operational for running calibrations

**Evidence Required:**
- `src/calibration/README.md` — calibration framework documentation
- `config/calibration/calibration_sets.json` — parameter definitions
- `docs/calibration/parameter_justification.md` — scientific justification
- `results/calibration/fit_quality_log.md` — KPI1 scores for all calibrations (real results, not fabricated)

**Exit Criteria:**
✅ All 3 calibrations meet KPI1 threshold
✅ Fit quality scores are real (not invented)
✅ Calibrations are distinct (not trivial variations)

**If Gate 2 Fails:** Do not proceed to AV experiments. Adjust calibration approach or thresholds (with user approval).

---

### Gate 3: AV Modeling (End of Phase 8)

**Requirements:**
- [ ] AV Approach A implemented and documented
- [ ] AV Approach B implemented and documented
- [ ] Trade-offs between Approach A and B documented
- [ ] All 5 AV penetration levels (0%, 25%, 50%, 75%, 100%) configured
- [ ] End-to-end simulation test passes: one full run per (calibration × AV approach × AV level)
- [ ] No simulation crashes or undefined behavior
- [ ] Output logs structured and parseable

**Evidence Required:**
- `src/av_models/approach_a/README.md` — Approach A documentation
- `src/av_models/approach_b/README.md` — Approach B documentation
- `docs/av_models/approach_comparison.md` — trade-off analysis
- `config/av_scenarios/*.json` — AV penetration configurations
- `results/experiments/gate3_endtoend_test.md` — end-to-end test results (real logs)

**Exit Criteria:**
✅ Both AV approaches implemented
✅ End-to-end test: PASSED (not BLOCKED, not NOT RUN)
✅ No crashes across test scenarios

**If Gate 3 Fails:** Do not run full experiment matrix. Fix AV implementation or configuration issues.

---

### Gate 4: Full Analysis & Validation (End of Phase 14)

**Requirements:**
- [ ] Full experiment matrix executed (all calibrations × AV approaches × AV levels × seeds)
- [ ] All 5 KPIs measured:
  - [ ] KPI1: Calibration fit quality ≥ 70
  - [ ] KPI2: Conclusion stability ≥ 60
  - [ ] KPI3: Independent data agreement ≥ 70%
  - [ ] KPI4: Safe-recovery success rate ≥ 95%
  - [ ] KPI5: Safety violations ≤ 110% of baseline
- [ ] Independent validation on held-out data complete
- [ ] Sensitivity analysis report complete with all findings
- [ ] No held-out data used in calibration (verified)
- [ ] All results documented with logs, configs, seeds, timestamps

**Evidence Required:**
- `results/experiments/experiment_matrix.md` — full matrix execution log
- `results/calibration/fit_quality_log.md` — KPI1 (all calibrations)
- `results/analysis/stability_scores.md` — KPI2
- `results/validation/agreement_scores.md` — KPI3
- `results/experiments/safety_log.md` — KPI4
- `results/experiments/violation_log.md` — KPI5
- `results/validation/validation_report.md` — held-out validation
- `results/analysis/sensitivity_report.md` — sensitivity analysis

**Exit Criteria:**
✅ All KPIs meet thresholds (or documented exceptions with user approval)
✅ All results are real (not fabricated)
✅ Held-out data integrity verified
✅ Sensitivity analysis addresses research question

**If Gate 4 Fails:**
- **If KPI fails:** Document failure, analyze causes, report findings (project still valid research outcome)
- **If data integrity issue:** STOP, investigate, correct, re-run affected experiments
- **If results fabricated:** REJECT all results, restart from last valid gate

---

## Summary Table

| Gate | Phase | Focus | Key Deliverable | Critical KPIs |
|------|-------|-------|-----------------|---------------|
| Gate 1 | 0-2 | Dataset & Baseline | Smoke tests pass | None (smoke test only) |
| Gate 2 | 3-5 | Calibration Framework | 3 calibrations run | KPI1 (all ≥ 70) |
| Gate 3 | 6-8 | AV Modeling | End-to-end test | None (functionality test) |
| Gate 4 | 11-14 | Analysis & Validation | Full results | KPI1-5 (all thresholds) |

---

## Notes

1. **Gate Failures Are Acceptable Research Outcomes:** If KPIs fail at Gate 4, this is valid scientific evidence (e.g., "conclusions are highly unstable"). Document and report findings honestly.

2. **Process Failures Are Not Acceptable:** Fabricated data, use of held-out data in calibration, or crashes must be corrected before proceeding.

3. **User Approval Required for Threshold Changes:** If a KPI threshold proves unrealistic during implementation, seek user approval before modification. Never change thresholds after seeing results.

4. **Evidence Files Must Exist:** All listed evidence files must contain real data (logs, metrics, configurations). Missing or empty files constitute gate failure.

5. **Smoke Tests vs Acceptance Tests:**
   - **Smoke tests** (Gate 1, 3): Verify basic functionality, no crashes
   - **Acceptance tests** (Gate 2, 4): Verify scientific quality, KPI thresholds met
