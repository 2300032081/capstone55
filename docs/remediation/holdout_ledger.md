# Holdout access ledger

**I-80 holdout: CONSUMED.** Exclude the entire partition from future tuning, selection and go/no-go decisions. The unused tail is 51.5 seconds versus 660 seconds required. Archived evidence may describe v1.

Each I-80 row below covers the same interval [1113438022600, 1113438682600) ms: 60 s warm-up and two 300 s scoring windows. A request followed by a read is one access. Times are UTC.

|Experiment / access log|Request / read UTC|Purpose|Outcome|
|---|---|---|---|
|validation/heldout_access.jsonl|2026-11-21T19:54:17.506292+00:00 / 2026-11-21T19:54:17.576192+00:00|Original closed-model evaluation|0/2 vs 0/2, zero gain|
|transfer_revision/37a99e12354a/observation_access.jsonl|2026-11-22T05:59:38.353503+00:00 / 2026-11-22T05:59:38.375605+00:00|Entry-only recheck after examining original results|1/2 vs 0/2, descriptive only|
|transfer_revision/f46183959c3e/observation_access.jsonl|2026-11-22T06:01:21.811162+00:00 / 2026-11-22T06:01:21.833599+00:00|Safe-entry recheck on previously examined windows|One agreement, one indeterminate; gain blocked|

Three recorded I-80 reads: one initial and two adaptive reuses, affecting both scoring windows each time. The rechecks read entry observations and compared against already examined targets. Separate matched-seed simulations are not independent accesses.

|US-101 experiment|UTC evidence|Observation window (epoch ms)|Purpose and outcome|
|---|---|---|---|
|cross_site|2026-11-22T06:11:04.639581+00:00 (protocol time; exact read time unavailable)|[1118848080000, 1118848740000)|Initial transfer; baseline 0/2, calibrated 2/2|
|independent_replication|2026-11-22T07:20:12.592008+00:00 (access log)|[1118847059900, 1118847720000)|Disjoint replication; both 0/2. Read includes a 0.1 s leading sample.|

Both US-101 windows are used. No logged adaptive reread of the same US-101 interval was identified. A complete count of unlogged reads cannot be established. Sources: results/ngsim_us101/{cross_site,independent_replication}/{protocol,report}.json and independent_replication/observation_access.jsonl. I-80 paths above are relative to results/ngsim_i80. Remaining-duration inventory: docs/calibration/ngsim_i80_transfer_revision.md records 3,440 remaining rows at 515 consecutive 10 Hz timestamps. The inventory had already examined coverage. The 51.5 seconds are unused for scoring; the amount eligible for future I-80 decisions is zero.

