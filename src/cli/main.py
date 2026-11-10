"""
ROBO-28 CLI - Main Entry Point

Command groups:
- datasets: Dataset management
- simulation: SUMO simulation execution
- calibration: Parameter calibration
- experiments: AV experiment matrix
- evaluation: Results analysis
- pipeline: End-to-end workflows
"""

import sys
import argparse
from pathlib import Path


def not_implemented(phase: int):
    """Exit with NOT IMPLEMENTED message for stub commands"""
    print(f"NOT IMPLEMENTED (phase {phase})")
    sys.exit(2)


# ==================== ENV COMMANDS ====================

def cmd_env_check(args):
    """Check environment and dependencies"""
    import subprocess
    result = subprocess.run(
        [sys.executable, "scripts/verify_environment.py"],
        cwd=Path(__file__).parent.parent.parent
    )
    sys.exit(result.returncode)

def cmd_datasets_list(args):
    """List available datasets"""
    from src.data.registry import list_datasets_with_status
    
    datasets = list_datasets_with_status()
    
    if not datasets:
        print("No datasets configured.")
        print("Dataset configs should be in: configs/datasets/*.yaml")
        return 0
    
    # Header
    print()
    print(f"{'ID':<20} {'Kind':<15} {'Status':<30} {'Description':<40}")
    print("=" * 105)
    
    # Rows
    for ds in datasets:
        desc_short = ds["description"][:37] + "..." if len(ds["description"]) > 40 else ds["description"]
        
        # Status symbol
        if "READY" in ds["status"]:
            status_symbol = "[OK]"
        elif "BLOCKED" in ds["status"]:
            status_symbol = "[!]"
        else:
            status_symbol = "[?]"
        
        print(f"{ds['id']:<20} {ds['kind']:<15} {status_symbol} {ds['status']:<27} {desc_short:<40}")
    
    print()
    print(f"Total: {len(datasets)} dataset(s)")
    print()
    
    return 0


def cmd_datasets_info(args):
    """Show dataset information"""
    from src.data.registry import load_dataset_config
    from src.common.errors import ConfigError
    
    try:
        config = load_dataset_config(args.dataset_id)
        
        print()
        print(f"Dataset: {config.id}")
        print("=" * 70)
        print()
        print(f"Description: {config.description}")
        print(f"Kind: {config.kind}")
        print(f"Synthetic: {config.is_synthetic}")
        print(f"Empirical: {config.is_empirical}")
        print()
        
        print("Capabilities:")
        caps = config.capabilities
        print(f"  - Trajectories: {caps.supports_trajectories}")
        print(f"  - Flow counts: {caps.supports_flow_counts}")
        print(f"  - Speed distribution: {caps.supports_speed_distribution}")
        print(f"  - Headway: {caps.supports_headway}")
        print(f"  - Occupancy: {caps.supports_occupancy}")
        print(f"  - Lane changes: {caps.supports_lane_changes}")
        print()
        
        print(f"SUMO network: {config.get_sumo_network_path()}")
        print(f"SUMO routes: {config.get_sumo_routes_path()}")
        print(f"SUMO config: {config.get_sumo_config_path()}")
        print()
        
        if config.observations:
            print(f"Observations ({len(config.observations)}):")
            for obs in config.observations:
                print(f"  - {obs.name}: {obs.quantity} [{obs.units}]")
            print()
        
        if config.citation:
            print("Citation:")
            for line in config.citation.strip().split('\n'):
                print(f"  {line}")
            print()
        
        return 0
    
    except ConfigError as e:
        print(f"Error: {e}")
        return 1


def cmd_datasets_validate(args):
    """Validate dataset completeness"""
    from src.data.readiness import check_readiness
    from src.common.errors import ConfigError
    
    try:
        result = check_readiness(args.dataset_id)
        
        print()
        print(f"Dataset Validation: {result.dataset_id}")
        print("=" * 70)
        print()
        
        for finding in result.findings:
            print(f"  {finding}")
        
        print()
        print(f"Status: {result.status}")
        print(f"Checked at: {result.checked_at}")
        print()
        
        # Exit code: 0 for READY, 1 for BLOCKED
        if result.is_ready():
            print("✓ Dataset is ready for use")
            return 0
        elif result.is_blocked():
            print("✗ Dataset is blocked (see findings above)")
            return 1
        else:
            print("? Dataset status unknown")
            return 2
    
    except ConfigError as e:
        print()
        print(f"✗ Configuration Error: {e}")
        print()
        return 1
    except Exception as e:
        print()
        print(f"✗ Validation Error: {e}")
        print()
        return 1


