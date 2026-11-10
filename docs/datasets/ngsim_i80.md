# NGSIM I-80 Dataset

## Overview

**Type:** Empirical (Trajectory)  
**Status:** BLOCKED_MISSING_DATA (until procured)  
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

1. Visit FHWA NGSIM website: https://ops.fhwa.dot.gov/trafficanalysistools/ngsim.htm
2. Download I-80 dataset (vehicle trajectory files)
3. Extract to: `datasets/ngsim_i80/raw/`
4. Run processing script: `python scripts/process_ngsim.py --dataset i80`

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
