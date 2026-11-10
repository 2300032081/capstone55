# Data Acquisition Guide

This document provides step-by-step instructions for obtaining empirical datasets used in ROBO-28.

## ⚠️ Important Notes

- **Tests never download data automatically**. All data must be manually obtained and placed in the specified directories.
- Data files are **not included in the repository** (listed in `.gitignore`).
- **Fixture data** in `tests/fixtures/` is hand-created for testing only and labeled as FIXTURE.

---

## NGSIM I-80 Dataset

### Overview
- **Source:** US Department of Transportation, Federal Highway Administration
- **Program:** Next Generation Simulation (NGSIM)
- **Dataset:** I-80 Freeway, Emeryville, CA
- **Date:** April 13, 2005
- **Type:** High-resolution vehicle trajectory data

### Official Source
- **Primary URL:** https://ops.fhwa.dot.gov/trafficanalysistools/ngsim.htm
- **Alternative (if moved):** Search for "NGSIM I-80 dataset FHWA" and verify official gov source

### Data Description
- **Periods:** Three 15-minute periods
  - 4:00-4:15 PM
  - 5:00-5:15 PM
  - 5:15-5:30 PM
- **Location:** I-80 Eastbound, ~500m segment near Powell Street
- **Lanes:** 6 mainline lanes
- **Format:** CSV files with vehicle trajectories at 10 Hz (0.1 second intervals)

### Expected Files
Look for files named similar to:
- `i-80-vehicle-trajectory-data.txt` or `.csv`
- May be in a zip archive

### Procurement Steps

1. **Visit the official NGSIM website** (link above)

2. **Navigate to the I-80 dataset section**

3. **Download the trajectory data files**
   - Look for "Vehicle Trajectory Data"
   - Download all three time periods if available separately
   - Total uncompressed size: approximately 50-150 MB per period

4. **Extract files to the raw directory:**
   ```
   datasets/ngsim_i80/raw/
   ```
   
   Expected structure:
   ```
   datasets/ngsim_i80/
   ├── raw/
   │   ├── i-80-vehicle-trajectory-data-0400-0415.txt
   │   ├── i-80-vehicle-trajectory-data-0500-0515.txt
   │   └── i-80-vehicle-trajectory-data-0515-0530.txt
   └── processed/  (will be created by processing)
   ```
   
   **Note:** Exact filenames may vary. Any `.txt` or `.csv` file in the raw directory will be detected.

5. **Verify the files:**
   ```powershell
   # Check files exist
   Get-ChildItem datasets/ngsim_i80/raw/
   
   # Run validation
   python -m src.cli.main datasets validate --dataset ngsim_i80
   ```

6. **Process the data:**
   ```powershell
   python -m src.cli.main data prepare --dataset ngsim_i80
   ```

### Expected Columns (NGSIM Standard Format)

The NGSIM I-80 dataset typically includes these columns (US customary units):
- `Vehicle_ID`: Unique vehicle identifier
- `Frame_ID`: Frame number (10 frames per second)
- `Total_Frames`: Total frames vehicle is in scene
- `Global_Time`: Timestamp (milliseconds since start)
- `Local_X`: Longitudinal position (feet)
- `Local_Y`: Lateral position (feet)
- `Global_X`, `Global_Y`: Absolute coordinates (feet)
- `v_Length`: Vehicle length (feet)
- `v_Width`: Vehicle width (feet)
- `v_Class`: Vehicle class (1=motorcycle, 2=auto, 3=truck)
- `v_Vel`: Instantaneous velocity (feet/second)
- `v_Acc`: Instantaneous acceleration (feet/second²)
- `Lane_ID`: Lane identifier
- `Preceding`: Vehicle ID of leader
- `Following`: Vehicle ID of follower
- `Space_Headway`: Space gap to leader (feet)
- `Time_Headway`: Time gap to leader (seconds)

**The actual file header will be used for parsing.** Do not assume these exact names.

### License
Public Domain (US Government data)

### Data Quality Notes
- Some trajectories have reconstruction artifacts from video processing
- Lane change timing may have ~0.1s uncertainty
- Acceleration is computed by numerical differentiation (can be noisy)
- Occasional tracking gaps may exist

---

## PeMS Dataset

### Overview
- **Source:** California Department of Transportation (Caltrans)
- **System:** Performance Measurement System (PeMS)
- **Type:** Aggregate loop detector data (5-minute intervals)

### Official Source
- **Primary URL:** https://pems.dot.ca.gov/
- **Account Required:** Yes (academic/research use)

### Data Description
- **Type:** Aggregate traffic measurements
  - Flow (vehicles per 5 minutes)
  - Occupancy (percent)
  - Speed (mph, estimated via g-factor)
- **Coverage:** California freeway network
- **Resolution:** 5-minute intervals
- **Spatial:** Loop detector stations (typically 0.3-0.8 miles apart)

### ⚠️ Critical Limitation
**PeMS is AGGREGATE ONLY:**
- No individual vehicle trajectories
- Cannot calibrate car-following models
- Cannot calibrate lane-changing behavior
- Suitable only for macroscopic validation and demand estimation

