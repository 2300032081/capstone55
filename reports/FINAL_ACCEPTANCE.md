# ROBO-28 final acceptance

**Release gate failed.** The archived NGSIM I-80 evaluation recorded 11 passed, 4 failed, 0 blocked and 0 not run. The clean-room verification started from local revision `6eb41fe`. That revision did not include the uncommitted later prompts. No release tag was created. [I-80 acceptance report](ngsim_i80/acceptance_report.md) · [Checkout inventory](clean_room/checkout.log)

The committed checkout, the isolated working-tree candidate, and the earlier archived runs are reported separately. The clean-room copy used the installed Python 3.11.9 and SUMO 1.27.1, created a fresh `.venv`, and installed from `requirements.txt`. The pinned installer failed first on the committed checkout. Candidate verification copied the source tree and the original I-80 raw files into the temporary folder. It did not use the working tree's processed NGSIM data or simulation results. [Original setup log](clean_room/setup.log) · [Verified raw input hash](clean_room/raw_hash.log)

| Acceptance harness run | Passed | Failed | Blocked | Not run |
| --- | ---: | ---: | ---: | ---: |
| [I-80 with archived evidence](clean_room/i80_archived_replay.json) | 11 | 4 | 0 | 0 |
| [I-80 before providing the archive](clean_room/fresh_ngsim_i80_acceptance.json) | 6 | 0 | 9 | 0 |
| [PeMS without dataset inputs](clean_room/fresh_pems_acceptance.json) | 7 | 0 | 8 | 0 |
| [Synthetic example before the completed pipeline run](clean_room/fresh_sumo_example_acceptance.json) | 7 | 0 | 8 | 0 |
| [Synthetic example after the completed pipeline run](clean_room/synthetic_post_pipeline_acceptance.json) | 7 | 0 | 8 | 0 |

## Passed

| Requirement or test | Evidence |
| --- | --- |
| Candidate dependency installation and consistency | [Installation log](clean_room/candidate_resolved_install.log), [pip check](clean_room/candidate_pip_check.log) |
| Candidate environment and frozen definitions | [Environment](clean_room/fresh_environment.log), [Frozen files](clean_room/fresh_frozen.log) |
| Final candidate test suite | 305 passed, 0 failed and 0 skipped. Pytest emitted four warnings about unregistered markers. [Test log](clean_room/final_pytest.log), [JUnit results](clean_room/final_pytest.xml) |
| Synthetic dataset preparation, assets and smoke test | [Preparation](clean_room/fresh_sumo_example_prepare.log), [Assets](clean_room/fresh_sumo_example_validate-assets.log), [Smoke](clean_room/fresh_sumo_example_smoke-test.log) |
| NGSIM I-80 preparation, assets and smoke test | [Preparation](clean_room/fresh_ngsim_i80_prepare.log), [Assets](clean_room/fresh_ngsim_i80_validate-assets.log), [Smoke](clean_room/fresh_ngsim_i80_smoke-test.log) |
| I-80 data preparation reproducibility | Parquet, aggregate and provenance file hashes match the archive. Only the split manifest's creation time differs. [Hash comparison](clean_room/i80_prepare_hash_compare.log) |
| Replayed I-80 acceptance with archived evidence | All finding statuses and values matched the archive, including its four failures. [Comparison](clean_room/i80_acceptance_comparison.log), [Replay report](clean_room/i80_archived_replay.json) |
| Redirected dataset validation after the output fix | Synthetic and I-80 return ready. PeMS reports missing inputs and returns a blocked status. [Commands and exit codes](clean_room/redirect_checks.tsv) |
| Synthetic scratch and resumed execution | Both completed. The final resume reused every stage and all ten checkpoint hash maps matched. Baseline metrics, fit and parameters matched the earlier archive. The first resume rebuilt dependent checkpoints after the concurrent test run refreshed their shared sensitivity report. [Final scratch](clean_room/pipeline_final_scratch.log), [Final resume](clean_room/pipeline_final_resume.log), [Hash comparison](clean_room/pipeline_hash_compare.log) |
| Independent short runs of the three SUMO configs shipped with the candidate | [I-80](clean_room/fresh_i80_sumocfg.log), [Synthetic](clean_room/fresh_example_sumocfg.log), [Test fixture](clean_room/fresh_mini_sumocfg.log) |
| NT1, NT2, NT3, NT4, NT5 and the leakage guard | [I-80 negative-test report](ngsim_i80/negative_tests.log), [Leakage evidence](ngsim_i80/leakage.log) |
| Archived I-80 KPI1 and KPI4 | Calibration fit 84.88 out of 100 and safe-recovery gain of 77.78 percentage points. [I-80 KPI table](tables/i80_kpis.md) |

| Deliverable | Evidence present |
| --- | --- |
| D1 Dataset procurement | [Provenance](../docs/data_provenance.md) |
| D2 Calibration framework | [Confirmed calibrations](tables/i80_calibrations.md) |
| D3 Two AV approaches | [Model trade-offs](../docs/av/tradeoff_A_vs_B.md) |
| D4 Logged experiment matrix | [Paired AV effects](tables/i80_av_effects.csv) |
| D5 Sensitivity and acceptance report | [I-80 acceptance](ngsim_i80/acceptance_report.md) |
| D6 Independent validation results | [Held-out validation](../docs/calibration/ngsim_i80_heldout_validation.md) |
| D7 Final report and reproducibility | [Research report](final_report.md), [Reproducibility](../docs/reproducibility.md) |

