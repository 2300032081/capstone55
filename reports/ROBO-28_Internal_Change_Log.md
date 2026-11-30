# ROBO-28 Internal Change Log

25 November 2026. Semester VII, Capstone Project I. Internal record for the project team.

## Report revisions

| Location | Change |
| --- | --- |
| Cover, title, declaration, certificate and identity | Standardised the title, canonical project ID, programme, department, faculty roles, B55 batch, course and academic year. Retained the four-student roster and signature fields. |
| Abstract and Project at a Glance | Replaced the abstract with a 250–350 word evidence-based account and updated the workflow visual with measured CP1 results and the Semester VIII extension. |
| Chapters 1–4 | Aligned the mandate and official objectives, preserved diary requirements, added portal mappings and all six KPI definitions, and expanded design and simulation assurance. |
| Chapters 5–7 | Added the live reference procedure, independent archive oracle and measured execution time. Preserved run identities and restored the eight prescribed Chapter 7 headings. Added observed versus simulated flow and speed plots and the archived TPE trial progression. |
| Chapters 8–10 | Added the prescribed impact matrix, review and change records, and the Semester VIII programme and D1–D7 dispositions. |
| Appendices A–I | Expanded objective traceability, requirements acceptance, test and evidence registers, operating instructions, individual diary attribution, formal verification fields and responsible AI disclosure. |
| Formatting | Retained original Word styles and logos. Revised cover section boundaries, heading numbering and captioned tables. Rebuilt the three Word indices and exported a searchable PDF. |

## Technical verification

- All six frozen artefacts matched when running `python scripts\verify_frozen.py`.
- `python scripts\check_report_numbers.py` matched the archived results.
- The focused reference suite `python -m pytest tests\unit\test_av_models.py tests\unit\test_ngsim_boundary.py -q -rs` returned **30 passed**. Evidence E-CP1-TEST-001 is in [targeted-tests.log](cp1_reference_evidence/targeted-tests.log).
- `python reports\cp1_reference_evidence\verify_reference.py` executed one SUMO 1.27.1 TraCI ACC reference case using seed 45 and the pre-existing calibrated inputs. All nine checks passed. The run took 264.95 s and recorded 513 AV and 1,539 human assignments, 9,600 steps and 1,993 completed trip records. Trip attributes, traffic metrics and safety telemetry matched the archived oracle. See [verification.json](cp1_reference_evidence/run_20261125T151733378280Z/verification.json) and [execution.log](cp1_reference_evidence/execution.log).
- The 84.88/100 score, 1,990-trip calibrated replay and historical release evidence came from separate archives. Reference verification did not rerun Optuna or use holdout data. Peak process memory was not measured in the fresh run.
- The earlier I-80 gate outcome remains 11 passed and 4 failed. The exploratory US-101 v2 protocol remains blocked before simulation. No CP2 evaluation was executed in this revision.

## Academic records

- The four student identities, B55, course code, sections, guide and Head of Department were retained. The approved source materials identify ROBO-28. A separate numeric KLCAP use-case ID and formal team number were not verified. These fields and the secondary filename convention remain subject to university records.
- CP1 signed closure is recorded from the team statement. The available diary copies do not contain the signed gate sheets. Collect the original signed G0, R1 and PDR evidence, signed declarations and certificate for the final academic package.
- The diary verifies individual work packages at the activity level. It does not establish individual authorship for each implementation artefact or supply signed personal reflections. Appendix G retains the required verification and reflection fields.
- The institutional similarity report and final CP2 review decisions are separate records. No similarity percentage or external approval was inferred.


## Final export checks

- The DOCX and searchable PDF were refreshed in Word. The PDF contains 69 pages. The abstract contains 289 words. The audit found 97 automatic heading entries, ten chapters, Appendices A–I and zero out-of-page text rectangles.
- The two identity pages carry no page numbers. Roman numbering begins at the declaration and Chapter 1 begins at Arabic page 1. Word regenerated the table of contents and both caption lists for the delivered pagination.
- The fresh CP1 fixture reproduced ten critical time-to-collision events over 951.95 vehicle-km. These are distinct from the five archived human-driver audit events. The functional output oracle passed and the zero-event safety acceptance target remains unmet.

## Targeted contribution and KPI revision

The main CP1 report was revised in place at the document level. The cover, academic identity, chapters, figures, objective allocation and frozen criteria were preserved. The contribution updates are in the preliminary section, Table 1.3, Sections 4.3, 5.1 and 9.5, and Appendix G. The KPI changes are in Table 3.7, Chapters 6–8 and 10, and Appendices A, B and D. Word refreshed the three indices before PDF export.

The Week 6 diary and review materials support named technical design and work-package activity, but the review matrix uses unmapped S1–S4 role slots. Git shows a single author identity, which is insufficient to distribute code authorship across four people. The report identifies the activity and its module context separately. Personal reflections and guide sign-off remain signature fields. Work-package assignments for completed code and individual test runs require team-confirmed records if the team wants to attribute those artefacts in a later submission.

With the project venv active, `python reports\cp1_reference_evidence\check_kpi_archive.py` reconciled the saved calibration, holdout decision, recovery and safety artefacts. The output is `reports/cp1_reference_evidence/kpi_archive_verification.json`. `python -m pytest tests\unit\test_acceptance_kpis.py -q -rs` returned **3 passed**. The raw data and consumed holdout were not opened, and no SUMO, O3–O5 or v2 experiment ran. All six frozen files verified intact.

KPI-1 lacks a comparable official O2 baseline. KPI-2 has a verified 84.88/100 automated composite, with official rubric equivalence unestablished. KPI-3 has no newly eligible independent baseline and the historical failure remains recorded. KPI-4 recovery was re-scored from 18 saved traces and retains its uncertainty. KPI-5 remains unmeasured without an agreed operating range and paired nominal commands and speeds. The fresh KPI-6 reference telemetry records ten human-driver TTC events, separate from the five historical human-driver audit events.

