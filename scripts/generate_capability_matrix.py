"""
Generate Dataset Capability Matrix

Creates a markdown table showing which analyses are supported by each dataset.
Reads from dataset configs in configs/datasets/*.yaml
"""

import sys
from pathlib import Path
from typing import Dict, List

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.data.registry import discover_datasets, load_dataset_config
from src.data.status import DatasetStatus
from src.data.readiness import check_readiness


# Analysis types and their requirements
ANALYSES = [
    {
        "name": "Smoke Test",
        "id": "smoke_test",
        "description": "Basic SUMO simulation execution",
        "requires": {"status_min": "READY_FOR_SMOKE_TEST"}
    },
    {
        "name": "Flow Calibration",
        "id": "flow_calibration",
        "description": "Calibrate traffic flow parameters",
        "requires": {
            "status_min": "READY_FOR_CALIBRATION",
            "capability": "supports_flow_counts"
        }
    },
    {
        "name": "Speed Distribution Calibration",
        "id": "speed_calibration",
        "description": "Calibrate speed distribution parameters",
        "requires": {
            "status_min": "READY_FOR_CALIBRATION",
            "capability": "supports_speed_distribution"
        }
    },
    {
        "name": "Headway Calibration",
        "id": "headway_calibration",
        "description": "Calibrate following headway parameters",
        "requires": {
            "status_min": "READY_FOR_CALIBRATION",
            "capability": "supports_headway"
        }
    },
    {
        "name": "Trajectory-Based Car-Following Calibration",
        "id": "trajectory_calibration",
        "description": "Calibrate car-following model from trajectories",
        "requires": {
            "status_min": "READY_FOR_CALIBRATION",
            "capability": "supports_trajectories"
        }
    },
    {
        "name": "Held-Out Validation",
        "id": "validation",
        "description": "Independent validation on held-out data",
        "requires": {"status_min": "READY_FOR_VALIDATION"}
    },
    {
        "name": "AV Penetration Experiments",
        "id": "av_experiments",
        "description": "Simulate multiple AV penetration levels",
        "requires": {"status_min": "READY_FOR_SMOKE_TEST"}
    }
]


def check_analysis_support(config, status, analysis) -> tuple[str, str]:
    """
    Check if a dataset supports an analysis type.
    
    Returns:
        (support_level, reason): Tuple of support level and explanation
        Support levels: SUPPORTED, BLOCKED, NOT_APPLICABLE
    """
    requirements = analysis["requires"]
    
    # Check status requirement
    if "status_min" in requirements:
        min_status = DatasetStatus[requirements["status_min"]]
        current_status = DatasetStatus(status.status)
        
        if current_status.is_blocked():
            return ("BLOCKED", f"Dataset is {current_status.value}")
        
        # Check if current status allows the required level
        if min_status == DatasetStatus.READY_FOR_VALIDATION:
            if not current_status.allows_validation():
                return ("BLOCKED", "No verified held-out split")
        elif min_status == DatasetStatus.READY_FOR_CALIBRATION:
            if not current_status.allows_calibration():
                if config.is_synthetic:
                    return ("NOT_APPLICABLE", "Synthetic data, not for empirical calibration")
                else:
                    return ("BLOCKED", "Missing observation data")
        elif min_status == DatasetStatus.READY_FOR_SMOKE_TEST:
            if not current_status.allows_simulation():
                return ("BLOCKED", "SUMO files not ready")
    
    # Check capability requirement
    if "capability" in requirements:
        cap_name = requirements["capability"]
        cap_value = getattr(config.capabilities, cap_name, False)
        
        if not cap_value:
            # Determine if it's blocked or not applicable
            if config.kind == "aggregate_flow" and "trajectories" in cap_name:
                return ("NOT_APPLICABLE", "Aggregate-only dataset (no trajectories)")
            elif config.kind == "synthetic" and "trajectory" in analysis["id"]:
                return ("NOT_APPLICABLE", "Synthetic trajectories not for empirical calibration")
            else:
                return ("BLOCKED", f"Missing capability: {cap_name}")
    
    return ("SUPPORTED", "All requirements met")