def cmd_data_prepare(args):
    """Prepare/process dataset"""
    from src.data.registry import load_dataset_config
    from src.data.ngsim import NgsimAdapter
    from src.data.pems import PemsAdapter
    from src.common.errors import ConfigError, DatasetNotReadyError
    
    try:
        config = load_dataset_config(args.dataset)
        
        print()
        print(f"Preparing dataset: {config.id}")
        print(f"Kind: {config.kind}")
        print("=" * 70)
        print()
        
        # Get appropriate adapter
        if config.kind == "trajectory":
            adapter = NgsimAdapter(config)
        elif config.kind == "aggregate_flow":
            adapter = PemsAdapter(config)
        elif config.kind == "synthetic":
            # For synthetic, just create placeholder processed directory
            from pathlib import Path
            processed_path = Path(config.processed_data_path)
            processed_path.mkdir(parents=True, exist_ok=True)
            
            # Copy metadata
            import shutil
            import json
            data_dir = config.get_dataset_root() / "data"
            if (data_dir / "metadata.json").exists():
                shutil.copy(data_dir / "metadata.json", processed_path / "metadata.json")
            
            print(f"✓ Synthetic dataset ready: {processed_path}")
            return 0
        else:
            print(f"✗ Unknown dataset kind: {config.kind}")
            return 1
        
        # Prepare data
        output_dir = adapter.prepare(force=args.force)
        
        print()
        print(f"✓ Dataset prepared successfully")
        print(f"  Output directory: {output_dir}")
        print()
        
        return 0
    
    except DatasetNotReadyError as e:
        print()
        print(f"✗ Dataset Not Ready: {e}")
        print()
        print("See docs/datasets/DATA_ACQUISITION.md for procurement instructions.")
        print()
        return 1
    
    except ConfigError as e:
        print()
        print(f"✗ Configuration Error: {e}")
        print()
        return 1
    
    except Exception as e:
        print()
        print(f"✗ Processing Error: {e}")
        import traceback
        traceback.print_exc()
        print()
        return 1


def cmd_data_inspect(args):
    """Inspect processed dataset"""
    from src.data.registry import get_dataset_adapter
    from src.common.errors import ConfigError, DatasetNotReadyError
    
    try:
        adapter = get_dataset_adapter(args.dataset)
        
        print()
        print(f"Dataset Inspection: {args.dataset}")
        print("=" * 70)
        print()
        
        description = adapter.describe()
        
        if description.get("status") == "not_processed":
            print(f"✗ {description['message']}")
            return 1
        
        # Print properties
        if "properties" in description:
            print("Properties:")
            for key, value in description["properties"].items():
                print(f"  {key}: {value}")
            print()
        
        # Print quality report
        if "quality_report" in description:
            print("Quality Report:")
            for key, value in description["quality_report"].items():
                print(f"  {key}: {value}")
            print()
        
        # Print capabilities
        if "capabilities" in description:
            print("Capabilities:")
            for key, value in description["capabilities"].items():
                print(f"  {key}: {value}")
            print()
        
        # Print limitations
        if "limitations" in description:
            print("Limitations:")
            for limitation in description["limitations"]:
                print(f"  - {limitation}")
            print()
        
        print("✓ Inspection complete")
        return 0
    
    except (ConfigError, DatasetNotReadyError) as e:
        print()
        print(f"✗ Error: {e}")
        print()
        return 1
    except Exception as e:
        print()
        print(f"✗ Inspection Error: {e}")
        print()
        return 1


# ==================== SIMULATION COMMANDS ====================

def cmd_simulation_run(args):
    """Run SUMO simulation"""
    not_implemented(4)


def cmd_simulation_validate(args):
    """Validate simulation outputs"""
    not_implemented(4)


def cmd_simulation_validate_assets(args):
    """Validate SUMO asset files for a dataset"""
    from src.network.validate_assets import validate_assets
    from src.common.errors import ConfigError, DatasetNotReadyError
    
    try:
        print()
        print(f"Validating SUMO assets: {args.dataset}")
        print("=" * 70)
        print()
        
        result = validate_assets(args.dataset)
        
        # Print findings
        for finding in result.findings:
            print(f"  {finding}")
        
        print()
        
        if result.success:
            print("[OK] All asset validation checks passed")
            print()
            return 0
        else:
            print("[!] Asset validation failed (see findings above)")
            print()
            return 1
    
    except (ConfigError, DatasetNotReadyError, FileNotFoundError) as e:
        print()
        print(f"[!] Validation Error: {e}")
        print()
        return 1
    except Exception as e:
        print()
        print(f"[!] Unexpected Error: {e}")
        import traceback
        traceback.print_exc()
        print()
        return 1


