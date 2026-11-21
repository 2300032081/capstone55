# Held-Out Split Definition

This definition records the configured rules for selecting calibration and
held-out validation data. Calibration uses the calibration partition.
Independent validation uses the held-out partition.

| Dataset | Selection rule | Seed | Target held-out fraction |
| --- | --- | --- | --- |
| `ngsim_i80` | Sort timestamps by `Global_Time`. Use the timestamp at zero-based position floor(0.75 × row count) as the cutoff. Hold out all rows at or after that timestamp. If the cutoff is the first timestamp, advance to the second distinct timestamp. Store row IDs in the original processed order. | 42 (recorded, no random sampling) | 25% of rows, subject to rounding and timestamp groups |
| `pems` | Sample whole detector stations from the distinct station IDs in first-appearance order. Hold out all rows from the selected stations and use the remaining stations for calibration. Hold out floor(0.25 × station count) stations, with a minimum of one. | 42 (Python random sampling) | 25% of stations, subject to rounding and the minimum |
| `sumo_example` | No empirical holdout. Use the synthetic dataset for pipeline checks. | N/A | N/A |

NGSIM uses a chronological split to evaluate agreement on later observations.
PeMS holds out entire stations to evaluate agreement at locations excluded from
calibration. For PeMS, reproducibility depends on keeping the input station
order fixed. The actual percentage of held-out PeMS rows depends on the volume
of data at the selected stations.

Each empirical split requires at least two distinct timestamps or stations,
respectively, and rejects missing partition keys. The preprocessing step
records the selected IDs, seed, and split metadata
in each empirical dataset's `split_manifest.json`. The current checkout
contains no empirical split manifests, so the actual cutoff and station IDs
remain unverified.

Regenerate any NGSIM split manifests produced before the chronological
row-ID and timestamp-group fix. Verify the regenerated manifest against the
processed observations before running empirical calibration.
