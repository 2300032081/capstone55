# ROBO-28 · Traffic Simulation Calibration for Autonomous Transport Studies

**Batch B55 · Capstone Project I · Semester VII · Academic Year 2026–2027**

This repository contains the CP1 submission and a runnable mixed-autonomy reference based on **real NGSIM I-80 traffic observations**. The calibrated SUMO reference and its TraCI integration were the completed CP1 outcomes. Comparison across alternative calibrations, robustness evaluation and final independent acceptance are planned for Capstone Project II.

| CP1 deliverable | Open |
| --- | --- |
| Main submission | [Final CP1 report (PDF)](reports/ROBO-28_CP1_Final_Report.pdf) · [Editable report (DOCX)](reports/ROBO-28_CP1_Final_Report.docx) |
| Visual demonstration | [Calibrated SUMO replay](reports/ngsim_i80_calibrated_replay.gif) |
| O1 calibration | [Saved calibration results](evidence/calibration_report.json) · [Lane-wise flow and speed](evidence/calibration_lane_comparison.md) |
| O2 reference | [Verification receipt](evidence/cp1_reference_verification.json) · [Archived output oracle](evidence/reference_oracle) |
| Data provenance | [USDOT NGSIM source and digest](evidence/ngsim_i80_source.json) · [Chronological split metadata](evidence/split_provenance.json) |

## Installation

Use Python 3.11 and, for live reproduction, Eclipse SUMO **1.27.1** with its bundled TraCI tools. The archive check and unit tests can run without SUMO.

~~~powershell
git clone https://github.com/2300032081/capstone55.git
Set-Location capstone55\cp1
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
~~~

## Reproduce CP1

From the repository root, check the recorded calibration partition, fixture and archived oracle.

~~~powershell
python scripts\run_cp1.py --check-only
python -m pytest tests -q -rs
~~~

For a live run, set $env:SUMO_HOME to your SUMO installation directory. The example uses the default Windows installation path.

~~~powershell
$env:SUMO_HOME = 'C:\Program Files (x86)\Eclipse\Sumo'
$env:Path = "$(Join-Path $env:SUMO_HOME 'bin');$env:Path"
sumo --version
python scripts\run_cp1.py
~~~

The live command runs one seed-45 TraCI ACC case at 25% planned AV penetration. Expect a few minutes of wall-clock time. The script writes a fresh receipt and simulation outputs under results/cp1/. It compares assignments, complete trip attributes, traffic metrics and safety telemetry with the archived reference.

To view the calibrated human-driver scenario in SUMO-GUI, open the portable preview configuration and start the simulation. The separate replay GIF shows the archived calibrated run.

~~~powershell
sumo-gui -c fixtures\ngsim_i80\preview.sumocfg
~~~

The published package also passed a [fresh live verification](evidence/package_live_verification.json) and all 59 packaged tests.

## Recorded reference results

- Calibration scores were **84.54, 85.30 and 84.81 out of 100** at seeds 42–44. The mean was **84.88/100**.
- In one lane and time bin, observed and simulated flow both reached **1,464 vehicles/hour**, with a mean-speed difference of **1.55 m/s**.
- Calibrated human-driver replay verified **1,990 trips** and **9,600 telemetry samples**.
- The separate mixed-autonomy reference reproduced **513 AV** and **1,539 human-driven assignments**, **9,600 steps** and **1,993 completed trip records**.
- The mixed-autonomy run reproduced **10 critical time-to-collision events** on human-driven vehicle subjects. Its check establishes functional reproducibility for that fixture. Final safety and independent acceptance require separate evidence.

The dataset files remain with the [official USDOT NGSIM catalogue](https://data.transportation.gov/d/8ect-6jqj). This distribution includes the calibration-side simulation fixture, source metadata, recorded calibration scores, scoring code and verification files. A live check uses the selected parameters and prepared demand. The historical search and the holdout are outside this package's execution path.

## Team

Barla Venkata Vignesh Sree Charan · Jarajapu Indra Neel · Veerla Kavyamrutha · Thota Naresh

Faculty guide: Ms. Cherukupalli Naga Lakshmi Sowjanya, Assistant Professor, CSE-1.

Koneru Lakshmaiah Education Foundation, Vaddeswaram, India.