def generate_matrix() -> str:
    """Generate capability matrix as markdown table."""
    
    print("Generating dataset capability matrix...")
    
    # Discover datasets
    dataset_ids = discover_datasets()
    if not dataset_ids:
        return "No datasets found in configs/datasets/\n"
    
    print(f"Found {len(dataset_ids)} dataset(s): {', '.join(dataset_ids)}")
    
    # Load configs and check status
    datasets_info = []
    for dataset_id in dataset_ids:
        try:
            config = load_dataset_config(dataset_id)
            status = check_readiness(dataset_id)
            datasets_info.append((dataset_id, config, status))
            print(f"  - {dataset_id}: {status.status}")
        except Exception as e:
            print(f"  - {dataset_id}: ERROR - {e}")
    
    # Build table
    lines = []
    lines.append("# Dataset Capability Matrix")
    lines.append("")
    lines.append("This matrix shows which analyses are supported by each dataset.")
    lines.append("")
    lines.append("**Legend:**")
    lines.append("- ✅ **SUPPORTED**: Dataset ready and capable")
    lines.append("- ❌ **BLOCKED**: Dataset cannot perform analysis (missing data/network/capability)")
    lines.append("- ⊘ **NOT_APPLICABLE**: Analysis not applicable to this dataset type")
    lines.append("")
    
    # Table header
    header = "| Analysis | " + " | ".join([ds_id for ds_id, _, _ in datasets_info]) + " |"
    separator = "|" + "|".join(["-" * (len(col) + 2) for col in ["Analysis"] + [ds_id for ds_id, _, _ in datasets_info]]) + "|"
    
    lines.append(header)
    lines.append(separator)
    
    # Table rows
    for analysis in ANALYSES:
        row = f"| **{analysis['name']}** |"
        
        for dataset_id, config, status in datasets_info:
            support, reason = check_analysis_support(config, status, analysis)
            
            if support == "SUPPORTED":
                cell = " ✅ SUPPORTED |"
            elif support == "NOT_APPLICABLE":
                cell = f" ⊘ N/A |"
            else:  # BLOCKED
                cell = f" ❌ BLOCKED |"
            
            row += cell
        
        lines.append(row)
    
    lines.append("")
    lines.append("## Details")
    lines.append("")
    
    # Add detailed explanations
    for analysis in ANALYSES:
        lines.append(f"### {analysis['name']}")
        lines.append(f"**ID:** `{analysis['id']}`  ")
        lines.append(f"**Description:** {analysis['description']}")
        lines.append("")
        lines.append("**Dataset Support:**")
        lines.append("")
        
        for dataset_id, config, status in datasets_info:
            support, reason = check_analysis_support(config, status, analysis)
            symbol = "✅" if support == "SUPPORTED" else "❌" if support == "BLOCKED" else "⊘"
            lines.append(f"- **{dataset_id}** {symbol}: {reason}")
        
        lines.append("")
    
    lines.append("## Dataset Details")
    lines.append("")
    
    for dataset_id, config, status in datasets_info:
        lines.append(f"### {dataset_id}")
        lines.append(f"- **Kind:** {config.kind}")
        lines.append(f"- **Status:** {status.status}")
        lines.append(f"- **Synthetic:** {config.is_synthetic}")
        lines.append(f"- **Capabilities:**")
        caps = config.capabilities
        lines.append(f"  - Trajectories: {caps.supports_trajectories}")
        lines.append(f"  - Flow counts: {caps.supports_flow_counts}")
        lines.append(f"  - Speed distribution: {caps.supports_speed_distribution}")
        lines.append(f"  - Headway: {caps.supports_headway}")
        lines.append("")
    
    lines.append("---")
    lines.append("")
    lines.append("*Generated by `scripts/generate_capability_matrix.py`*")
    lines.append("")
    
    return "\n".join(lines)


def main():
    """Generate and save capability matrix."""
    output_file = Path("docs/dataset_capability_matrix.md")
    
    try:
        content = generate_matrix()
        
        # Create directory if needed
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Write file
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print()
        print(f"✓ Capability matrix written to: {output_file}")
        print()
        
        return 0
    
    except Exception as e:
        print(f"✗ Error generating capability matrix: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
