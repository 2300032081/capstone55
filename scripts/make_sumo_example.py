"""
Generate SUMO Example Dataset

Creates a self-contained, deterministic synthetic dataset for smoke testing.
All files generated with fixed seed for reproducibility.
"""

import subprocess
import sys
from pathlib import Path
import json


def main():
    """Generate complete sumo_example dataset."""
    print("=" * 70)
    print("SUMO Example Dataset Generator")
    print("=" * 70)
    print()
    
    base_dir = Path("datasets/sumo_example")
    sumo_dir = base_dir / "sumo"
    data_dir = base_dir / "data"
    processed_dir = base_dir / "processed"
    
    # Create directories
    print("[1/5] Creating directories...")
    sumo_dir.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    print(f"  ✓ Created {sumo_dir}")
    print(f"  ✓ Created {data_dir}")
    print(f"  ✓ Created {processed_dir}")
    print()
    
    # Generate network
    print("[2/5] Generating SUMO network...")
    network_file = sumo_dir / "example.net.xml"
    
    netgenerate_cmd = [
        "netgenerate",
        "--grid",
        "--grid.x-number=3",
        "--grid.y-number=1",
        "--grid.length=200",
        "--default.lanenumber=2",
        "--default.speed=16.67",  # ~60 km/h
        f"--output-file={network_file}",
        "--seed=12345"
    ]
    
    try:
        result = subprocess.run(
            netgenerate_cmd,
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode != 0:
            print(f"  ✗ netgenerate failed: {result.stderr}")
            return 1
        print(f"  ✓ Generated network: {network_file}")
    except FileNotFoundError:
        print("  ✗ netgenerate not found. Is SUMO installed and in PATH?")
        return 1
    except subprocess.TimeoutExpired:
        print("  ✗ netgenerate timed out")
        return 1
    print()
    
    # Generate routes
    print("[3/5] Generating routes...")
    routes_file = sumo_dir / "example.rou.xml"
    
    routes_xml = '''<?xml version="1.0" encoding="UTF-8"?>
<routes xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/routes_file.xsd">
    <!-- Vehicle type: passenger car with deterministic parameters -->
    <vType id="car" accel="2.6" decel="4.5" sigma="0.0" length="5.0" minGap="2.5" maxSpeed="16.67" guiShape="passenger" speedDev="0.0">
        <carFollowing-Krauss accel="2.6" decel="4.5" emergencyDecel="9.0" apparentDecel="4.5" sigma="0.0" tau="1.0" />
    </vType>
    
    <!-- Flow: 600 veh/hour for 1 hour -->
    <flow id="flow_example" type="car" begin="0" end="3600" number="600" from="A0toA1" to="C0toC1" departLane="best" departSpeed="max" />
</routes>
'''
    
    with open(routes_file, 'w', encoding='utf-8') as f:
        f.write(routes_xml)
    print(f"  ✓ Generated routes: {routes_file}")
    print()
    
    # Generate additional file (detectors)
    print("[4/5] Generating detector configuration...")
    additional_file = sumo_dir / "example.add.xml"
    
    additional_xml = '''<?xml version="1.0" encoding="UTF-8"?>
<additional xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/additional_file.xsd">
    <!-- Induction loop detectors for flow/speed measurements -->
    <inductionLoop id="det_0" lane="A0toA1_0" pos="100.0" freq="300" file="NUL" />
    <inductionLoop id="det_1" lane="A1toA2_0" pos="100.0" freq="300" file="NUL" />
    <inductionLoop id="det_2" lane="A2toB2_0" pos="100.0" freq="300" file="NUL" />
</additional>
'''
    
    with open(additional_file, 'w', encoding='utf-8') as f:
        f.write(additional_xml)
    print(f"  ✓ Generated detectors: {additional_file}")
    print()
    
    # Generate SUMO config
    print("[5/5] Generating SUMO configuration...")
    sumocfg_file = sumo_dir / "example.sumocfg"
    
    sumocfg_xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<configuration xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/sumoConfiguration.xsd">
    <input>
        <net-file value="example.net.xml"/>
        <route-files value="example.rou.xml"/>
        <additional-files value="example.add.xml"/>
    </input>
    
    <time>
        <begin value="0"/>
        <end value="3600"/>
        <step-length value="1.0"/>
    </time>
    
    <processing>
        <time-to-teleport value="-1"/>
    </processing>
    
    <report>
        <verbose value="false"/>
        <no-step-log value="true"/>
    </report>
</configuration>
'''
    
    with open(sumocfg_file, 'w', encoding='utf-8') as f:
        f.write(sumocfg_xml)
    print(f"  ✓ Generated config: {sumocfg_file}")
    print()
    
    # Generate synthetic observation metadata
    print("[Metadata] Creating dataset metadata...")
    metadata_file = data_dir / "metadata.json"
    
    metadata = {
        "dataset_id": "sumo_example",
        "dataset_type": "SYNTHETIC",
        "generated_by": "scripts/make_sumo_example.py",
        "generation_seed": 12345,
        "network": {
            "type": "grid",
            "dimensions": "3x1",
            "edge_length_m": 200,
            "total_length_m": 600,
            "lanes": 2,
            "speed_limit_m_s": 16.67
        },
        "demand": {
            "flow_rate_veh_hour": 600,
            "duration_seconds": 3600,
            "total_vehicles": 600
        },
        "warning": "This is SYNTHETIC data. Do not use for empirical validation or scientific claims.",
        "valid_use_cases": [
            "smoke_testing",
            "pipeline_demonstration",
            "unit_testing"
        ],
        "invalid_use_cases": [
            "empirical_calibration",
            "real_world_validation",
            "scientific_publication"
        ]
    }
    
    with open(metadata_file, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, indent=2)
    print(f"  ✓ Generated metadata: {metadata_file}")
    print()
    
    # Create README
    readme_file = base_dir / "README.md"
    readme_content = '''# SUMO Example Dataset

## Overview

This is a **SYNTHETIC** dataset generated deterministically for:
- Smoke testing SUMO integration
- Demonstrating pipeline workflows  
- Unit and integration testing

## ⚠️ WARNING

This dataset is **NOT SUITABLE** for:
- Empirical validation
- Real-world calibration
- Scientific conclusions about traffic behavior

Any results from this dataset **MUST** be clearly labeled as **SYNTHETIC**.

## Contents

- `sumo/` - SUMO network, routes, detectors, and configuration
- `data/` - Metadata and synthetic observations
- `processed/` - Processed data (generated by pipeline)

## Generation

Generated by: `scripts/make_sumo_example.py`

Network: 3x1 grid, 200m edges, 2 lanes, 16.67 m/s speed limit
Demand: 600 veh/hour for 1 hour
Seed: 12345 (deterministic)

## Verification

```powershell
# Validate network
netconvert --sumo-net-file datasets/sumo_example/sumo/example.net.xml --plain-output-prefix test --output-file NUL

# Check routes
sumo -c datasets/sumo_example/sumo/example.sumocfg --no-step-log --duration-log.statistics --end 10

# Run validation
python -m src.cli.main datasets validate --dataset sumo_example
```

## Version

Version: 1.0
Generated: 2026-10-25
'''
    
    with open(readme_file, 'w', encoding='utf-8') as f:
        f.write(readme_content)
    print(f"  ✓ Generated README: {readme_file}")
    print()
    
    # Summary
    print("=" * 70)
    print("✓ SUMO Example Dataset Generated Successfully")
    print("=" * 70)
    print()
    print(f"Dataset location: {base_dir}")
    print()
    print("Generated files:")
    print(f"  - {network_file}")
    print(f"  - {routes_file}")
    print(f"  - {additional_file}")
    print(f"  - {sumocfg_file}")
    print(f"  - {metadata_file}")
    print(f"  - {readme_file}")
    print()
    print("Next steps:")
    print("  1. Validate: python -m src.cli.main datasets validate --dataset sumo_example")
    print("  2. Run tests: pytest tests/unit tests/integration -q")
    print()
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
