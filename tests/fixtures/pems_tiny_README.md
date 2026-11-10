# PeMS Tiny Fixture

## ⚠️ FIXTURE DATA - NOT REAL MEASUREMENTS

This file contains **hand-created test data** for parser testing only. Values are synthetic and **NOT** from real PeMS measurements.

## Purpose

Test the PeMS adapter's ability to:
- Parse CSV headers
- Handle timestamp parsing
- Process multiple stations
- Convert speed units (mph → m/s)
- Detect missing/incomplete intervals
- Calculate aggregates

## Data Properties

- **Stations:** 3 (IDs 400001, 400002, 400003)
- **Time range:** 15 minutes (08:00-08:15, 5-minute intervals)
- **Freeway:** I-80 Eastbound, District 4
- **Lane type:** ML (Mainline)
- **Intervals:** 12 total (4 per station)
- **Units:** Flow (veh/5min), Occupancy (%), Speed (mph)

## Columns

Typical PeMS 5-minute aggregate format:
- Timestamp (MM/DD/YYYY HH:MM)
- Station ID
- District, Freeway, Direction
- Lane_Type, Station_Length (miles)
- Samples, Pct_Observed (data quality)
- Total_Flow, Avg_Occ, Avg_Speed

## Data Quality

- Station 400002, 08:10 has Pct_Observed = 91.7% (simulated missing data)
- All other intervals are 100% observed

## Not Suitable For

- Calibration
- Validation
- Any empirical claims
- Performance benchmarks
- Station location mapping
