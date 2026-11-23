# Prompt 10 AV behavior models

| | Approach A | Approach B |
| --- | --- | --- |
| Model | SUMO's native cooperative adaptive cruise control (CACC), supported by the installed SUMO 1.27.1 | TraCI adaptive cruise control (ACC) with a visible, configurable control law |
| Behavior | SUMO switches between speed, gap, gap-closing, and collision-avoidance modes | The controller adjusts speed from the leader gap, relative speed, and the allowed speed |
| Tunability | The AV type file controls parameters such as time headway and acceleration | The controller file exposes gains, target gap, lookahead, and acceleration bounds |
| Runtime | SUMO computes car following natively | TraCI queries and sends commands for each active AV on each step |
| Limitations | SUMO documents collision risk at the default one-second step. The smoke run recorded one collision. | The controller models longitudinal response with immediate simulated measurements. The smoke run recorded zero collisions. |

The parameter settings are simulation assumptions. The smoke runs establish
that both models run and produce measurable vehicle-level differences in
this synthetic scenario. The results do not establish real-world safety
or traffic benefits.

## Assignment and demand

The supported levels are 0%, 25%, 50%, 75%, and 100%. For each run, sort the
scheduled vehicle IDs, shuffle using the run seed, and mark the first
`floor(p × N + 0.5)` as AV, where `p` is the penetration fraction and `N`
is the scheduled cohort. This produces nested AV groups for a fixed seed.
Both approaches use the same assignment and preserve the route, flow, and
requested departure schedule. Congestion and insertion checks can change
actual departure times. For a shortened run, only part of the assigned
cohort may depart.

The runner switches a scheduled AV to its AV type on the first TraCI callback
after insertion. Insertion uses the human type for both groups. Subsequent
microsimulation steps use the assigned type. Human vehicles retain their
source type or the explicitly selected standard calibration. The manifest
records the planned assignment, applied AV IDs, human departure count,
demand hash, and number of custom speed requests.

## Approach B control

For speed `v`, allowed speed `u`, leader speed `v_lead`, and bumper gap
`g`, the free-flow acceleration request is `k_speed × (u - v)`. With a
leader, the controller takes the lesser of this request and
`k_gap × (g - (s0 + T × v)) + k_rel × (v_lead - v)`. The requested
acceleration is clipped to `[-3.0, +1.5] m/s²` and integrated over the SUMO
step to produce a nonnegative speed request. The desired gap uses
`s0 = 3.0 m` and `T = 1.5 s`. The code adds the ego minimum gap to
TraCI's leader distance to obtain the bumper gap.

Speed mode 31 keeps SUMO's safety checks active, including safe speed,
acceleration and deceleration limits, right of way, red lights, and speed
limits. SUMO may override the requested speed. Lane changing and collision
handling remain under SUMO control.

## Smoke evidence

The 650-second seed-1 runs used the same standard calibration
`alt_sumo_example_flow_only_aad760291b9056b1:1` and nominal 50% assignment.
There were 2,126 planned vehicles and 1,063 planned AVs in each full demand
schedule. The trip durations below use all completed trips in the smoke
run and include the warm-up period.

| Approach | AV trips | Human trips | Mean AV trip | Mean human trip | Collisions |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 127 | 105 | 69.52 s | 69.44 s | 1 |
| B | 126 | 95 | 74.62 s | 82.24 s | 0 |

SUMO flagged the CACC event at simulation second 234 when a human vehicle
followed an AV at a bumper clearance of about 2.00 m. The follower's
configured minimum gap was 2.50 m. The recorded positions show positive
clearance, so the event counts as a minimum-gap violation under SUMO's
default collision definition. The configured one-second step was retained for comparability
with the calibrated baseline. Both 0% cases matched the calibrated
baseline trip and metric results in the regression test. The 100% test
verified that every departing vehicle used the AV class.
All 260 tests and the frozen-definition verification passed.

- [Approach A manifest](../../results/sumo_example/sumo_example_av_a_50_seed1_20261121_230347_282526/manifest.json)
- [Approach B manifest](../../results/sumo_example/sumo_example_av_b_50_seed1_20261121_230349_857215/manifest.json)
- [SUMO CACC model and step-length caution](https://sumo.dlr.de/docs/Car-Following-Models/CACC.html)
- [SUMO minimum-gap collision definition](https://sumo.dlr.de/docs/Simulation/Safety.html#collisions)
- [SUMO TraCI speed-mode reference](https://sumo.dlr.de/docs/TraCI/Change_Vehicle_State.html)
- [SUMO TraCI leader-distance reference](https://sumo.dlr.de/docs/TraCI/Vehicle_Value_Retrieval.html)

## Manual SUMO-GUI check

The GUI visual check awaits a user run. Select a vehicle coloring scheme
that displays the given vehicle color. Assigned AVs become cyan after
insertion, and human vehicles use their original colors.

```powershell
.\venv\Scripts\python.exe -m src.cli.main simulation run --dataset sumo_example --scenario av_a_50 --seed 1 --duration 650 --gui
.\venv\Scripts\python.exe -m src.cli.main simulation run --dataset sumo_example --scenario av_b_50 --seed 1 --duration 650 --gui
```
