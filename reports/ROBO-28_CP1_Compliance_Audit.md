# ROBO-28 CP1 Compliance Audit

25 November 2026. Assessed against the official ROBO-28 portal PDF and the KL University Cluster A Software Systems Engineering report template. This is an internal audit of the Semester VII report and evidence. Technical verification and academic sign-off have separate evidence.

## Portal objective and evidence status

| Item | Phase and disposition | Report location | Evidence |
| --- | --- | --- | --- |
| O1 observed-data traffic calibration | VII implementation completed | 1.6, 5.4–5.5, 7.4, Appendix A | E-DATA-001, E-CAL-001, E-CAL-002 |
| O2 AV reference | VII implementation completed. Fixed one-protocol reference verified | 5.9, 6.3, 7.2–7.4, Appendices B and I | E-AV-001, E-CP1-REF-001, E-CP1-TEST-001 |
| O3 alternative calibrations | VIII formal work planned | 1.6, 4.1, 10.6, Appendix A | E-DOC-002 and portal specification |
| O4 robustness and integration | VIII formal work planned | 1.6, 4.3, 10.6, Appendix A | E-DOC-002 and portal specification |
| O5 independent acceptance | VIII formal work planned | 3.9, 6.9, 10.6, Appendix A | Gate and test plans. E-VAL-001 holds historical evidence. |
| FR-1 input validation | VII implemented for NGSIM I-80 | 3.2, 5.4, 6.4, Appendix B | T-01, E-DATA-001 |
| FR-2 reference and oracle | VII run passed in fixed scope | 3.2, 5.9, 6.3, Appendix B T-06 | E-CP1-REF-001 |
| FR-3 isolated alternatives | VIII planned | 3.2, 4.1, Appendix B | E-DOC-002, T-07 plan |
| FR-4 robustness interfaces and evidence | VIII planned | 3.2, 4.4, Appendix B | E-DOC-002, T-08 plan |
| FR-5 simulator and interfaces | VII reference scope verified | 3.2, 4.4, 6.3, Appendix B | T-02/T-05/T-06, E-DATA-002, E-CP1-REF-001 |
| FR-6 complete system | VIII planned | 3.2, 10.6, Appendix B | T-09 plan |
| FR-7 NT-1 detection and recovery | VIII planned | 3.2, 6.7–6.9, Appendix B | NT-1 plan |
| NFR-1 performance | VII observed runtimes; VIII matched resource and acceptance tests | 3.3, 6.5, 7.7 | E-CAL-001, E-CP1-REF-001 |
| NFR-2 reliability and recovery | VII deterministic replay and reference repeat; VIII recovery checks | 3.3, 6.3, 6.7 | E-DEMO-001, E-CP1-REF-001; NT campaign plan |
| NFR-3 domain assurance | VII control assumptions recorded; VIII envelope campaign planned | 3.3, Table 4.6, Table 6.3 | Controller and safety envelope settings |
| NFR-4 evidence quality | VII measured NGSIM comparisons and oracle. HIL/independent technical review not established | 3.3, 4.6, 6.9 | E-DATA-001, E-CP1-REF-001 |
| NFR-5 maintainability | VII versioned configuration, unit tests and setup records | 3.3, 5.7, Appendix E | E-CP1-TEST-001, frozen verifier and setup guide |
| NFR-6 operability | VII operation and replay documented; VIII recovery procedure verification | 3.3, 5.8–5.9, 6.7, Appendix I | E-DEMO-001, E-CP1-REF-001 |
| AC-1 representative independent traffic | VIII final criterion; CP1 run is calibration-side | Table 3.6, Appendix B | Historical I-80 held-out agreement 0/2 in both arms |
| AC-2 boundary/failure | VIII full campaign planned | Tables 3.6 and 6.3 | CP1 lane-bin counterexample and documented fixture plans |
| AC-3 independent acceptance | VIII final criterion; CP1 independently specified run oracle only | Table 3.6, Appendix B | E-CP1-REF-001; independent reviewer/HIL evidence remains outstanding |
| AC-4 frozen envelope | VII fixed reference workload; VIII matched reference/candidate envelope and cost | Tables 3.6–3.7, 7.7 | SUMO 1.27.1, 960 s, 0.1 s step, seed 45 and local cost record |
| KPI-1 conclusion stability | Official O2 baseline unestablished; archived scores 70.33 and 68.62 | Table 3.7, 7.4, Appendix B | E-VAL-001. Two-rater and anchored-rubric evidence absent. |
| KPI-2 calibration fit | Automated result 84.88/100. Portal rubric equivalence and +5 comparison unestablished | Table 3.7, 7.4, Appendix B | E-CAL-001. Comparable official-rubric baseline, rater agreement and required approval outstanding. |
| KPI-3 independent agreement | Archived 0/2 versus 0/2. Resource exception unverified | Table 3.7, Appendix B | E-VAL-001. Consumed holdout is ineligible for reuse. |
| KPI-4 safe recovery | Archived 0/9 versus 7/9. Point estimate meets +3 pp; not statistically established | Table 3.7, Appendix B | E-VAL-001. 95% interval −2.90 to +98.05 pp. |
| KPI-5 normalized tracking RMSE | Official measure and O2 reference unmeasured | Table 3.7, Appendix B | Define approved tracking signal and operating range before comparison. |
| KPI-6 safety-envelope count | Archived five events do not meet zero. All five under human control; two unresolved | Table 3.7, Appendix B | E-VAL-001. Formal VIII guardrail evaluation outstanding. |
| NT-1 through NT-5 | VIII formal campaign scheduled | Table 6.3 and Appendix B | Approved scenario descriptions and planned fixture, detection, response and recovery evidence. Archived preliminary fault evidence has narrower scope. |
| D1–D7 | D1 and reference scope of D2 documented. Final project artefacts scheduled for VIII | Table 10.2, Appendices D–I | Diary, reference run, test logs, plans and archived project artefacts |

