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
        
        status_symbols = str.maketrans({"✓": "[OK]", "✗": "[ERROR]", "⚠": "[WARN]", "→": "->"})
        for finding in result.findings:
            print(f"  {finding.translate(status_symbols)}")
        
        print()
        print(f"Status: {result.status}")
        print(f"Checked at: {result.checked_at}")
        print()
        
        # Exit code: 0 for READY, 1 for BLOCKED
        if result.is_ready():
            print("[OK] Dataset is ready for use")
            return 0
        elif result.is_blocked():
            print("[BLOCKED] Dataset is blocked (see findings above)")
            return 1
        else:
            print("? Dataset status unknown")
            return 2
    
    except ConfigError as e:
        print()
        print(f"[ERROR] Configuration Error: {e}")
        print()
        return 1
    except Exception as e:
        print()
        print(f"[ERROR] Validation Error: {e}")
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
            
            print(f"[OK] Synthetic dataset ready: {processed_path}")
            return 0
        else:
            print(f"[!] Unknown dataset kind: {config.kind}")
            return 1
        
        # Prepare data
        output_dir = adapter.prepare(force=args.force)
        
        print()
        print("[OK] Dataset prepared successfully")
        print(f"  Output directory: {output_dir}")
        print()
        
        return 0
    
    except DatasetNotReadyError as e:
        print()
        print(f"[!] Dataset Not Ready: {e}")
        print()
        print("See docs/datasets/DATA_ACQUISITION.md for procurement instructions.")
        print()
        return 1
    
    except ConfigError as e:
        print()
        print(f"[!] Configuration Error: {e}")
        print()
        return 1
    
    except Exception as e:
        print()
        print(f"[!] Processing Error: {e}")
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
            use_gui=args.gui,
            timeout_s=None,
            duration_override_seconds=args.duration,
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
            warmup_seconds=manifest.warmup_sim_seconds,
            simulation_duration=manifest.duration_sim_seconds,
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
    if args.scenario is not None or args.reference is not None or args.no_gui or args.duration is not None:
        return cmd_simulation_inspect(args)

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


def cmd_simulation_inspect(args):
    from src.common.errors import Robo28Error
    from src.simulation.dataset_runner import run_dataset_scenario
    from src.visualization.inspector import Inspector

    scenario = args.scenario or "baseline"
    reference = args.reference or "first_hv"
    try:
        manifest = run_dataset_scenario(
            args.dataset, scenario, seed=args.seed if args.seed is not None else 1,
            use_gui=not args.no_gui, duration_override_seconds=args.duration,
            inspector_factory=lambda path: Inspector(path, args.dataset, scenario, reference, gui=not args.no_gui),
        )
    except (OSError, Robo28Error) as error:
        print(f"[!] {error}")
        return 1
    evidence = manifest.inspection
    print(f"Inspector CSV: {evidence['csv']}")
    print(f"Samples with reference: {evidence['samples_with_reference']}")
    print(f"Screenshot: {evidence['screenshot'] or evidence['screenshot_status']}")
    for warning in evidence["gui_warnings"]:
        print(f"[!] {warning}")
    if not evidence["samples_with_reference"]:
        print(f"[!] No live vehicle matched {reference!r}")
        return 2
    return 0 if manifest.success else 1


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

def cmd_calibration_sensitivity(args):
    """Run the low, midpoint and high sensitivity gate for each free parameter."""
    from src.calibration.sensitivity_check import run_sensitivity, sensitivity_path
    from src.data.registry import load_dataset_config
    try:
        report = run_sensitivity(args.dataset, args.bounds, args.seed)
        status = "PASS" if report["passed"] else "FAIL"
        print(f"SYNTHETIC sensitivity gate: {status}")
        print(f"Evidence: {sensitivity_path(load_dataset_config(args.dataset))}")
        return 0 if report["passed"] else 1
    except Exception as error:
        print(f"[!] {type(error).__name__}: {error}")
        return 1


