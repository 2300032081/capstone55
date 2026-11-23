# KPI5 event inventory

Every recorded onset in results/ngsim_i80/safety_audit.json is listed. The gate numerator is the original_calibrated group only. All runs used 0% AV, with native human-driver models. Scenario directories are indexed by group and seed in that JSON. Positions are metres along the SUMO lane. Leader is the nearest vehicle ahead on the same lane at onset; interactions across junctions are unobserved. Baseline distance is the nearest emergency/event onset on the same lane in the same-seed original human baseline; a dash means none.

|Profile / scenario|Seed|Start-end (s)|Vehicle|Same-lane leader|Envelope trigger|Lane @ metres|At onset|Baseline distance (m)|
|---|---|---|---|---|---|---|---|---:|
|original_baseline|45|76.5-76.8|i80_1382|i80_1428|unsafe_headway|merge_zone_1 @ 49.88|same lane|0.00|
|original_baseline|45|88.2-88.2|i80_1476|i80_1472|unsafe_headway|merge_zone_3 @ 20.64|same lane|0.00|
|original_baseline|45|91.5-91.9|i80_1423|i80_1473|unsafe_headway|merge_zone_1 @ 47.60|same lane|0.00|
|original_baseline|45|94.5-94.7|i80_1461|i80_1494|unsafe_headway|merge_zone_1 @ 19.21|same lane|0.00|
|original_baseline|45|99.3-99.3|i80_1552|i80_1512|unsafe_headway|approach_2 @ 112.86|lane transition|0.00|
|original_baseline|46|91.2-91.9|i80_1423|i80_1473|unsafe_headway|merge_zone_1 @ 42.41|same lane|0.00|
|original_baseline|46|103.6-104.8|i80_1488|i80_1535|unsafe_headway|merge_zone_1 @ 10.14|same lane|0.00|
|original_baseline|46|137.7-138.0|i80_1675|i80_1683|unsafe_headway|merge_zone_1 @ 49.87|same lane|0.00|
|original_baseline|46|492.3-492.3|i80_2463|i80_2434|emergency_braking|downstream_1 @ 2.60|same lane|0.00|
|original_baseline|46|494.3-494.3|i80_2463|i80_2434|emergency_braking|downstream_1 @ 51.19|same lane|0.00|
|original_baseline|47|75.8-76.5|i80_1382|i80_1428|unsafe_headway|merge_zone_1 @ 35.20|same lane|0.00|
|original_baseline|47|86.0-87.1|i80_1419|i80_1446|unsafe_headway|merge_zone_1 @ 32.45|same lane|0.00|
|original_baseline|47|90.4-91.6|i80_1423|i80_1473|unsafe_headway|merge_zone_1 @ 28.28|same lane|0.00|
|original_baseline|47|94.4-94.4|i80_1461|i80_1494|unsafe_headway|merge_zone_1 @ 17.21|same lane|0.00|
|original_baseline|47|101.6-101.6|i80_1466|i80_1541|unsafe_headway|merge_zone_1 @ 56.55|same lane|0.00|
|original_baseline|47|111.9-112.9|i80_1575|i80_1489|unsafe_headway|merge_zone_6 @ 1.12|lane transition|0.00|
|original_baseline|47|136.7-137.8|i80_1675|i80_1683|unsafe_headway|merge_zone_1 @ 33.25|same lane|0.00|
|original_baseline|47|492.2-492.2|i80_2463|i80_2434|emergency_braking|downstream_1 @ 3.71|same lane|0.00|
|original_calibrated|45|488.3-488.3|i80_2463|i80_2456|emergency_braking|merge_zone_1 @ 1.87|same lane|17.34|
|original_calibrated|46|60.0-60.0|i80_1275|none on segment|emergency_braking|merge_zone_5 @ 66.65|same lane|- |
|original_calibrated|46|489.4-489.4|i80_2463|i80_2456|emergency_braking|merge_zone_1 @ 2.65|same lane|7.49|
|original_calibrated|47|60.1-60.3|i80_1346|i80_1334|critical_ttc|merge_zone_2 @ 2.30|same lane|- |
|original_calibrated|47|361.9-361.9|i80_2011|i80_2121|emergency_braking|downstream_4 @ 0.60|lane transition|- |
|safe_insertion|45|420.0-420.0|i80_2011|i80_2121|emergency_braking|downstream_4 @ 93.07|same lane|- |
|safe_insertion|45|443.2-443.2|i80_2011|i80_2051|emergency_braking|downstream_3 @ 157.51|same lane|- |
|safe_insertion|45|469.9-469.9|i80_2011|i80_1977|emergency_braking|downstream_3 @ 209.57|same lane|- |
|safe_insertion|45|477.1-477.1|i80_2011|i80_1977|emergency_braking|downstream_3 @ 227.55|same lane|- |
|safe_insertion|45|489.9-489.9|i80_2463|i80_2377|emergency_braking|powell_ramp_0 @ 2.53|same lane|- |
|safe_insertion|45|560.3-560.3|i80_2463|i80_2445|emergency_braking|downstream_2 @ 0.38|lane transition|- |
|safe_insertion|46|420.0-420.0|i80_2011|i80_2081|emergency_braking|downstream_4 @ 70.27|same lane|- |
|safe_insertion|46|459.4-459.4|i80_2011|i80_2051|emergency_braking|downstream_3 @ 173.91|same lane|- |
|safe_insertion|46|480.0-480.0|i80_2011|i80_2158|emergency_braking|downstream_3 @ 208.76|same lane|- |
|safe_insertion|46|552.7-552.7|i80_2463|i80_2485|emergency_braking|merge_zone_2 @ 45.17|same lane|- |
|safe_insertion|47|399.3-399.4|i80_2011|none on segment|emergency_braking|:taper_0_5 @ 7.68|same lane|- |
|safe_insertion|47|410.4-410.4|i80_2011|i80_2048|emergency_braking|downstream_3 @ 41.58|same lane|- |
|safe_insertion|47|475.5-475.5|i80_2011|i80_2051|emergency_braking|downstream_3 @ 203.60|same lane|- |
|safe_insertion|47|480.0-480.0|i80_2011|i80_2051|emergency_braking|downstream_3 @ 210.84|same lane|- |
|safe_insertion|47|535.5-536.5|i80_2463|none on segment|emergency_braking|merge_zone_0 @ 66.59|same lane|- |