## Cluster A document and administrative trace

| Template or check | Report location | Audit disposition |
| --- | --- | --- |
| A identity verification | Two title pages and Table 1.1 | ROBO-28, approved title, roster, batch and programme recorded. Separate numeric portal ID and formal team number were not verified. |
| B declaration | Preliminary pages | Wording restricted to the CP1 submission with student signature and date fields. |
| C certificate | Preliminary pages | CP1 wording and guide, HoD and examiner signature fields. No signatures generated. |
| D structured abstract | Preliminary pages | 250–350 words and five keywords. Run counts are attributed to distinct evidence. |
| E project objectives | Table 1.3 | Six prescribed columns and all five official objectives. Collective ownership reflects available records. |
| F outcomes and impact | Table 8.2 | Three prescribed dimensions and demonstrated simulation boundary. |
| G design comparison and G1 change register | Table 9.4, Appendix F | As-built design, reasons and evidence. Separate signed approvals are not available in the reviewed record. |
| H objective-to-evidence traceability | Appendix A | Official eight-column trace for O1–O5. |
| I review gate closure | Table 9.2 | All five scheduled gates. Team records CP1 closed; copies of signed gate records are outside the verified archive. |
| J release acceptance matrix | Appendix B | Portal FR and KPI criteria, outcomes, test index and evidence. |
| K architecture decisions | Table 4.4 | Repository ADRs listed with alternatives, rationale, risk and evidence. |
| L API/data/model asset register | Appendix E | Interfaces, lineage, configuration and locations. |
| M contributions | Preliminary roster, Section 9.5, Appendix G | Four diary-backed work-package records. Individual reflections and guide verification fields remain for their authors. |
| N evidence register | Appendix D | Evidence IDs and access status. Local raw and generated artefacts require workspace provisioning. |
| O responsible AI use | Appendix H | OpenAI Codex support, academic identity use and evidence verification disclosed. |
| Chapter and appendix structure | Chapters 1–10, Appendices A–I | CP1 implementation and CP2 plans mapped consistently. |
| Academic approvals and final defence | Preliminary pages, Chapter 9, Appendices F/G/H | Original signed gate records, academic signatures, similarity assessment and final CP2 defence remain separate institutional evidence. |


