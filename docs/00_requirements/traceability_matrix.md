# Requirements Traceability Matrix — ROBO-28

**Date:** 2026-10-25

This matrix maps each requirement ID to its planned implementation phase (0-17) and evidence artifact path.

## Phase Mapping Legend
- **Phase 0-2:** Setup & Dataset Procurement
- **Phase 3-5:** Calibration Framework
- **Phase 6-10:** AV Modeling & Experiments
- **Phase 11-14:** Analysis & Validation
- **Phase 15-17:** Documentation & Finalization

---

## Objectives (O1-O5)

| Req ID | Requirement | Phase | Evidence File |
|--------|-------------|-------|---------------|
| O1 | Week 1-2: Dataset procurement and baseline simulation setup | 0-2 | `docs/00_requirements/verification_log.md` |
| O2 | Week 3-4: Calibration framework implementation | 3-5 | `docs/calibration/calibration_verification.md` |
| O3 | Week 5-6: AV behavior modeling and simulation experiments | 6-10 | `results/experiments/experiment_log.md` |
| O4 | Week 7-8: Analysis of calibration-to-conclusion sensitivity | 11-14 | `results/analysis/sensitivity_analysis.md` |
| O5 | Week 9-12: Documentation and final deliverables | 15-17 | `reports/final_report.md` |

---

## Non-Technical Requirements (NT1-NT5)

| Req ID | Requirement | Phase | Evidence File |
|--------|-------------|-------|---------------|
| NT1 | All code and documentation version-controlled in Git | 0 | `docs/00_requirements/git_verification.md` |
| NT2 | Reproducible results with documented random seeds and versions | 0-17 | `docs/reproducibility/reproducibility_log.md` |
| NT3 | Separation of raw data, processed data, and results directories | 0 | `docs/00_requirements/directory_verification.md` |
| NT4 | Calibration parameter ranges documented with scientific justification | 3-5 | `docs/calibration/parameter_justification.md` |
| NT5 | Independent validation using held-out data | 11-14 | `results/validation/holdout_validation.md` |

---

## Key Performance Indicators (KPI1-KPI5)

| Req ID | Requirement | Phase | Evidence File |
|--------|-------------|-------|---------------|
| KPI1 | Calibration fit quality: minimum score on 0-100 rubric | 5 | `results/calibration/fit_quality_log.md` |
| KPI2 | Conclusion stability: minimum score on 0-100 rubric | 14 | `results/analysis/stability_scores.md` |
| KPI3 | Independent data agreement: percentage as defined | 14 | `results/validation/agreement_scores.md` |
| KPI4 | Safe-recovery success rate: percentage as defined | 10 | `results/experiments/safety_log.md` |
| KPI5 | Safety-envelope violations: count/rate as defined | 10 | `results/experiments/violation_log.md` |

---

## Deliverables (D1-D7)

| Req ID | Requirement | Phase | Evidence File |
|--------|-------------|-------|---------------|
| D1 | Dataset procurement and validation documentation | 2 | `data/datasets/procurement_report.md` |
| D2 | Calibration framework with at least 3 alternative calibrations | 5 | `src/calibration/README.md` |
| D3 | Two AV behavior modeling approaches (A and B) implemented | 8 | `src/av_models/README.md` |
| D4 | Simulation experiment matrix executed with logged results | 10 | `results/experiments/experiment_matrix.md` |
| D5 | Sensitivity analysis report with AC-1 through AC-4 criteria | 14 | `results/analysis/sensitivity_report.md` |
| D6 | Independent validation results on held-out data | 14 | `results/validation/validation_report.md` |
| D7 | Final project report with all findings and reproducibility documentation | 17 | `reports/final_report.md` |

---

## Acceptance Gates (GATE1-GATE4)

