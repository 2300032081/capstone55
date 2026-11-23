# Live lead-vehicle inspector

The native SUMO-GUI shows traffic and follows the selected reference
vehicle. A **separate Tkinter panel** shows its speed, location, AV or
human label, and any leader returned by TraCI. SUMO's example view
uses speed coloring from the dataset's `gui-settings.xml`.

## Run the inspector

```powershell
.\venv\Scripts\python.exe -m src.cli.main simulation gui --dataset sumo_example --scenario av_a_50 --reference first_av --duration 330
.\venv\Scripts\python.exe -m src.cli.main simulation gui --dataset sumo_example --scenario av_a_50 --reference first_hv --no-gui --duration 330
```

Use `--reference first_av`, `first_hv`, or an exact vehicle ID such as
`flow_congested.0`. The inspector keeps its reference while that vehicle
remains available. It waits for a vehicle of the requested class when
replacing a reference in either class mode. After an exact reference
departs, it follows the next available vehicle. The CSV records selection
changes and steps without an eligible vehicle.

The CSV path and sampled-row count are printed when the simulation ends.
The desktop run attempts a native SUMO-GUI screenshot on the first
leader observation. TraCI saves it on the next step. The screenshot
contains the traffic view. Use the operating system's window capture
to capture the separate companion panel. The headless command records the
same data with the screenshot marked `NOT RUN`.

## What the gap means

In SUMO 1.27.1, the installed TraCI `getLeader` API reports the distance
from the reference's front bumper **plus its configured minimum gap**
to the leader's rear bumper. The CSV records this raw value and the
bumper-to-bumper gap after adding the reference vehicle's minimum gap
back. A negative raw value can accompany a positive bumper clearance.
When TraCI returns no leader, the leader ID, speed, and both gap fields
are empty. The companion panel displays “no leader.” The distance
column comes from TraCI `getDistance` and is the vehicle's odometer
distance traveled in meters.

- [SUMO vehicle value retrieval](https://sumo.dlr.de/docs/TraCI/Vehicle_Value_Retrieval.html)
- [SUMO GUI tracking, zoom, and screenshot controls](https://sumo.dlr.de/docs/TraCI/Change_GUI_State.html)

## Synthetic verification

Headless tests compared sampled CSV rows against independent TraCI
queries in the same step for both reference classes. Tests covered
leader presence, missing leader fields, vehicle exit, and replacement.
The synthetic seed-1 AV run recorded 330 samples. Of these, 258 had a
leader and 72 had no leader. The inspector recorded 13 reference
replacements. The native GUI and headless inspector CSVs matched.
The final native GUI run closed automatically and saved a screenshot.
The full suite passed 277 tests.

- [Headless inspector CSV](../results/sumo_example/sumo_example_av_a_50_seed1_20261122_003529_163018/inspector.csv)
- [Native SUMO-GUI screenshot](../results/sumo_example/sumo_example_av_a_50_seed1_20261122_003704_892944/inspector.png)
- [GUI run manifest](../results/sumo_example/sumo_example_av_a_50_seed1_20261122_003704_892944/manifest.json)
