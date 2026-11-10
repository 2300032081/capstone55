# PeMS Dataset

## Overview

**Type:** Empirical (Aggregate Flow)  
**Status:** BLOCKED_MISSING_DATA (until procured)  
**Purpose:** Aggregate flow and occupancy calibration (macroscopic validation)

## Description

The PeMS (Performance Measurement System) dataset contains **aggregate loop detector data** from California freeways at 5-minute intervals. This is **empirical data** but critically, it is **aggregate-only** with no individual vehicle trajectories.

## ⚠️ Critical Limitation: Aggregate Only

**PeMS is AGGREGATE ONLY:**
- Contains flow counts, occupancy, and estimated speeds
- **Does NOT contain individual vehicle trajectories**
- **Cannot calibrate car-following models** (no vehicle pairs observed)
- **Cannot calibrate lane-changing behavior** (no lane change events)
- **Cannot calibrate headway distributions** (no individual headways)

**PeMS is NOT a substitute for trajectory data like NGSIM.**

## Data Source

- **Agency:** California Department of Transportation (Caltrans)
- **System:** Performance Measurement System (PeMS)
- **Website:** https://pems.dot.ca.gov/
- **Coverage:** California freeway network
- **Temporal resolution:** 5-minute aggregates
- **Spatial resolution:** Loop detector stations (typically 0.3-0.8 miles apart)

## Capabilities

✅ **Supports:**
- Aggregate flow counts (vehicles per 5 minutes)
- Lane occupancy (percentage)
- Mean speed (estimated via g-factor method, not directly measured)
- Macroscopic traffic state validation

❌ **Does NOT support:**
- Individual vehicle trajectories
- Car-following calibration
- Lane-changing calibration
- Headway distribution calibration
- Microscopic behavior analysis

## Use Cases

**Acceptable:**
- Aggregate flow/occupancy calibration for demand generation
- Macroscopic validation of network-level traffic patterns
- Time-of-day demand profile estimation
- Comparison of aggregate simulation outputs to detector measurements

**Not Acceptable:**
- Calibrating car-following models (Krauss, IDM, etc.) — requires trajectories
- Calibrating lane-change models — requires lane-change events
- Microscopic validation — requires individual vehicle data
- Claiming "calibration to empirical data" when only aggregate data used

## Data Quality Notes

- Missing data common during detector malfunctions
- Speed estimated via g-factor (flow/occupancy relationship), not directly measured
- Detector spacing varies
- Occupancy definition varies by detector type
- No information about vehicle types or individual behavior

## Procurement Instructions

1. Create account at https://pems.dot.ca.gov/
2. Request data clearance (typically requires academic affiliation)
3. Download:
   - Station metadata (locations, lanes, detector types)
   - 5-minute aggregate data for desired corridor and time period
4. Extract to: `datasets/pems/raw/`
5. Run processing script: `python scripts/process_pems.py`

## Role in Project

PeMS serves as a **macroscopic validation dataset**:
- Validate that simulation produces realistic aggregate flow patterns
- Estimate demand profiles for SUMO network generation
- Cross-check calibrated models on aggregate metrics

**PeMS does NOT replace trajectory-based calibration.**

## Synthetic Data vs PeMS vs NGSIM

**Hierarchy of evidence:**
1. **NGSIM (trajectory)**: Best for calibration — individual vehicle behavior observed
2. **PeMS (aggregate)**: Good for macroscopic validation — aggregate patterns observed
3. **Synthetic (generated)**: NOT empirical evidence — useful only for testing

**Key message:**
- Synthetic data is NEVER empirical evidence (regardless of how realistic it looks)
- PeMS is empirical but aggregate-only (limited calibration use)
- NGSIM (or similar trajectory data) is required for microscopic calibration

## Files

When procured, the structure will be:
```
datasets/pems/
├── raw/                     # Raw PeMS data
│   ├── station_metadata.csv
│   └── d04_text_station_5min_YYYY_MM_DD.txt
├── processed/               # Processed data
├── sumo/                    # SUMO network (generated from metadata)
│   ├── pems.net.xml
│   ├── pems.rou.xml
│   ├── pems.add.xml
│   └── pems.sumocfg
└── README.md
```

## License

Caltrans PeMS Data License (academic/research use)

## Citation

```
California Department of Transportation (Caltrans)
Performance Measurement System (PeMS)
https://pems.dot.ca.gov/
```

## Validation Split

For PeMS, validation uses **spatial holdout**:
- Randomly select 25% of detector stations to hold out
- Calibrate using 75% of stations
- Validate on held-out 25% of stations
- Ensures independent validation on unseen locations