## Failed

| Requirement or test | Cause |
| --- | --- |
| Committed checkout setup | The original `contourpy==1.4.0` requires Python 3.12. Candidate attempts also exposed unavailable `fonttools==4.57.1` and `greenlet==4.0.1` pins. [Setup failure](clean_room/setup.log), [First candidate retry](clean_room/candidate_install.log), [Greenlet retry](clean_room/candidate_greenlet_install.log) |
| Committed checkout completeness | Prompt 10–16 source files are present in the working tree beyond the committed revision. [Checkout inventory](clean_room/checkout.log) |
| Initial candidate test run | Five failed and 300 passed. This diagnostic used the pre-existing interpreter while the fresh dependency installation retried. The synthetic pipeline expected a previous sensitivity report, and two subprocess tests depended on an absolute checkout path and venv name. An early CLI sweep started before package installation finished. The fresh rerun supersedes that sweep. [Initial test log](clean_room/candidate_pytest.log), [Fresh CLI sweep](clean_room/fresh_checks.tsv) |
| Fresh suite after the pipeline-plan fix | 303 passed and two failed on the test subprocess's hard-coded interpreter. [Fresh suite before test portability fix](clean_room/fresh_pytest.log) |
| Initial scratch pipeline | Sensitivity report absent from a clean checkout. Dependent stages were blocked. [Initial state](clean_room/pipeline_scratch_state.json) |
| Initial redirected dataset validation | Windows code-page output could not encode the Unicode readiness markers. [Original validation log](clean_room/fresh_sumo_example_validate.log) |
| Archived I-80 KPI2 | CACC 70.33 and TraCI ACC 68.62 out of 100 against 80. |
| Archived I-80 KPI3 and AC3 | Calibrated and baseline agreement both 0%, against a 3 percentage point gain target. |
| Archived I-80 KPI5 | At least five simulated safety-envelope violations against a zero-event target. |

## Blocked

| Requirement or test | Cause |
| --- | --- |
| PeMS preparation, assets, smoke test and acceptance | Raw detector data and validated network, route and configuration files are absent. The project scope uses NGSIM for empirical work. [PeMS validation](clean_room/fresh_pems_validate-assets.log), [PeMS acceptance](clean_room/fresh_pems_acceptance.json) |
| Fresh I-80 acceptance evidence | The fresh harness ran, but the isolated checkout lacked the archived calibration, validation and AV evidence. The earlier archived I-80 findings remain the measured result. [Fresh harness](clean_room/fresh_ngsim_i80_acceptance.json) |
| Fresh synthetic acceptance evidence | The harness ran and identified missing acceptance inputs. The synthetic network serves pipeline verification. [Fresh harness](clean_room/fresh_sumo_example_acceptance.json) |
| Exploratory US-101 v2 | **BLOCKED** before any SUMO run. The historical reader decoded the full CSV before filtering, so the proposed window cannot be certified unread. The lane-speed hypothesis remains untested. The v1 gate failure stands. [V2 outcome](../docs/remediation/v2_outcome.md) |

## Not run

| Requirement or test | Reason or command |
| --- | --- |
| Interactive GUI sessions and recording | GUI version and CLI help were checked. Launch and recording remain pending. [Demo commands](../docs/demo.md) |
| Independent reviewer sign-off | The blank form awaits a reviewer. [Review packet](review_packet/README.md) |
| Release tag | The committed clean-setup and empirical release gates failed. |

## CLI gaps

The following commands are registered stubs and are reported as **NOT IMPLEMENTED**. `simulation validate`, `calibration evaluate`, `calibration compare`, `experiments status`, `evaluation stability`, `evaluation sensitivity`, `pipeline baseline` and `pipeline full`. Legacy documentation also lists the unregistered names `datasets register`, `datasets prepare`, `simulation batch`, `calibration status`, `experiments generate`, `evaluation compute-kpis` and `evaluation report`. The available workflows include `data prepare`, `calibration list` and `evaluation acceptance`. [Command results](clean_room/fresh_checks.tsv) · [Stub output](clean_room/stubs.tsv)

## Separate remediation

The historical US-101 transfer gain was 100 percentage points and the disjoint replication gain was 0 percentage points. [Transfer](../results/ngsim_us101/cross_site/report.json) · [Replication](../results/ngsim_us101/independent_replication/report.json)

- Replaced incompatible supporting package pins, removed the unused greenlet pin and added PyArrow for NGSIM preparation. The model, datasets and frozen scientific definitions were kept intact.
- Enabled the synthetic pipeline plans to regenerate the sensitivity gate and accounted for the estimated cost of that stage in the plans' budgets.
- Updated dataset readiness output for redirected Windows terminals. Made the CLI tests run in the executing checkout and moved experiment config validation ahead of reading saved calibration results.

Known scientific limitations are recorded in the research documentation. The comparison recording and independent sign-off remain external completion items. [Limitations](../docs/limitations.md) · [Demo](../docs/demo.md) · [Sign-off form](review_packet/sign_off.md)
