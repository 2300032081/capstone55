# Exploratory NGSIM v2 outcome

**BLOCKED before any SUMO run.** The historical US-101 reader decoded the full CSV before filtering each study interval. The proposed window, June 15, 2005, 08:21:00–08:32:00 PDT with the leading 0.1-second sample, was never selected or scored in either study. The access records therefore show disjoint scoring windows, but the proposed window cannot be certified unread under the frozen eligibility rule.

## Eligibility evidence

- The raw-source SHA-256 matched the provenance record and the archived US-101 protocols. The digest was `0a58056cf5947ee7e88247e4e1018f96053534ed9681778718e3db92b7a3c8f7`.
- Timestamp-only coverage found **6,601 of 6,601** expected 10 Hz timestamps, with zero missing or off-grid.
- The archived model freeze, scoring inputs, and vehicle types matched. The SUMO and netconvert executables were present.
- The preflight did not load observed speed or flow targets for the proposed window. Calibration and evaluation were not run, and the lane-speed hypothesis remains untested.

The initial preflight stopped during imports with `ImportError: DLL load failed while importing _libsumo: The specified procedure could not be found.` This was a Windows Arrow DLL compatibility fault when pandas or PyArrow was imported before libsumo. The initial attempt read no data and produced no result. The metadata-only preflight ran after the fix. [Environment limitation](../limitations.md) · [Access ledger](holdout_ledger.md)

The **v1 I-80 gate still failed**, with 11 passed and four failed checks. The earlier US-101 transfer gain was **100 percentage points**, and its disjoint replication gain was **0 percentage points**. Those historical studies are separate from the blocked exploratory protocol. [V1 gate archive](../../reports/ngsim_i80/v1_gate_result/acceptance_report.json) · [Transfer](../../results/ngsim_us101/cross_site/report.json) · [Replication](../../results/ngsim_us101/independent_replication/report.json)
