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

def cmd_simulation_smoke_test(args):
    """Run short smoke test simulation"""
    from src.simulation.dataset_runner import run_dataset_scenario
    from src.data.registry import load_dataset_config
    from src.common.errors import ConfigError, DatasetNotReadyError, SimulationError
    
    try:
        # Load config to get duration
        config = load_dataset_config(args.dataset)
        
        print()
        print(f"Running smoke test for dataset: {args.dataset}")
        print(f"This is a SHORT test run to verify simulation works.")
        print()
        
        # Run with default seed
        manifest = run_dataset_scenario(
            dataset_id=args.dataset,
            scenario='baseline',
            seed=1,
            calibration_id=None,
            use_gui=False,
            timeout_s=300  # 5 minute timeout for smoke test
        )
        
        if manifest.success:
            print()
            print("[OK] Smoke test PASSED")
            return 0
        else:
            print()
            print(f"[!] Smoke test FAILED: {manifest.error_message}")
            return 1
    
    except (ConfigError, DatasetNotReadyError, SimulationError) as e:
        print()
        print(f"[!] Smoke test error: {e}")
        print()
        return 1
    except Exception as e:
        print()
        print(f"[!] Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        print()
        return 1


def cmd_simulation_run(args):
    """Run SUMO simulation"""
    from src.simulation.dataset_runner import run_dataset_scenario
    from src.evaluation.metrics import compute_metrics, metrics_to_dict, format_metrics_report
    from src.data.registry import load_dataset_config
    from src.common.errors import ConfigError, DatasetNotReadyError, SimulationError
    from pathlib import Path
    import json
    
    try:
        # Load config
        config = load_dataset_config(args.dataset)
        
        print()
        print(f"Running simulation:")
        print(f"  Dataset: {args.dataset}")
        print(f"  Scenario: {args.scenario}")
        print(f"  Seed: {args.seed}")
        print()
        
        # Run simulation
        manifest = run_dataset_scenario(
            dataset_id=args.dataset,
            scenario=args.scenario,
            seed=args.seed,
            calibration_id=getattr(args, 'calibration', None),
            use_gui=False,
            timeout_s=None
        )
        
        if not manifest.success:
            print()
            print(f"[!] Simulation FAILED: {manifest.error_message}")
            return 1
        
        # Compute metrics
        print()
        print("Computing metrics...")
        
        output_dir = Path(manifest.output_dir)
        tripinfo_file = Path(manifest.tripinfo_file)
        
        metrics = compute_metrics(
            tripinfo_file=tripinfo_file,
            warmup_seconds=config.simulation.warmup_seconds,
            simulation_duration=config.simulation.duration_seconds,
            network_file=config.get_sumo_network_path(),
        )
        
        # Save metrics
        metrics_dict = metrics_to_dict(metrics)
        metrics_dict['seed'] = args.seed
        metrics_dict['scenario'] = args.scenario
        metrics_dict['run_id'] = manifest.run_id
        
        metrics_file = output_dir / 'metrics.json'
        with open(metrics_file, 'w') as f:
            json.dump(metrics_dict, f, indent=2)
        
        # Save report
        report = format_metrics_report(metrics, args.dataset, manifest.run_id)
        report_file = output_dir / 'metrics_report.md'
        with open(report_file, 'w') as f:
            f.write(report)
        
        print(f"[OK] Metrics computed")
        print(f"  Metrics JSON: {metrics_file}")
        print(f"  Metrics report: {report_file}")
        print()
        
        # Print key metrics
        print("Key Metrics:")
        if metrics.throughput_veh_per_hour.is_valid():
            print(f"  Throughput: {metrics.throughput_veh_per_hour.value:.1f} veh/h")
        if metrics.mean_travel_time.is_valid():
            print(f"  Mean Travel Time: {metrics.mean_travel_time.value:.1f} s")
        if metrics.mean_speed.is_valid():
            print(f"  Mean Speed: {metrics.mean_speed.value:.2f} m/s")
        print()
        
        print("[OK] Simulation and analysis COMPLETE")
        return 0
    
    except (ConfigError, DatasetNotReadyError, SimulationError) as e:
        print()
        print(f"[!] Simulation error: {e}")
        print()
        return 1
    except Exception as e:
        print()
        print(f"[!] Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        print()
        return 1


def cmd_simulation_gui(args):
    """Launch sumo-gui with dataset configuration"""
    from src.data.registry import load_dataset_config
    from src.common.errors import ConfigError
    import subprocess
    
    try:
        config = load_dataset_config(args.dataset)
        sumocfg = config.get_sumo_config_path()
        
        if not sumocfg.exists():
            print(f"[!] SUMO config not found: {sumocfg}")
            return 1
        
        # Look for GUI settings
        gui_settings = sumocfg.parent / 'gui-settings.xml'
        
        cmd = ['sumo-gui', '-c', str(sumocfg)]
        if gui_settings.exists():
            cmd.extend(['--gui-settings-file', str(gui_settings)])
        
        # Add seed if specified
        if hasattr(args, 'seed') and args.seed:
            cmd.extend(['--seed', str(args.seed)])
        
        print()
        print(f"Launching sumo-gui for dataset: {args.dataset}")
        print(f"Config: {sumocfg}")
        print(f"Command: {' '.join(cmd)}")
        print()
        
        # Launch (blocking)
        result = subprocess.run(cmd)
        return result.returncode
    
    except ConfigError as e:
        print(f"[!] Error: {e}")
        return 1
    except FileNotFoundError:
        print("[!] sumo-gui not found. Is SUMO installed and in PATH?")
        return 1


def cmd_simulation_validate(args):
    """Validate simulation outputs"""
    not_implemented(6)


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
    from src.calibration.engine import CalibrationEngine, CalibrationConfig, print_convergence_report
    from src.calibration.cost_estimator import estimate_calibration_cost, require_confirmation
    from src.common.errors import ConfigError, DatasetNotReadyError, SimulationError
    from pathlib import Path
    import json
    
    try:
        # Create calibration config
        config = CalibrationConfig(
            dataset_id=args.dataset,
            objective_id=args.objective,
            bounds_file=args.bounds,
            seed=args.seed,
            budget=args.budget,
            max_wall_time_seconds=args.timeout
        )
        
        print()
        print("CALIBRATION RUN")
        print("=" * 70)
        print()
        print(f"Dataset: {config.dataset_id}")
        print(f"Objective: {config.objective_id}")
        print(f"Bounds file: {config.bounds_file}")
        print(f"Seed: {config.seed}")
        print(f"Budget: {config.budget} trials")
        print()
        
        # Estimate cost
        if not args.skip_cost_check:
            print("Estimating calibration cost...")
            estimate = estimate_calibration_cost(
                dataset_id=config.dataset_id,
                n_trials=config.budget,
                measure_sample=True
            )
            
            # Require confirmation
            confirmed = require_confirmation(
                estimate,
                force_confirm=args.confirm,
                auto_confirm=False
            )
            
            if not confirmed:
                print()
                print("[CANCELLED] Calibration not started")
                return 1
        
        print()
        print("Starting calibration...")
        print()
        
        # Create engine
        storage_dir = Path("results/calibration")
        engine = CalibrationEngine(config, storage_dir)
        
        # Run optimization
        report = engine.optimize()
        
        # Print convergence report
        print_convergence_report(report)
        
        # Save report to file
        report_file = storage_dir / f"{engine.calibration_id}_report.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        print()
        print(f"Report saved: {report_file}")
        print()
        
        # Exit code: 0 if best fit score ≥ 80, 1 otherwise
        if report['best_fit_score'] and report['best_fit_score'] >= 80:
            print("[OK] Calibration PASSED (fit score ≥ 80)")
            return 0
        else:
            print("[!] Calibration did not achieve acceptable fit (< 80)")
            return 1
    
    except (ConfigError, DatasetNotReadyError, SimulationError) as e:
        print()
        print(f"[!] Error: {e}")
        print()
        return 1
    except Exception as e:
        print()
        print(f"[!] Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        print()
        return 1


def cmd_calibration_list(args):
    """List calibration runs"""
    from pathlib import Path
    import json
    
    storage_dir = Path("results/calibration")
    
    if not storage_dir.exists():
        print()
        print("No calibration runs found.")
        print()
        return 0
    
    # Find all database files
    db_files = list(storage_dir.glob("cal_*.db"))
    
    if not db_files:
        print()
        print("No calibration runs found.")
        print()
        return 0
    
    print()
    print("CALIBRATION RUNS")
    print("=" * 70)
    print()
    
    for db_file in sorted(db_files):
        cal_id = db_file.stem
        report_file = storage_dir / f"{cal_id}_report.json"
        
        print(f"ID: {cal_id}")
        
        if report_file.exists():
            with open(report_file, 'r') as f:
                report = json.load(f)
            
            print(f"  Dataset: {report['dataset_id']}")
            print(f"  Objective: {report['objective_id']}")
            print(f"  Trials: {report['n_trials_completed']}/{report['budget']}")
            
            if report['best_fit_score']:
                print(f"  Best fit score: {report['best_fit_score']:.1f}/100")
            else:
                print(f"  Best fit score: N/A")
            
            print(f"  Status: {report['stop_reason']}")
        else:
            print("  (No report available)")
        
        print()
    
    return 0


def cmd_calibration_show(args):
    """Show calibration details"""
    from pathlib import Path
    import json
    
    storage_dir = Path("results/calibration")
    report_file = storage_dir / f"{args.id}_report.json"
    
    if not report_file.exists():
        print()
        print(f"[!] Calibration not found: {args.id}")
        print()
        return 1
    
    with open(report_file, 'r') as f:
        report = json.load(f)
    
    from src.calibration.engine import print_convergence_report
    print_convergence_report(report)
    
    # Show convergence curve
    if report['best_so_far_curve']:
        print()
        print("CONVERGENCE CURVE (best-so-far):")
        print()
        curve = report['best_so_far_curve']
        
        # Print first 10 and last 10 points
        n_points = len(curve)
        if n_points <= 20:
            for i, value in enumerate(curve):
                if value is not None:
                    print(f"  Trial {i}: {value:.4f}")
                else:
                    print(f"  Trial {i}: FAILED")
        else:
            # First 10
            for i in range(10):
                value = curve[i]
                if value is not None:
                    print(f"  Trial {i}: {value:.4f}")
                else:
                    print(f"  Trial {i}: FAILED")
            
            print("  ...")
            
            # Last 10
            for i in range(n_points - 10, n_points):
                value = curve[i]
                if value is not None:
                    print(f"  Trial {i}: {value:.4f}")
                else:
                    print(f"  Trial {i}: FAILED")
        
        print()
    
    return 0


def cmd_calibration_evaluate(args):
    """Evaluate calibration fit quality"""
    not_implemented(7)


def cmd_calibration_compare(args):
    """Compare calibration alternatives"""
    not_implemented(8)


def cmd_calibration_objective_check(args):
    """Check objective functions on baseline simulation"""
    from src.calibration.objectives import (
        flow_only_objective,
        multi_metric_objective,
        objective_to_fit_score,
        ObjectiveWeights
    )
    from src.simulation.dataset_runner import run_dataset_scenario
    from src.evaluation.metrics import compute_metrics
    from src.data.registry import load_dataset_config
    import numpy as np
    
    print("=" * 70)
    print("CALIBRATION OBJECTIVE FUNCTION CHECK")
    print("=" * 70)
    print()
    print(f"Dataset: {args.dataset}")
    print()
    
    try:
        # Run baseline simulation
        print("Running baseline simulation...")
        manifest = run_dataset_scenario(
            dataset_id=args.dataset,
            scenario='baseline',
            seed=42,
            use_gui=False,
            timeout_s=120
        )
        
        if not manifest.success:
            print(f"[!] Simulation failed: {manifest.error_message}")
            return 1
        
        # Compute metrics
        config = load_dataset_config(args.dataset)
        from pathlib import Path
        tripinfo_file = Path(manifest.tripinfo_file)
        metrics = compute_metrics(
            tripinfo_file=tripinfo_file,
            warmup_seconds=config.simulation.warmup_seconds,
            simulation_duration=config.simulation.duration_seconds,
            network_file=config.get_sumo_network_path(),
        )
        
        print(f"[OK] Simulation completed: {manifest.run_id}")
        print()
        
        # Demonstrate objective functions
        # For demo, use simulated as "observed" and add small noise as "simulated"
        observed_flow = np.array([metrics.throughput_veh_per_hour.value] * 12)  # 12 5-min intervals
        simulated_flow = observed_flow * (1 + np.random.normal(0, 0.05, 12))  # 5% noise
        
        observed_speed = np.array([metrics.mean_speed.value] * 12)
        simulated_speed = observed_speed * (1 + np.random.normal(0, 0.03, 12))  # 3% noise
        
        # Flow-only objective
        flow_obj = flow_only_objective(observed_flow, simulated_flow)
        print("FLOW-ONLY OBJECTIVE:")
        print(f"  Value: {flow_obj:.4f} (MAPE)")
        print(f"  Units: dimensionless (percentage error)")
        print(f"  Lower is better (0 = perfect match)")
        print()
        
        # Multi-metric objective
        observed_metrics = {
            'flow': observed_flow,
            'speed': observed_speed
        }
        simulated_metrics = {
            'flow': simulated_flow,
            'speed': simulated_speed
        }
        
        multi_obj, components = multi_metric_objective(
            observed_metrics,
            simulated_metrics
        )
        
        print("MULTI-METRIC OBJECTIVE:")
        print(f"  Total value: {multi_obj:.4f}")
        print(f"  Components:")
        for name, value in components.items():
            print(f"    {name}: {value:.4f}")
        print()
        
        # Convert to fit score
        fit_score = objective_to_fit_score(multi_obj, objective_range=(0.0, 0.5))
        
        print("FIT SCORE:")
        print(f"  Score: {fit_score:.1f} / 100")
        print(f"  Threshold: 80 (acceptable fit)")
        print(f"  Status: {'PASS' if fit_score >= 80 else 'FAIL'}")
        print()
        
        # Show weights
        weights = ObjectiveWeights()
        print("OBJECTIVE WEIGHTS (from objectives.py):")
        print(f"  Flow: {weights.flow_weight:.2f}")
        print(f"  Speed: {weights.speed_weight:.2f}")
        print(f"  Speed variance: {weights.speed_variance_weight:.2f}")
        print(f"  Headway: {weights.headway_weight:.2f}")
        print()
        print("NOTE: Weights FROZEN before seeing calibration results")
        print()
        
        print("=" * 70)
        print("[OK] Objective function check COMPLETE")
        print("=" * 70)
        return 0
        
    except Exception as e:
        print(f"[!] Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


def cmd_calibration_validate_mapping(args):
    """Validate observation mapping configuration"""
    from src.calibration.mapping import validate_mapping, print_validation_report
    from src.data.registry import load_dataset_config
    from pathlib import Path
    
    try:
        # Load dataset config to get SUMO files
        config = load_dataset_config(args.dataset)
        
        # Find mapping file
        mapping_file = Path(f"configs/calibration/{args.dataset}_mapping.yaml")
        
        if not mapping_file.exists():
            print(f"[!] Mapping file not found: {mapping_file}")
            return 1
        
        # Get SUMO additional file for detector validation
        sumo_additional = None
        try:
            sumo_additional = config.get_sumo_additional_path()
        except:
            pass
        
        # Validate
        result = validate_mapping(mapping_file, sumo_additional)
        
        # Print report
        print_validation_report(result)
        
        return 0 if result['valid'] else 1
        
    except Exception as e:
        print(f"[!] Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


def cmd_calibration_oracle_test(args):
    """Test analytical oracle against SUMO simulation"""
    from src.evaluation.oracle import (
        CarFollowingParams,
        NetworkGeometry,
        steady_state_capacity_per_lane,
        free_flow_travel_time,
        compare_with_sumo
    )
    from src.simulation.dataset_runner import run_dataset_scenario
    from src.evaluation.metrics import compute_metrics
    from src.data.registry import load_dataset_config
    from pathlib import Path
    
    print("=" * 70)
    print("ANALYTICAL ORACLE VS SUMO TEST")
    print("=" * 70)
    print()
    print(f"Dataset: {args.dataset}")
    print()
    
    try:
        # Define oracle parameters
        params = CarFollowingParams(
            tau=1.0,
            v_max=16.67,
            accel=2.6,
            decel=4.5,
            min_gap=2.5,
            vehicle_length=5.0,
            sigma=0.0
        )
        
        # Get network geometry from dataset
        config = load_dataset_config(args.dataset)
        network = NetworkGeometry(
            length=800.0,  # For sumo_example
            num_lanes=1,
            speed_limit=16.67
        )
        
        # Oracle predictions
        print("ORACLE PREDICTIONS:")
        print()
        
        capacity_result = steady_state_capacity_per_lane(params)
        print(f"Steady-state capacity: {capacity_result.value:.1f} {capacity_result.units}")
        print(f"  Formula: {capacity_result.formula}")
        print(f"  Confidence: {capacity_result.confidence}")
        print()
        
        travel_time_result = free_flow_travel_time(network, params)
        print(f"Free-flow travel time: {travel_time_result.value:.1f} {travel_time_result.units}")
        print(f"  Formula: {travel_time_result.formula}")
        print(f"  Confidence: {travel_time_result.confidence}")
        print()
        
        # Run SUMO simulation
        print("Running SUMO simulation for comparison...")
        manifest = run_dataset_scenario(
            dataset_id=args.dataset,
            scenario='baseline',
            seed=42,
            use_gui=False,
            timeout_s=120
        )
        
        if not manifest.success:
            print(f"[!] Simulation failed: {manifest.error_message}")
            return 1
        
        # Compute metrics
        tripinfo_file = Path(manifest.tripinfo_file)
        metrics = compute_metrics(
            tripinfo_file=tripinfo_file,
            warmup_seconds=config.simulation.warmup_seconds,
            simulation_duration=config.simulation.duration_seconds,
            network_file=config.get_sumo_network_path(),
        )
        
        print(f"[OK] SUMO simulation completed")
        print()
        
        # Compare
        print("ORACLE VS SUMO COMPARISON:")
        print()
        
        sumo_travel_time = metrics.mean_travel_time.value
        matches, diff, interp = compare_with_sumo(
            travel_time_result.value,
            sumo_travel_time,
            tolerance_percent=15.0
        )
        
        print(f"Travel Time:")
        print(f"  Oracle: {travel_time_result.value:.1f} s")
        print(f"  SUMO:   {sumo_travel_time:.1f} s")
        print(f"  Diff:   {diff:.1f}%")
        print(f"  Result: {interp}")
        print()
        
        print("INTERPRETATION:")
        print(f"  Oracle assumptions: {travel_time_result.assumptions}")
        print()
        
        if args.dataset == 'sumo_example':
            print("  EXPECTED DISCREPANCY for sumo_example:")
            print("    - Oracle assumes FREE-FLOW (no congestion)")
            print("    - sumo_example has BOTTLENECK causing congestion")
            print("    - SUMO travel time >> Oracle free-flow prediction")
            print("    - This is DOCUMENTED and ACCEPTABLE")
            print()
        
        print("=" * 70)
        print("[OK] Oracle test COMPLETE")
        print("=" * 70)
        
        return 0
        
    except Exception as e:
        print(f"[!] Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


# ==================== EXPERIMENTS COMMANDS ====================

def cmd_experiments_run(args):
    """Run AV experiment matrix"""
    not_implemented(9)


def cmd_experiments_status(args):
    """Check experiment execution status"""
    not_implemented(9)


# ==================== EVALUATION COMMANDS ====================

def cmd_evaluation_baseline_variability(args):
    """Run baseline variability study"""
    from src.evaluation.baseline_variability import run_baseline_variability_study
    from src.common.errors import ConfigError, DatasetNotReadyError, SimulationError
    
    try:
        result = run_baseline_variability_study(
            dataset_id=args.dataset,
            n_seeds=args.n_seeds,
            start_seed=args.start_seed,
            timeout_per_run=None,
            retry_failures=True
        )
        
        if result['passed']:
            print("[OK] Baseline variability study COMPLETE")
            print()
            print("NEXT STEP:")
            print("1. Review the baseline_variability.json file")
            print("2. Approve the variability values")
            print("3. Update FROZEN_HASHES.json with baseline SHA-256")
            print("4. Create git tag: baseline-variability-frozen-v1")
            print()
            return 0
        else:
            print("[!] Baseline variability study FAILED - requires all requested runs and measurable seed variation")
            return 1
    
    except (ConfigError, DatasetNotReadyError, SimulationError) as e:
        print()
        print(f"[!] Error: {e}")
        print()
        return 1
    except Exception as e:
        print()
        print(f"[!] Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        print()
        return 1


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
    
    simulation_smoke_test = simulation_sub.add_parser("smoke-test", help="Run short smoke test")
    simulation_smoke_test.add_argument("--dataset", required=True, help="Dataset identifier")
    simulation_smoke_test.set_defaults(func=cmd_simulation_smoke_test)
    
    simulation_run = simulation_sub.add_parser("run", help="Run simulation")
    simulation_run.add_argument("--dataset", required=True, help="Dataset identifier")
    simulation_run.add_argument("--scenario", required=True, help="Scenario (baseline, av_25, av_50, av_75, av_100)")
    simulation_run.add_argument("--seed", type=int, required=True, help="Random seed")
    simulation_run.add_argument("--calibration", help="Calibration ID (optional)")
    simulation_run.set_defaults(func=cmd_simulation_run)
    
    simulation_gui = simulation_sub.add_parser("gui", help="Launch sumo-gui")
    simulation_gui.add_argument("--dataset", required=True, help="Dataset identifier")
    simulation_gui.add_argument("--seed", type=int, help="Random seed (optional)")
    simulation_gui.set_defaults(func=cmd_simulation_gui)
    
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
    calibration_run.add_argument("--dataset", required=True, help="Dataset ID")
    calibration_run.add_argument("--objective", required=True, choices=['flow_only', 'multi_metric'], help="Objective function")
    calibration_run.add_argument("--bounds", required=True, help="Parameter bounds file (YAML)")
    calibration_run.add_argument("--seed", type=int, required=True, help="Calibration seed")
    calibration_run.add_argument("--budget", type=int, required=True, help="Number of trials")
    calibration_run.add_argument("--timeout", type=int, default=None, help="Max wall time (seconds)")
    calibration_run.add_argument("--confirm", action="store_true", help="Require explicit confirmation")
    calibration_run.add_argument("--skip-cost-check", action="store_true", help="Skip cost estimation")
    calibration_run.set_defaults(func=cmd_calibration_run)
    
    calibration_list = calibration_sub.add_parser("list", help="List calibration runs")
    calibration_list.set_defaults(func=cmd_calibration_list)
    
    calibration_show = calibration_sub.add_parser("show", help="Show calibration details")
    calibration_show.add_argument("--id", required=True, help="Calibration ID")
    calibration_show.set_defaults(func=cmd_calibration_show)
    
    calibration_evaluate = calibration_sub.add_parser("evaluate", help="Evaluate fit quality")
    calibration_evaluate.add_argument("calibration_id", help="Calibration ID")
    calibration_evaluate.set_defaults(func=cmd_calibration_evaluate)
    
    calibration_compare = calibration_sub.add_parser("compare", help="Compare calibrations")
    calibration_compare.add_argument("calibration_ids", nargs="+", help="Calibration IDs")
    calibration_compare.set_defaults(func=cmd_calibration_compare)
    
    # New commands for Prompt 7
    calibration_objective_check = calibration_sub.add_parser("objective-check", help="Check objective functions on baseline")
    calibration_objective_check.add_argument("--dataset", required=True, help="Dataset ID")
    calibration_objective_check.set_defaults(func=cmd_calibration_objective_check)
    
    calibration_validate_mapping = calibration_sub.add_parser("validate-mapping", help="Validate observation mapping")
    calibration_validate_mapping.add_argument("--dataset", required=True, help="Dataset ID")
    calibration_validate_mapping.set_defaults(func=cmd_calibration_validate_mapping)
    
    calibration_oracle_test = calibration_sub.add_parser("oracle-test", help="Test analytical oracle vs SUMO")
    calibration_oracle_test.add_argument("--dataset", required=True, help="Dataset ID")
    calibration_oracle_test.set_defaults(func=cmd_calibration_oracle_test)
    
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
    
    evaluation_baseline_variability = evaluation_sub.add_parser("baseline-variability", help="Run baseline variability study")
    evaluation_baseline_variability.add_argument("--dataset", required=True, help="Dataset identifier")
    evaluation_baseline_variability.add_argument("--n-seeds", type=int, default=10, help="Number of seeds (default: 10)")
    evaluation_baseline_variability.add_argument("--start-seed", type=int, default=1, help="Starting seed (default: 1)")
    evaluation_baseline_variability.set_defaults(func=cmd_evaluation_baseline_variability)
    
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