def cmd_calibration_run(args):
    """Run or resume a sensitivity-gated Optuna calibration."""
    from pathlib import Path
    import json

    from src.calibration.engine import CalibrationEngine, CalibrationConfig, print_convergence_report
    from src.calibration.cost_estimator import estimate_calibration_cost, check_cost_limits, print_cost_estimate
    from src.calibration.sensitivity_check import require_supported_dataset

    try:
        require_supported_dataset(args.dataset)
        config = CalibrationConfig(
            dataset_id=args.dataset, objective_id=args.objective, bounds_file=args.bounds,
            seed=args.seed, budget=args.budget, max_wall_time_seconds=args.timeout,
        )
        storage = Path("results/calibration")
        engine = CalibrationEngine(config, storage)
        gate = engine.require_gate()
        estimate = estimate_calibration_cost(
            args.dataset, args.budget, sensitivity_report=gate, measure_sample=False,
        )
        print_cost_estimate(estimate)
        within_limits, exceeded = check_cost_limits(estimate)
        if not within_limits and not args.confirm:
            print("[!] Pass --confirm to authorize this estimate: " + "; ".join(exceeded))
            return 1
        report = engine.optimize()
        print_convergence_report(report)
        report_path = storage / f"{engine.calibration_id}_report.json"
        report_path.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        print(f"Evidence: {report_path}")
        return 0 if report["n_trials_completed"] and report["stop_reason"] == "Budget exhausted" else 1
    except Exception as error:
        print(f"[!] {type(error).__name__}: {error}")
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
            
            if "reference_manifest" not in report:
                print("  Fit: legacy proxy score, predates mapped-observation calibration")
            elif report['best_fit_score'] is not None:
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

    if "reference_manifest" not in report:
        print(f"Calibration ID: {args.id}")
        print("Legacy calibration report. Its proxy score predates mapped-observation calibration.")
        print(f"Report: {report_file}")
        return 0
    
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


def cmd_calibration_alternatives(args):
    from src.calibration.alternatives import print_parameter_report, report_path, run_alternatives
    from src.common.errors import Robo28Error

    try:
        report = run_alternatives(args.dataset, args.config, confirm=args.confirm)
    except (OSError, ValueError, Robo28Error) as error:
        print(f"[!] {error}")
        return 1
    print_parameter_report(report)
    print(f"Evidence: {report_path(args.dataset)}")
    return 0 if report["status"] == "COMPLETE" else 2


def cmd_evaluation_parameter_report(args):
    import json

    from src.calibration.alternatives import print_parameter_report, report_path
    from src.data.registry import load_dataset_config
    from src.common.errors import Robo28Error

    try:
        dataset = load_dataset_config(args.dataset)
        path = report_path(dataset.id)
        if not path.is_file():
            print(f"[!] No alternatives report for {dataset.id}. Run calibration alternatives first.")
            return 1
        report = json.loads(path.read_bytes())
        if report["dataset"] != dataset.id:
            raise ValueError("Report dataset does not match the requested dataset")
        print_parameter_report(report)
    except (OSError, ValueError, KeyError, Robo28Error) as error:
        print(f"[!] {error}")
        return 1
    print(f"Evidence: {path}")
    return 0


def cmd_calibration_evaluate(args):
    """Evaluate calibration fit quality"""
    not_implemented(7)


def cmd_calibration_compare(args):
    """Compare calibration alternatives"""
    not_implemented(8)