### Procurement Steps

1. **Create a PeMS account**
   - Visit https://pems.dot.ca.gov/
   - Click "New User Registration"
   - Provide institutional affiliation (academic/research)
   - Wait for account approval (may take 1-3 business days)

2. **Select data to download**
   - Choose district (e.g., District 4 for Bay Area)
   - Select freeway and direction
   - Choose date range
   - Download options:
     - Station metadata (5-minute data)
     - Station hour/day data

3. **Recommended selection for ROBO-28:**
   - **District:** 4 (Bay Area)
   - **Freeway:** I-80
   - **Direction:** Eastbound
   - **Date:** Single weekday (e.g., typical Tuesday)
   - **Time:** Morning peak (6-10 AM) or afternoon peak (3-7 PM)
   - **Duration:** 2-4 hours
   - **Format:** Station 5-minute data

4. **Download files:**
   - Station metadata (one file, contains station locations and lane counts)
   - Time series data (one or more files with flow/occupancy/speed)

5. **Extract files to the raw directory:**
   ```
   datasets/pems/raw/
   ```
   
   Expected structure:
   ```
   datasets/pems/
   ├── raw/
   │   ├── d04_text_station_5min_YYYY_MM_DD.txt
   │   ├── d04_text_meta_YYYY_MM_DD.txt
   │   └── ... (additional files)
   └── processed/  (will be created by processing)
   ```

6. **Verify the files:**
   ```powershell
   # Check files exist
   Get-ChildItem datasets/pems/raw/
   
   # Run validation
   python -m src.cli.main datasets validate --dataset pems
   ```

7. **Process the data:**
   ```powershell
   python -m src.cli.main data prepare --dataset pems
   ```

### Expected Columns (PeMS Format)

PeMS files typically include:
- `Timestamp`: Date and time
- `Station`: Station ID
- `District`: District number
- `Freeway`: Freeway number
- `Direction`: N/S/E/W
- `Lane`: Lane number
- `Flow`: Vehicles per 5 minutes
- `Occupancy`: Percent occupancy
- `Speed`: Average speed (mph)
- `Samples`: Number of samples in interval
- `% Observed`: Percentage of interval with valid data

**The actual file header will be used for parsing.** Format may vary by export type.

### License
Caltrans PeMS Data License (academic/research use)

### Data Quality Notes
- Missing data common during detector malfunctions
- Speed estimated via g-factor (flow/occupancy relationship), not directly measured
- Occupancy definition varies by detector type
- Data quality varies by station

---

## Synthetic (sumo_example)

**No data acquisition needed.** The `sumo_example` dataset is generated automatically by:
```powershell
python scripts/make_sumo_example.py
```

This creates a deterministic synthetic dataset for testing and smoke tests. It is **not empirical data** and must not be used for validation claims.

---

## Verification After Acquisition

After placing data files in the raw directories, verify the setup:

```powershell
# Check dataset status
python -m src.cli.main datasets list

# Validate specific dataset
python -m src.cli.main datasets validate --dataset ngsim_i80
python -m src.cli.main datasets validate --dataset pems

# Process data
python -m src.cli.main data prepare --dataset ngsim_i80
python -m src.cli.main data prepare --dataset pems

# Inspect processed data
python -m src.cli.main data inspect --dataset ngsim_i80
python -m src.cli.main data inspect --dataset pems
```

Expected outcome:
- Status changes from `BLOCKED_MISSING_DATA` to `READY_FOR_CALIBRATION`
- Processed files appear in `datasets/<dataset>/processed/`
- Provenance JSON documents transformations and data quality

---

## Troubleshooting

### NGSIM Issues

**Problem:** Cannot find official source  
**Solution:** Search for "NGSIM I-80 FHWA" and verify domain is `.gov`

**Problem:** Files don't match expected format  
**Solution:** The processor will detect columns from the actual header. If parsing fails, check the error message for missing required columns.

**Problem:** Files are too large (>500 MB)  
**Solution:** NGSIM I-80 should be 50-150 MB per period. If much larger, verify you have the trajectory data, not raw video.

### PeMS Issues

**Problem:** Account not approved  
**Solution:** Contact PeMS support with your institutional affiliation details

**Problem:** Data export format unknown  
**Solution:** Choose "Station 5-minute" export type for compatibility

**Problem:** Too much data (>1 GB)  
**Solution:** Start with a single day and 2-4 hour window

### General Issues

**Problem:** Processing fails with missing columns  
**Solution:** The adapter will report which columns are missing. Check if you have the correct file type.

**Problem:** Status still BLOCKED after placing files  
**Solution:** Ensure files are in the `raw/` subdirectory, not the dataset root

---

## Data Not Included in Repository

All empirical data files are excluded from the git repository via `.gitignore`:
- `datasets/*/raw/`
- `datasets/*/processed/`
- `*.csv`, `*.txt`, `*.parquet` (data files)

Only configuration files, code, and FIXTURE test data are version controlled.