# ==================== CALIBRATION COMMANDS ====================

def cmd_calibration_run(args):
    """Run calibration optimization"""
    not_implemented(7)


def cmd_calibration_evaluate(args):
    """Evaluate calibration fit quality"""
    not_implemented(7)


def cmd_calibration_compare(args):
    """Compare calibration alternatives"""
    not_implemented(8)


# ==================== EXPERIMENTS COMMANDS ====================

def cmd_experiments_run(args):
    """Run AV experiment matrix"""
    not_implemented(9)


def cmd_experiments_status(args):
    """Check experiment execution status"""
    not_implemented(9)


# ==================== EVALUATION COMMANDS ====================

def cmd_evaluation_stability(args):
    """Compute conclusion stability metrics"""
    not_implemented(11)


def cmd_evaluation_sensitivity(args):
    """Run sensitivity analysis"""
    not_implemented(11)


def cmd_evaluation_validate(args):
    """Run held-out validation"""
    not_implemented(12)


# ==================== PIPELINE COMMANDS ====================

def cmd_pipeline_baseline(args):
    """Run baseline pipeline (O2)"""
    not_implemented(6)


def cmd_pipeline_full(args):
    """Run full experiment pipeline"""
    not_implemented(13)


# ==================== MAIN ====================

def create_parser():
    """Create argument parser with all command groups"""
    parser = argparse.ArgumentParser(
        prog="robo28",
        description="ROBO-28: Traffic Simulation Calibration for Autonomous Transport Studies",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        "--version",
        action="version",
        version="robo28 0.1.0"
    )
    
    subparsers = parser.add_subparsers(dest="command_group", help="Command groups")
    
    # ==================== ENV ====================
    env_parser = subparsers.add_parser("env", help="Environment checks")
    env_sub = env_parser.add_subparsers(dest="env_command")
    
    env_check = env_sub.add_parser("check", help="Check environment and dependencies")
    env_check.set_defaults(func=cmd_env_check)
    
    # ==================== DATASETS ====================
    datasets_parser = subparsers.add_parser("datasets", help="Dataset management")
    datasets_sub = datasets_parser.add_subparsers(dest="datasets_command")
    
    datasets_list = datasets_sub.add_parser("list", help="List available datasets")
    datasets_list.set_defaults(func=cmd_datasets_list)
    
    datasets_info = datasets_sub.add_parser("info", help="Show dataset information")
    datasets_info.add_argument("dataset_id", help="Dataset identifier")
    datasets_info.set_defaults(func=cmd_datasets_info)
    
    datasets_validate = datasets_sub.add_parser("validate", help="Validate dataset")
    datasets_validate.add_argument("--dataset", required=True, dest="dataset_id", help="Dataset identifier")
    datasets_validate.set_defaults(func=cmd_datasets_validate)
    
    # ==================== DATA ====================
    data_parser = subparsers.add_parser("data", help="Data preparation and inspection")
    data_sub = data_parser.add_subparsers(dest="data_command")
    
    data_prepare = data_sub.add_parser("prepare", help="Prepare/process dataset")
    data_prepare.add_argument("--dataset", required=True, help="Dataset identifier")
    data_prepare.add_argument("--force", action="store_true", help="Force reprocessing")
    data_prepare.set_defaults(func=cmd_data_prepare)
    
    data_inspect = data_sub.add_parser("inspect", help="Inspect processed dataset")
    data_inspect.add_argument("--dataset", required=True, help="Dataset identifier")
    data_inspect.set_defaults(func=cmd_data_inspect)
    
    # ==================== SIMULATION ====================
    simulation_parser = subparsers.add_parser("simulation", help="SUMO simulation")
    simulation_sub = simulation_parser.add_subparsers(dest="simulation_command")
    
    simulation_run = simulation_sub.add_parser("run", help="Run simulation")
    simulation_run.add_argument("--config", required=True, help="Configuration file")
    simulation_run.add_argument("--seed", type=int, help="Random seed")
    simulation_run.set_defaults(func=cmd_simulation_run)
    
    simulation_validate = simulation_sub.add_parser("validate", help="Validate outputs")
    simulation_validate.add_argument("run_id", help="Run identifier")
    simulation_validate.set_defaults(func=cmd_simulation_validate)
    
    simulation_validate_assets = simulation_sub.add_parser("validate-assets", help="Validate SUMO asset files")
    simulation_validate_assets.add_argument("--dataset", required=True, help="Dataset identifier")
    simulation_validate_assets.set_defaults(func=cmd_simulation_validate_assets)
    
    # ==================== CALIBRATION ====================
    calibration_parser = subparsers.add_parser("calibration", help="Parameter calibration")
    calibration_sub = calibration_parser.add_subparsers(dest="calibration_command")
    
    calibration_run = calibration_sub.add_parser("run", help="Run calibration")
    calibration_run.add_argument("--config", required=True, help="Calibration config")
    calibration_run.add_argument("--dataset", required=True, help="Dataset ID")
    calibration_run.set_defaults(func=cmd_calibration_run)
    
    calibration_evaluate = calibration_sub.add_parser("evaluate", help="Evaluate fit quality")
    calibration_evaluate.add_argument("calibration_id", help="Calibration ID")
    calibration_evaluate.set_defaults(func=cmd_calibration_evaluate)
    
    calibration_compare = calibration_sub.add_parser("compare", help="Compare calibrations")
    calibration_compare.add_argument("calibration_ids", nargs="+", help="Calibration IDs")
    calibration_compare.set_defaults(func=cmd_calibration_compare)
    
    # ==================== EXPERIMENTS ====================
    experiments_parser = subparsers.add_parser("experiments", help="AV experiments")
    experiments_sub = experiments_parser.add_subparsers(dest="experiments_command")
    
    experiments_run = experiments_sub.add_parser("run", help="Run experiment matrix")
    experiments_run.add_argument("--config", required=True, help="Experiment config")
    experiments_run.set_defaults(func=cmd_experiments_run)
    
    experiments_status = experiments_sub.add_parser("status", help="Check status")
    experiments_status.add_argument("experiment_id", help="Experiment ID")
    experiments_status.set_defaults(func=cmd_experiments_status)
    
    # ==================== EVALUATION ====================
    evaluation_parser = subparsers.add_parser("evaluation", help="Results evaluation")
    evaluation_sub = evaluation_parser.add_subparsers(dest="evaluation_command")
    
    evaluation_stability = evaluation_sub.add_parser("stability", help="Conclusion stability")
    evaluation_stability.add_argument("experiment_id", help="Experiment ID")
    evaluation_stability.set_defaults(func=cmd_evaluation_stability)
    
    evaluation_sensitivity = evaluation_sub.add_parser("sensitivity", help="Sensitivity analysis")
    evaluation_sensitivity.add_argument("experiment_id", help="Experiment ID")
    evaluation_sensitivity.set_defaults(func=cmd_evaluation_sensitivity)
    
    evaluation_validate = evaluation_sub.add_parser("validate", help="Held-out validation")
    evaluation_validate.add_argument("--calibration", required=True, help="Calibration ID")
    evaluation_validate.set_defaults(func=cmd_evaluation_validate)
    
    # ==================== PIPELINE ====================
    pipeline_parser = subparsers.add_parser("pipeline", help="End-to-end pipelines")
    pipeline_sub = pipeline_parser.add_subparsers(dest="pipeline_command")
    
    pipeline_baseline = pipeline_sub.add_parser("baseline", help="Baseline pipeline (O2)")
    pipeline_baseline.add_argument("--config", required=True, help="Pipeline config")
    pipeline_baseline.set_defaults(func=cmd_pipeline_baseline)
    
    pipeline_full = pipeline_sub.add_parser("full", help="Full experiment pipeline")
    pipeline_full.add_argument("--config", required=True, help="Pipeline config")
    pipeline_full.set_defaults(func=cmd_pipeline_full)
    
    return parser


def main():
    """Main CLI entry point"""
    parser = create_parser()
    args = parser.parse_args()
    
    # If no command specified, show help
    if not args.command_group:
        parser.print_help()
        return 0
    
    # Execute command if it has a function
    if hasattr(args, 'func'):
        return args.func(args)
    else:
        # Subcommand group selected but no command
        parser.parse_args([args.command_group, "--help"])
        return 0


if __name__ == "__main__":
    sys.exit(main())