def cmd_calibration_objective_check(args):
    """Evaluate two real SUMO runs against the configured synthetic reference."""
    import json
    import math
    from pathlib import Path

    import yaml

    from src.calibration.mapping import MappingError, validate_mapping
    from src.calibration.objectives import (
        ACCEPTABLE_FIT_THRESHOLD,
        ObjectiveWeights,
        calibration_fit_score,
        flow_only_objective,
        multi_metric_objective,
    )
    from src.calibration.observations import load_calibration_observations, read_synthetic_run
    from src.data.readiness import check_readiness
    from src.data.registry import get_dataset_adapter, load_dataset_config
    from src.simulation.dataset_runner import run_dataset_scenario

    try:
        config = load_dataset_config(args.dataset)
        readiness = check_readiness(args.dataset)
        if not readiness.is_ready():
            reasons = [finding[2:] for finding in readiness.findings if finding.startswith("✗ ")]
            raise MappingError(f"{readiness.status}: {'; '.join(reasons)}")
        if not config.is_synthetic:
            load_calibration_observations(get_dataset_adapter(args.dataset))
            raise MappingError("Empirical objective check requires corresponding simulated observations")

        config_dir = Path("configs/calibration")
        mapping_result = validate_mapping(
            config_dir / f"{config.id}_mapping.yaml",
            config.get_dataset_root() / config.sumo.additional_file,
        )
        if not mapping_result["valid"]:
            raise MappingError("; ".join(mapping_result["errors"]))
        mapping = mapping_result["config"]
        if mapping.dataset_id != config.id:
            raise MappingError(f"Mapping belongs to {mapping.dataset_id}, not {config.id}")
        weights = ObjectiveWeights(**yaml.safe_load(
            (config_dir / "objective_weights.yaml").read_text(encoding="utf-8")
        ))
        generation = mapping.calibration_data_generation
        if not generation:
            raise MappingError("Synthetic reference and check seeds are missing from the mapping")
        reference, comparison = [
            run_dataset_scenario(config.id, seed=generation[key], timeout_s=120, detector_interval_seconds=300)
            for key in ("reference_seed", "check_seed")
        ]
        for manifest in (reference, comparison):
            if not manifest.success:
                raise MappingError(manifest.error_message)
        observed = read_synthetic_run(reference, mapping, config.get_sumo_network_path())
        simulated = read_synthetic_run(comparison, mapping, config.get_sumo_network_path())
        flow = flow_only_objective(observed["flow"], simulated["flow"])
        multi, objective_components = multi_metric_objective(
            observed, simulated, weights=weights, distribution_metric="ks"
        )
        fit, rubric_components = calibration_fit_score(observed, simulated)
        if not all(math.isfinite(value) for value in (flow, multi, fit, *objective_components.values())):
            raise MappingError("Required objective or rubric measurements are missing or undefined")
        evidence = {
            "dataset_id": config.id,
            "is_synthetic": True,
            "reference_run_id": reference.run_id,
            "comparison_run_id": comparison.run_id,
            "flow_only_mape": flow,
            "multi_metric_loss": multi,
            "objective_components": objective_components,
            "rubric_fit_score": fit,
            "rubric_components": rubric_components,
            "rubric_threshold": ACCEPTABLE_FIT_THRESHOLD,
            "fit_acceptable": bool(fit >= ACCEPTABLE_FIT_THRESHOLD),
        }
        path = Path(comparison.output_dir) / "objective_check.json"
        path.write_text(json.dumps(evidence, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        print("SYNTHETIC objective check")
        print(json.dumps(evidence, indent=2, allow_nan=False))
        print(f"Evidence: {path}")
        return 0
    except Exception as error:
        print(f"[!] {type(error).__name__}: {error}")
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
        
        sumo_additional = (
            config.get_dataset_root() / config.sumo.additional_file
            if config.sumo.additional_file else None
        )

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
    """Check the analytical oracle under the assumptions of its capacity formula."""
    from datetime import datetime
    import json
    from pathlib import Path

    from src.evaluation.oracle_fixture import check_capacity_fixture

    if args.dataset != "sumo_example":
        print("[!] The analytical capacity fixture is SYNTHETIC and uses sumo_example")
        return 1

    output = Path("results/sumo_example") / datetime.now().strftime("oracle_fixture_%Y%m%d_%H%M%S_%f")
    try:
        result = check_capacity_fixture(output)
    except Exception as error:
        print(f"[!] {type(error).__name__}: {error}")
        return 1
    evidence = output / "oracle_check.json"
    evidence.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    print(f"SYNTHETIC oracle evidence: {evidence}")
    return 0 if result["matched"] else 1


def cmd_experiments_run(args):
    """Run AV experiment matrix"""
    from src.common.errors import Robo28Error
    from src.experiments.matrix import run_matrix

    try:
        report = run_matrix(args.dataset, args.config, smoke=args.smoke, confirm=args.confirm)
    except (Robo28Error, OSError, ValueError, KeyError) as error:
        print(f"[!] {error}")
        return 1
    return 0 if report["status"] == "COMPLETE" else 2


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


def cmd_evaluation_compare(args):
    """Export the saved calibration and AV benefit comparison."""
    from src.common.errors import Robo28Error
    from src.evaluation.explorer import export_comparison

    try:
        output, report = export_comparison(args.dataset, args.candidates)
    except (OSError, ValueError, KeyError, Robo28Error) as error:
        print(f"[!] {error}")
        return 1
    print(f"{args.dataset} {'SYNTHETIC' if report['is_synthetic'] else 'EMPIRICAL'}: {report['status']}")
    print(f"Explorer exports: {output}")
    return 0


def cmd_evaluation_flip_report(args):
    """Save the frozen-rule flip report."""
    from pathlib import Path

    from src.common.errors import Robo28Error
    from src.data.registry import load_dataset_config
    from src.evaluation.explorer import flip_report
    from src.experiments.matrix import write_json

    try:
        report = flip_report(args.dataset)
        output = Path(load_dataset_config(args.dataset).output_base_dir) / "explorer" / "flip_report.json"
        output.parent.mkdir(parents=True, exist_ok=True)
        write_json(output, report)
    except (OSError, ValueError, KeyError, Robo28Error) as error:
        print(f"[!] {error}")
        return 1
    print(f"{args.dataset} {'SYNTHETIC' if report['is_synthetic'] else 'EMPIRICAL'}: {report['status']}")
    print(f"Flip report: {output}")
    return 0


def cmd_evaluation_ablation(args):
    """Run the matched objective ablation."""
    from src.common.errors import Robo28Error
    from src.evaluation.ablation import ablation_path, run_ablation

    try:
        report = run_ablation(args.dataset, args.config, confirm=args.confirm)
    except (OSError, ValueError, KeyError, Robo28Error) as error:
        print(f"[!] {error}")
        return 1
    print(f"Ablation report: {ablation_path(args.dataset)}")
    return 0 if report["status"] == "COMPLETE" else 2


def cmd_evaluation_stability(args):
    """Compute conclusion stability metrics"""
    not_implemented(11)


def cmd_evaluation_sensitivity(args):
    """Run sensitivity analysis"""
    not_implemented(11)


def cmd_evaluation_validate(args):
    """Run held-out NGSIM I-80 validation with a closed calibration."""
    from src.common.errors import Robo28Error
    from src.evaluation.ngsim_validation import DATASET, run

    if args.dataset != DATASET:
        print("[!] Held-out validation is implemented for ngsim_i80")
        return 2
    try:
        result = run(args.calibration)
    except (Robo28Error, OSError, ValueError, KeyError) as error:
        print(f"[!] {error}")
        return 1
    return 0 if result["status"] == "PASS" else 2


def cmd_evaluation_acceptance(args):
    """Run the scripted checks and publish the dataset acceptance report."""
    from src.common.errors import Robo28Error
    from src.evaluation.acceptance import run

    try:
        result = run(args.dataset)
    except (Robo28Error, OSError, ValueError, KeyError) as error:
        print(f"[!] {error}")
        return 1
    print(f"{result['scope']} acceptance: {result['status']}. Reports in reports/{args.dataset}/.")
    return 0 if result["status"] == "PASS" else 2


# ==================== PIPELINE COMMANDS ====================

def cmd_pipeline_baseline(args):
    """Run baseline pipeline (O2)"""
    not_implemented(6)


def cmd_pipeline_full(args):
    """Run full experiment pipeline"""
    not_implemented(13)


def cmd_pipeline_run(args):
    from src.common.errors import Robo28Error
    from src.experiments.pipeline import run_pipeline

    try:
        result = run_pipeline(args.dataset, args.config, resume=args.resume, dry_run=args.dry_run,
                              confirm=args.confirm, fault=args.fault)
    except (OSError, ValueError, KeyError, Robo28Error) as error:
        print(f"[!] {error}")
        return 1
    for name, row in result.get("stages", {}).items():
        print(f"  {name}: {row['status']}")
    print(f"Pipeline status: {result['status']}")
    return {"COMPLETE": 0, "DRY_RUN": 0, "INTERRUPTED": 130, "FAILED": 1}.get(result["status"], 2)


def cmd_pipeline_status(args):
    from src.common.errors import Robo28Error
    from src.experiments.pipeline import pipeline_root, read_state

    try:
        folder = pipeline_root(args.dataset)
        if args.fault:
            folder = folder / "faults" / args.fault
        result = read_state(folder)
    except (OSError, ValueError, KeyError, Robo28Error) as error:
        print(f"[!] {error}")
        return 1
    print(f"{result['dataset']} {result['status']} ({result['run_id']})")
    for name, row in result["stages"].items():
        print(f"  {name}: {row['status']}")
    print(f"Checkpoint: {folder / 'state.json'}")
    return 0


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
    simulation_run.add_argument("--scenario", required=True, help="baseline or av_a_N / av_b_N, where N is 0, 25, 50, 75 or 100")
    simulation_run.add_argument("--seed", type=int, required=True, help="Random seed")
    simulation_run.add_argument("--calibration", help="Selected standard calibration ID[:trial] for an AV scenario")
    simulation_run.add_argument("--duration", type=int, help="Shorten the simulation horizon in seconds")
    simulation_run.add_argument("--gui", action="store_true", help="Open the run in SUMO-GUI")
    simulation_run.set_defaults(func=cmd_simulation_run)
    
    simulation_gui = simulation_sub.add_parser("gui", help="Launch sumo-gui")
    simulation_gui.add_argument("--dataset", required=True, help="Dataset identifier")
    simulation_gui.add_argument("--seed", type=int, help="Random seed (optional)")
    simulation_gui.add_argument("--scenario", help="Scenario for live inspection")
    simulation_gui.add_argument("--reference", help="first_av, first_hv, or a specific SUMO vehicle ID")
    simulation_gui.add_argument("--no-gui", action="store_true", help="Record inspector values without GUI windows")
    simulation_gui.add_argument("--duration", type=int, help="Shorten the simulation horizon in seconds")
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

    alternatives = calibration_sub.add_parser("alternatives", help="Search for distinct calibrated parameter sets")
    alternatives.add_argument("--dataset", required=True)
    alternatives.add_argument("--config", default="configs/calibration/alternatives.yaml")
    alternatives.add_argument("--confirm", action="store_true", help="Authorize an estimate over the configured limit")
    alternatives.set_defaults(func=cmd_calibration_alternatives)
    
    calibration_run = calibration_sub.add_parser("run", help="Run calibration")
    calibration_run.add_argument("--dataset", required=True, help="Dataset ID")
    calibration_run.add_argument("--objective", required=True, choices=['flow_only', 'multi_metric'], help="Objective function")
    calibration_run.add_argument("--bounds", default="configs/calibration/parameter_bounds.yaml",
                                 help="Parameter bounds file (YAML)")
    calibration_run.add_argument("--seed", type=int, required=True, help="Calibration seed")
    calibration_run.add_argument("--budget", type=int, required=True, help="Number of trials")
    calibration_run.add_argument("--timeout", type=int, default=None, help="Max wall time (seconds)")
    calibration_run.add_argument("--confirm", action="store_true", help="Authorize an estimate above a configured limit")
    calibration_run.add_argument("--skip-cost-check", action="store_true", help="Deprecated; cost estimates are always printed")
    calibration_run.set_defaults(func=cmd_calibration_run)

    calibration_sensitivity = calibration_sub.add_parser("sensitivity", help="Check parameter effects against seed noise")
    calibration_sensitivity.add_argument("--dataset", required=True)
    calibration_sensitivity.add_argument("--bounds", default="configs/calibration/parameter_bounds.yaml")
    calibration_sensitivity.add_argument("--seed", type=int, default=42)
    calibration_sensitivity.set_defaults(func=cmd_calibration_sensitivity)

    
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
    experiments_run.add_argument("--dataset", required=True)
    experiments_run.add_argument("--config", default="configs/experiments/matrix.yaml")
    experiments_run.add_argument("--smoke", action="store_true", help="Run the two-cell smoke check")
    experiments_run.add_argument("--confirm", action="store_true", help="Authorize the estimate and full matrix")
    experiments_run.set_defaults(func=cmd_experiments_run)
    
    experiments_status = experiments_sub.add_parser("status", help="Check status")
    experiments_status.add_argument("experiment_id", help="Experiment ID")
    experiments_status.set_defaults(func=cmd_experiments_status)
    
    # ==================== EVALUATION ====================
    evaluation_parser = subparsers.add_parser("evaluation", help="Results evaluation")
    evaluation_sub = evaluation_parser.add_subparsers(dest="evaluation_command")

    evaluation_compare = evaluation_sub.add_parser("compare", help="Export calibration and AV benefit comparisons")
    evaluation_compare.add_argument("--dataset", required=True)
    evaluation_compare.add_argument("--candidates", nargs="+", help="Calibration ID:trial selections")
    evaluation_compare.set_defaults(func=cmd_evaluation_compare)

    evaluation_flip = evaluation_sub.add_parser("flip-report", help="Apply the frozen conclusion-flip rule")
    evaluation_flip.add_argument("--dataset", required=True)
    evaluation_flip.set_defaults(func=cmd_evaluation_flip_report)

    evaluation_ablation = evaluation_sub.add_parser("ablation", help="Compare flow-only and multi-metric objectives")
    evaluation_ablation.add_argument("--dataset", required=True)
    evaluation_ablation.add_argument("--config", default="configs/calibration/ablation.yaml")
    evaluation_ablation.add_argument("--confirm", action="store_true")
    evaluation_ablation.set_defaults(func=cmd_evaluation_ablation)

    parameter_report = evaluation_sub.add_parser("parameter-report", help="Show the stored alternative calibration analysis")
    parameter_report.add_argument("--dataset", required=True)
    parameter_report.set_defaults(func=cmd_evaluation_parameter_report)
    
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
    evaluation_validate.add_argument("--dataset", default="ngsim_i80")
    evaluation_validate.add_argument("--calibration", required=True, help="Calibration ID")
    evaluation_validate.set_defaults(func=cmd_evaluation_validate)

    evaluation_acceptance = evaluation_sub.add_parser("acceptance", help="Run Prompt 15 acceptance checks")
    evaluation_acceptance.add_argument("--dataset", required=True, choices=("ngsim_i80", "pems", "sumo_example"))
    evaluation_acceptance.set_defaults(func=cmd_evaluation_acceptance)
    
    # ==================== PIPELINE ====================
    pipeline_parser = subparsers.add_parser("pipeline", help="End-to-end pipelines")
    pipeline_sub = pipeline_parser.add_subparsers(dest="pipeline_command")
    
    pipeline_baseline = pipeline_sub.add_parser("baseline", help="Baseline pipeline (O2)")
    pipeline_baseline.add_argument("--config", required=True, help="Pipeline config")
    pipeline_baseline.set_defaults(func=cmd_pipeline_baseline)
    
    pipeline_full = pipeline_sub.add_parser("full", help="Full experiment pipeline")
    pipeline_full.add_argument("--config", required=True, help="Pipeline config")
    pipeline_full.set_defaults(func=cmd_pipeline_full)

    pipeline_run = pipeline_sub.add_parser("run", help="Execute the configured stage plan")
    pipeline_run.add_argument("--dataset", required=True)
    pipeline_run.add_argument("--config", help="Dataset pipeline YAML")
    pipeline_run.add_argument("--resume", action="store_true")
    pipeline_run.add_argument("--dry-run", action="store_true")
    pipeline_run.add_argument("--confirm", action="store_true", help="Authorize an estimate above the plan budget")
    pipeline_run.add_argument("--fault", choices=["kill_sumo", "non_convergence", "corrupt_output"],
                              help="Run an isolated recovery demonstration")
    pipeline_run.set_defaults(func=cmd_pipeline_run)

    pipeline_status = pipeline_sub.add_parser("status", help="Read the stage checkpoint")
    pipeline_status.add_argument("--dataset", required=True)
    pipeline_status.add_argument("--fault", choices=["kill_sumo", "non_convergence", "corrupt_output"])
    pipeline_status.set_defaults(func=cmd_pipeline_status)
    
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
