# Minimal SUMO Test Scenario

## Purpose

This is a minimal, deterministic SUMO scenario for testing TraCI integration and simulation execution. It is **NOT** a dataset and must never be used as evidence in experiments.

## Network Generation

The network was generated using netgenerate:

```bash
netgenerate --grid --grid.x-number=5 --grid.y-number=1 --grid.length=100 --default.lanenumber=2 --default.speed=13.89 --output-file=tests\fixtures\mini_sumo\mini.net.xml --seed=42
```

**Parameters:**
- Grid topology: 5 nodes in X direction, 1 in Y (single corridor)
- Edge length: 100 meters
- Lanes per edge: 2
- Default speed limit: 13.89 m/s (50 km/h)
- Seed: 42 (deterministic generation)

**Generated:** 2026-10-25

## Network Structure

- **5 nodes** (A0, B0, C0, D0, E0) arranged in a straight line
- **4 edges** (A0B0, B0C0, C0D0, D0E0) forming a 400-meter corridor
- **2 lanes** per edge

## Traffic Demand

File: `mini.rou.xml`

- **Vehicle type**: Standard car (accel=2.6, decel=4.5, length=5.0m)
- **Route**: Straight through all 4 edges (A0B0 → B0C0 → C0D0 → D0E0)
- **Flow**: 600 vehicles/hour from t=0 to t=180 seconds
- **Expected vehicles**: ~30 vehicles over 180 seconds

## Configuration

File: `mini.sumocfg`

- **Duration**: 200 simulation steps (seconds)
- **Step length**: 1.0 second
- **Outputs**: tripinfo.xml, summary.xml

## Usage

### Command Line

```bash
# Run without GUI
sumo -c tests\fixtures\mini_sumo\mini.sumocfg

# Run with GUI (for manual inspection)
sumo-gui -c tests\fixtures\mini_sumo\mini.sumocfg
```

### Python/TraCI

```python
import traci

traci.start(["sumo", "-c", "tests/fixtures/mini_sumo/mini.sumocfg"])

for step in range(200):
    traci.simulationStep()

traci.close()
```

### Integration Test

```bash
pytest tests/integration/test_sumo_minimal.py -v
```

## Expected Behavior

- Vehicles depart starting at t=0
- Vehicles travel through the 400m corridor at ~50 km/h
- Travel time: ~30 seconds
- Vehicles arrive and complete trips
- No collisions or teleports

## Verification

After running, check:
- `tripinfo.xml` exists and contains `<tripinfo>` elements
- `summary.xml` exists and contains `<step>` elements
- Number of departed vehicles > 0
- Number of arrived vehicles > 0

## Version

- SUMO: 1.27.1
- Generated: 2026-10-25
- Committed: Deterministic (seed=42)