The table describes motion at onset. For baseline and recheck events the causal classification is unresolved; gate-event classifications with three seconds of preceding motion are below. Native human control rules out AV-controller behaviour. A lane transition alone cannot establish a lane-change conflict; same-lane braking cannot distinguish an inserted or merging leader, a speed-limit change, or unstable following. No causal intervention or driver-decision trace is archived. The onset locations and matched baseline distances above give the spatial comparison without choosing a post hoc proximity threshold. See also results/ngsim_i80/braking_revision/original_brake_diagnostics.json.


### Classification of the five gate events

|Seed and onset|Best-supported classification|Evidence from preceding trajectories|
|---|---|---|
|45, 488.3 s|Merge conflict consistent with lane interaction; moderate evidence|The ramp motorcycle entered merge_zone_1 at 488.2 s behind the mainline car already in that lane. The trigger followed by one sample.|
|46, 60.0 s|Unresolved; boundary-speed response is plausible|The motorcycle remained in merge_zone_5 for the preceding three seconds. No same-segment leader was present at onset, which coincided with the scheduled speed update.|
|46, 489.4 s|Lane-change conflict; strong temporal evidence|The same ramp motorcycle changed from merge_zone_0 to merge_zone_1 at 489.2 s behind the same mainline car, then braked 0.2 s later.|
|47, 60.1 s|Lane-change conflict; strong temporal evidence|The ramp-origin leader moved from merge_zone_1 into the subject's merge_zone_2 at exactly the critical-TTC onset.|
|47, 361.9 s|Following response or junction-transition effect; unresolved|Subject and leader traversed the same taper connection. Braking began as the subject entered downstream_4, 1.7 s after the leader entered. There is no observed lateral cut-in in the preceding three seconds.|

Every gate subject was already visible before onset. An immediate insertion of the subject was not observed. These classifications describe the interaction supported by the motion record; they do not prove the counterfactual cause.
