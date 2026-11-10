# NGSIM Tiny Fixture

## ⚠️ FIXTURE DATA - NOT REAL MEASUREMENTS

This file contains **hand-created test data** for parser testing only. Values are synthetic and **NOT** from real-world observations.

## Purpose

Test the NGSIM adapter's ability to:
- Parse CSV headers
- Convert units (feet → meters, ft/s → m/s)
- Detect sampling interval (0.1 seconds between frames)
- Handle multiple vehicles and lanes
- Process leader/follower relationships

## Data Properties

- **Vehicles:** 4 (IDs 1-4)
- **Frames:** 5 (0.1s intervals, 0.5s total)
- **Lanes:** 2
- **Units:** US customary (feet, ft/s, ft/s²)
- **Values:** Simplified for testing, not realistic traffic

## Columns

Standard NGSIM format with 18 columns including:
- Position (Local_X, Local_Y, Global_X, Global_Y) in feet
- Velocity (v_Vel) in feet/second  
- Acceleration (v_Acc) in feet/second²
- Leader/follower relationships
- Space and time headways

## Not Suitable For

- Calibration
- Validation
- Any empirical claims
- Performance benchmarks
