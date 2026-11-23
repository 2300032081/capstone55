# NGSIM I-80 Dataset

## Overview

**Type:** Empirical (Trajectory)  
**Calibration readiness:** Requires the official trajectories and matched SUMO assets.

**Purpose:** Primary dataset for trajectory-based calibration and validation

## Description

The NGSIM I-80 dataset contains high-resolution vehicle trajectory data from a six-lane freeway segment on Interstate 80 in Emeryville, California. This is **empirical data** from real-world observations, suitable for calibration and validation.

## Data Source

- **Agency:** US Department of Transportation, Federal Highway Administration
- **Program:** Next Generation Simulation (NGSIM)
- **Location:** I-80 Eastbound, Emeryville, CA
- **Date:** April 13, 2005
- **Study periods:** 
  - 4:00-4:15 PM
  - 5:00-5:15 PM
  - 5:15-5:30 PM
- **Corridor length:** Approximately 500 meters
- **Number of lanes:** 6

## Capabilities

✅ **Supports:**
- Individual vehicle trajectories (10 Hz)
- Car-following behavior calibration
- Lane-changing behavior analysis
- Headway distribution measurement
- Speed distribution analysis
- Flow count aggregation

❌ **Does not support:**
- (All capabilities supported for trajectory data)

## Data Quality Notes

- Some trajectories have reconstruction artifacts from the original video processing
- Lane change timing may have ~0.1s uncertainty
- Acceleration computed by numerical differentiation (can be noisy)
- Specific vehicles may have tracking gaps

## Procurement Instructions

Download the I-80 rows from the [USDOT NGSIM portal](https://data.transportation.gov/Automobiles/Next-Generation-Simulation-NGSIM-Vehicle-Trajector/8ect-6jqj)
and process them using the project environment.

```powershell
.\venv\Scripts\python.exe scripts/download_ngsim_i80.py
.\venv\Scripts\python.exe -m src.cli.main data prepare --dataset ngsim_i80
.\venv\Scripts\python.exe -m src.cli.main datasets validate --dataset ngsim_i80
```

The downloader filters on `location='i-80'`, checks the row count against
the portal, and records the source URL and SHA-256 under the raw directory.
NGSIM `Local_X` is lateral and `Local_Y` is longitudinal. The archived
Capstone network is a 305 m single-edge approximation. The [FHWA study
description](https://www.fhwa.dot.gov/publications/research/operations/06137/)
documents a roughly 500 m site with the Powell Street ramp.

## Verified local intake

The official I-80 extract contains **4,566,387** trajectory observations
at a measured cadence of **10 Hz**. The frozen chronological split
assigns **3,424,685** rows to calibration and **1,141,702** rows to held-out
validation. The last calibration timestamp precedes the first held-out
timestamp by 100 ms. The audit found repeated vehicle/frame identifiers in
the export and found zero duplicate vehicle/absolute-timestamp pairs.

The verified intake supports a schematic SUMO pilot. Dataset readiness is
`READY_FOR_SMOKE_TEST`; the model's best pilot fit was below the frozen
acceptance cutoff. See the [measured pilot results](../calibration/ngsim_i80_pilot.md).

- [Intake audit](../../results/ngsim_i80/intake_report.json)
- [Local source record](../../datasets/ngsim_i80/raw/ngsim_i80_source.json)
- [Preprocessing provenance](../../datasets/ngsim_i80/processed/provenance.json)

## Role in Project

The NGSIM I-80 dataset is the **primary empirical dataset** for:
- Trajectory-based car-following calibration
- Lane-changing model calibration
- Microscopic behavior validation
- Held-out validation (temporal split: first 75% calibration, last 25% validation)

## Limitations

**This is empirical data, but:**
- Limited spatial extent (500m corridor)
- Limited time coverage (3 periods of 15 minutes each)
- California freeway only (not representative of all traffic conditions)
- 2005 data (driver behavior may have changed)

**Scientific integrity:**
- Results must acknowledge data limitations
- Held-out validation data must never influence calibration
- Any dataset-specific tuning must be explicitly documented

## PeMS vs NGSIM

**Important distinction:**
- **NGSIM I-80**: Individual vehicle trajectories → can calibrate car-following models
- **PeMS**: Aggregate detector data → cannot calibrate microscopic behavior

Do not present PeMS and NGSIM as interchangeable. They serve different purposes.

## Files

When procured, the structure will be:
```
datasets/ngsim_i80/
├── raw/                     # Raw trajectory files
├── processed/               # Processed data
├── sumo/                    # SUMO network and routes (generated)
│   ├── i80.net.xml
│   ├── i80.rou.xml
│   ├── i80.add.xml
│   └── i80.sumocfg
└── README.md
```

## License

Public Domain (US Government data)

## Citation

```
US Department of Transportation, Federal Highway Administration
Next Generation Simulation (NGSIM) Vehicle Trajectories and Supporting Data
I-80 Freeway Dataset, Emeryville, CA
https://ops.fhwa.dot.gov/trafficanalysistools/ngsim.htm
```