## Targeted revision evidence and disposition

| Item | Verified outcome and scope | Current report location |
| --- | --- | --- |
| WP1 – traffic modelling and data engineering | Jarajapu Indra Neel drafted requirements and the candidate dataset and compute plan. The diary assigned him the network and demand setup as a following task. The files establish the shared implementation. | Preliminary contribution matrix, 1.6, 4.3, 5.1, 9.5 and Appendix G |
| WP2 – calibration and optimisation | Veerla Kavyamrutha authored the trade-off matrix and owned the independent-data availability risk. The archived Optuna and scoring artefacts establish the shared calibration work. | Same contribution locations |
| WP3 – AV integration | Barla Venkata Vignesh Sree Charan set up SUMO, TraCI and Python and consolidated the architecture. Diaries also identify success criteria and O3 candidate selection. The TraCI implementation and test results are indexed at project level. | Same contribution locations |
| WP4 – verification, testing and reliability | Thota Naresh compiled the risk, constraints and standards records and owned the comparable-fit diversity risk. The replay, oracle and safety evidence are indexed at project level. | Same contribution locations |
| Individual reflections and guide verification | No member-authored or member-approved reflections or per-person implementation attestations were identified in the reviewed records. The internal follow-up is to collect them from each member and the guide. | Appendix G retains legitimate reflection and signature fields. |
| O3–O5 ownership | The diary assigns O3 compute and diversity risks to Sree Charan and Naresh, O3/O4 scheduling risk to Indra Neel and O5 data eligibility risk to Kavyamrutha. These are planned roles. Individual implementation ownership remains a team record. | 1.6, 9.5, Appendix G |
| KPI-1 | A single O2 profile cannot establish cross-profile stability. The archived 70.33 and 68.62 figures come from the automated matrix and lack portal-rubric equivalence. | 3.9, 7.7, Appendix B |
| KPI-2 | The saved component scores reproduce 84.54, 85.30 and 84.81 across seeds 42–44 and a mean of 84.88. No approved before-O2 anchor/rater record was found. The 89.88 CP2 threshold is conditional on adoption under the same approved measurement method. | 3.9, 7.4, 10.1, Appendix B |
| KPI-3 | Historical 0/2 vs. 0/2 reproduced from the reviewed report. Both I-80 windows are consumed and the proposed US-101 window is ineligible. No new independent scoring occurred. | 3.9, 7.7, Appendix B |
| KPI-4 | The read-only oracle reproduced 0/9 vs. 7/9 across 18 saved traces. Gain +77.78 pp met the point-estimate rule, with 95% interval −2.90 to +98.05 pp. The archived ten-second fallback test does not verify post-fault restoration. | 3.9, 6.7, 7.7, Appendix B |
| KPI-5 | Nominal ACC command and subsequent speed form a proposed paired signal. The evidence lacks paired nominal traces and an approved speed range. No lane-speed residual was substituted. | 3.9, 7.7, Appendix B |
| KPI-6 | Two distinct archive scopes. Historical calibrated 0% AV audit: four brake and one TTC event over 1,284.17 vehicle-km. Fresh seed-45 25% AV reference: ten TTC events over 951.95 vehicle-km, all involving human-driven subjects. A positive scoped count fails the applicable zero condition. Deterministic reproduction is a separate check. | 3.9, 7.4, Appendix B |
| Verification | E-CP1-KPI-001 passed its archive checks. Three focused unit tests passed. No new SUMO runs or raw-data reads. Frozen definitions passed integrity checks. | 6.4, 6.9, Appendices B and D |