| Req ID | Requirement | Phase | Evidence File |
|--------|-------------|-------|---------------|
| GATE1 | Dataset procured, baseline simulation verified, smoke tests pass | 2 | `docs/gates/gate1_checklist.md` |
| GATE2 | Calibration framework operational, at least 3 calibrations run successfully | 5 | `docs/gates/gate2_checklist.md` |
| GATE3 | Both AV approaches implemented, end-to-end simulation test passes | 8 | `docs/gates/gate3_checklist.md` |
| GATE4 | Full experiment matrix complete, all KPIs measured, validation on held-out data complete | 14 | `docs/gates/gate4_checklist.md` |

---

## AV Penetration Levels (AV_LEVEL_0 through AV_LEVEL_100)

| Req ID | Requirement | Phase | Evidence File |
|--------|-------------|-------|---------------|
| AV_LEVEL_0 | Baseline: 0% AV penetration (human-only traffic) | 6 | `config/av_scenarios/av_0pct.json` |
| AV_LEVEL_25 | Low penetration: 25% AV in traffic mix | 7 | `config/av_scenarios/av_25pct.json` |
| AV_LEVEL_50 | Medium penetration: 50% AV in traffic mix | 8 | `config/av_scenarios/av_50pct.json` |
| AV_LEVEL_75 | High penetration: 75% AV in traffic mix | 9 | `config/av_scenarios/av_75pct.json` |
| AV_LEVEL_100 | Full automation: 100% AV (AV-only traffic) | 10 | `config/av_scenarios/av_100pct.json` |

---

## AV Modeling Requirements

| Req ID | Requirement | Phase | Evidence File |
|--------|-------------|-------|---------------|
| AV_APPROACH_A | Implement AV Approach A with documented trade-offs | 6-8 | `src/av_models/approach_a/README.md` |
| AV_APPROACH_B | Implement AV Approach B with documented trade-offs | 6-8 | `src/av_models/approach_b/README.md` |
| AV_TRADEOFF_DOC | Document trade-offs between Approach A and Approach B | 8 | `docs/av_models/approach_comparison.md` |

---

## Validation Requirements

| Req ID | Requirement | Phase | Evidence File |
|--------|-------------|-------|---------------|
| INDEPENDENT_ORACLE | Implement independent oracle for validation | 11-13 | `src/validation/oracle.py` |
| HOLDOUT_SPLIT | Maintain held-out data split never used in calibration | 2 | `data/datasets/holdout_split_log.md` |

---

## Dataset Requirements

| Req ID | Requirement | Phase | Evidence File |
|--------|-------------|-------|---------------|
| DATASET_NGSIM | NGSIM I-80 dataset as primary analysis corridor | 1-2 | `data/datasets/ngsim_i80/README.md` |
| DATASET_TAPAS | TAPASCologne dataset (optional additional corridor) | 1-2 | `data/datasets/tapas_cologne/README.md` |
| DATASET_SUMO_EXAMPLE | SUMO example network for smoke testing | 0-1 | `data/datasets/sumo_example/README.md` |

---

## Interface Requirements

| Req ID | Requirement | Phase | Evidence File |
|--------|-------------|-------|---------------|
| CLI_INTERFACE | Command-line interface for all experiments and calibrations | 3-5 | `src/cli/README.md` |
| GUI_OPTIONAL | Optional GUI for visualization (not required for acceptance) | 11-14 | `src/gui/README.md` |

---

## Calibration Requirements

| Req ID | Requirement | Phase | Evidence File |
|--------|-------------|-------|---------------|
| MIN_3_CALIBRATIONS | Minimum 3 alternative calibration parameter sets, configurable count | 4-5 | `config/calibration/calibration_sets.json` |

---

## Coverage Statistics

- **Total Requirements:** 42
- **Objectives:** 5
- **Non-Technical:** 5
- **KPIs:** 5
- **Deliverables:** 7
- **Gates:** 4
- **AV Levels:** 5
- **Other Technical:** 11

---

## Notes

1. Evidence files are placeholder paths; actual files will be created as requirements are implemented.
2. All evidence files must contain verifiable data (logs, metrics, screenshots, code) not fabricated results.
3. Phase numbers are approximate and may shift based on actual implementation progress.
4. This matrix will be updated as requirements are refined during implementation.
