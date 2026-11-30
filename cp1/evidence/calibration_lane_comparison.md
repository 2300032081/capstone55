# Calibration lane measurements

Confirmed profile, three matched simulation seeds averaged. Observed and simulated speed in m/s; flow in vehicles/hour at 350 m (five-minute counts multiplied by 12). Times are seconds after calibration episode start. Evidence: results\ngsim_i80\boundary_calibration\b7d2899906f5\report.json and its indexed FCD files. Only the recorded calibration interval was read.

| Lane | Window (s) | Observed speed | SUMO speed | Observed flow | SUMO flow |
|---|---|---:|---:|---:|---:|
| 1 | 60-360 | 16.96 | 19.40 | 1368 | 1308 |
| 1 | 360-660 | 18.88 | 21.36 | 1404 | 1380 |
| 1 | 660-960 | 15.34 | 17.72 | 1512 | 1536 |
| 2 | 60-360 | 7.89 | 9.30 | 1548 | 1408 |
| 2 | 360-660 | 6.76 | 8.20 | 1356 | 1488 |
| 2 | 660-960 | 7.08 | 8.63 | 1464 | 1464 |
| 3 | 60-360 | 8.25 | 8.75 | 1248 | 1304 |
| 3 | 360-660 | 6.49 | 7.51 | 1140 | 1384 |
| 3 | 660-960 | 6.69 | 7.56 | 1200 | 1188 |
| 4 | 60-360 | 7.56 | 8.29 | 1296 | 1012 |
| 4 | 360-660 | 5.91 | 5.99 | 1212 | 944 |
| 4 | 660-960 | 5.58 | 6.93 | 1308 | 1096 |
| 5 | 60-360 | 8.61 | 8.28 | 1392 | 1100 |
| 5 | 360-660 | 6.60 | 6.70 | 1236 | 1084 |
| 5 | 660-960 | 5.90 | 7.18 | 1284 | 1172 |
| 6 | 60-360 | 7.96 | 9.75 | 1452 | 1744 |
| 6 | 360-660 | 7.25 | 7.98 | 1512 | 1700 |
| 6 | 660-960 | 6.20 | 7.88 | 1476 | 1620 |

First observed lane / scheduled lane counts (includes vehicles present at startup).

|Lane|First observed|Scheduled|
|---|---:|---:|
|1|357|357|
|2|331|331|
|3|272|272|
|4|312|312|
|5|297|297|
|6|293|293|
|7|190|190|
