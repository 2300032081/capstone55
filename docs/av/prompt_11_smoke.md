# Prompt 11 matrix smoke verification

The two-cell synthetic smoke run passed. It used Approach A, seed 1, and
the highest-fitting standard calibration from Prompt 9. Each run lasted
650 seconds, with a 350-second measurement window after warm-up.

| AV penetration | Throughput (veh/h) | Mean trip time (s) | Mean speed (m/s) | SUMO collision events |
| ---: | ---: | ---: | ---: | ---: |
| 0% | 1460.57 | 77.40 | 3.14 | 0 |
| 100% | 1265.14 | 71.02 | 2.10 | 0 |

Both cells have valid SUMO outputs and distinct metric vectors. A repeat
of the smoke command reused both cells after verifying their input and
output hashes. Sample standard deviations and confidence intervals are
unavailable with one seed. The single-lane analytical capacity oracle
does not cover the synthetic merge. These smoke results cannot establish
a penetration trend or real-world performance or safety.

The full synthetic design has **150 cells** from five selected standard
calibrations, two approaches, five penetration levels, and three matched
seeds. The planned full horizon is 3,600 seconds per cell. The conservative
estimate with one retry reserved per cell is approximately **4.4 hours and
15.2 GB**, extrapolating from earlier short runs. Actual runtime and
storage will vary with traffic and the number of retries.

The smoke test and cost estimate were presented before the user approved
the full run. See the [full matrix verification](prompt_11_verification.md).

- [Smoke matrix manifest](../../results/sumo_example/matrix/smoke/matrix.json)
- [Cell and metrics table](../../results/sumo_example/matrix/smoke/cells.csv)
- [Summary statistics](../../results/sumo_example/matrix/smoke/summary.json)
- [Failure log](../../results/sumo_example/matrix/smoke/failures.json)
- [Full matrix configuration](../../configs/experiments/matrix.yaml)
