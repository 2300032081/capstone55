"""
Dataset-Specific Simulation Runner

Runs scenarios (baseline, AV experiments) for a dataset with proper configuration,
warm-up periods, instrumentation, and result manifest generation.
"""

import json
import hashlib
from contextlib import nullcontext
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime
from dataclasses import dataclass, asdict
import xml.etree.ElementTree as ET

from src.simulation.runner import run_sumo, SimulationResult
from src.simulation.output_validation import validate_simulation_outputs
from src.data.registry import load_dataset_config
from src.common.errors import SimulationError, DatasetNotReadyError
from src.simulation.av.scenario import AVScenario, calibration_profile, scenario_options


@dataclass
class SimulationManifest:
    """Manifest documenting a simulation run"""
    # Identifiers
    run_id: str
    dataset_id: str
    scenario: str  # 'baseline', 'av_25', 'av_50', etc.
    
    # Configuration
    config_hash: str  # SHA-256 of dataset config
    seed: int
    calibration_id: Optional[str]  # None for baseline
    
    # Software versions
    sumo_version: str
    python_version: str
    project_version: str
    
    # Timing
    started_at: str  # ISO 8601
    completed_at: str  # ISO 8601
    duration_seconds: float
    
    # Simulation parameters
    duration_sim_seconds: int
    warmup_sim_seconds: int
    step_length: float
    
    # Outputs
    output_dir: str
    tripinfo_file: str
    summary_file: Optional[str]
    collision_file: Optional[str]
    metrics_file: str
    log_file: str
    
    # Status
    success: bool
    error_message: Optional[str]
    av: Optional[Dict[str, Any]] = None
    inspection: Optional[Dict[str, Any]] = None


def compute_config_hash(config_dict: Dict[str, Any]) -> str:
    """
    Compute SHA-256 hash of dataset configuration.
    
    Args:
        config_dict: Dataset configuration as dictionary
        
    Returns:
        Hex-encoded SHA-256 hash
    """
    # Convert to canonical JSON (sorted keys, no whitespace)
    config_json = json.dumps(config_dict, sort_keys=True, separators=(',', ':'))
    hash_obj = hashlib.sha256(config_json.encode('utf-8'))
    return hash_obj.hexdigest()


def get_software_versions() -> Dict[str, str]:
    """
    Get versions of key software components.
    
    Returns:
        Dictionary with version strings
    """
    import sys
    import subprocess
    
    versions = {
        'python_version': f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        'project_version': '0.1.0',  # From pyproject.toml
    }
    
    # Get SUMO version
    try:
        result = subprocess.run(
            ['sumo', '--version'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            # Parse version from output (e.g., "Eclipse SUMO Version 1.27.1")
            for line in result.stdout.split('\n'):
                if 'Version' in line:
                    parts = line.split()
                    if len(parts) >= 3:
                        versions['sumo_version'] = parts[-1]
                        break
            else:
                versions['sumo_version'] = 'UNKNOWN'
        else:
            versions['sumo_version'] = 'UNKNOWN'
    except Exception:
        versions['sumo_version'] = 'UNKNOWN'
    
    return versions


def run_dataset_scenario(
    dataset_id: str,
    scenario: str = 'baseline',
    seed: int = 1,
    calibration_id: Optional[str] = None,
    use_gui: bool = False,
    timeout_s: Optional[int] = None,
    *,
    tau: Optional[float] = None,
    vehicle_parameters: Optional[Dict[str, float]] = None,
    detector_interval_seconds: Optional[int] = None,
    duration_override_seconds: Optional[int] = None,
    inspector_factory=None,
) -> SimulationManifest:
    """
    Run a simulation scenario for a dataset.
    
    Args:
        dataset_id: Dataset identifier
        scenario: Scenario name ('baseline', 'av_25', 'av_50', 'av_75', 'av_100')
        seed: Random seed for reproducibility
        calibration_id: Calibration ID (for calibrated runs, None for baseline)
        use_gui: Whether to use sumo-gui
        timeout_s: Timeout in seconds (None = default based on duration)
        
    Returns:
        SimulationManifest with run details
        
    Raises:
        DatasetNotReadyError: If dataset not ready
        SimulationError: If simulation fails
    """
    # Load dataset configuration
    config = load_dataset_config(dataset_id)
    
    # Check if dataset is ready
    from src.data.readiness import check_readiness
    readiness = check_readiness(dataset_id)
    if not readiness.is_ready():
        raise DatasetNotReadyError(
            f"Dataset '{dataset_id}' is not ready: {readiness.status}. "
            f"Findings: {'; '.join(readiness.findings)}"
        )
    
    # Get SUMO configuration
    sumocfg_file = config.get_sumo_config_path()
    if not sumocfg_file.exists():
        raise SimulationError(
            f"SUMO configuration not found: {sumocfg_file}. "
            "Run validate-assets first."
        )
    
    # Create output directory
    run_id = f"{dataset_id}_{scenario}_seed{seed}_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
    output_dir = Path(config.output_base_dir) / run_id
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Get simulation parameters
    duration_seconds = config.simulation.duration_seconds
    warmup_seconds = config.simulation.warmup_seconds
    step_length = config.simulation.step_length
    options = scenario_options(scenario)
    if duration_override_seconds is not None:
        if not warmup_seconds < duration_override_seconds <= duration_seconds:
            raise SimulationError(f"Duration must be greater than warmup ({warmup_seconds}s) and at most {duration_seconds}s")
        duration_seconds = duration_override_seconds
    
    # Set timeout if not specified
    if timeout_s is None:
        # Default: 2x sim time + 60s overhead
        timeout_s = int(duration_seconds * 2 + 60)
    
    # Compute config hash
    if hasattr(config, 'model_dump'):
        config_dict = config.model_dump()  # Pydantic v2
    elif hasattr(config, 'dict'):
        config_dict = config.dict()  # Pydantic v1
    else:
        config_dict = config.__dict__
    overrides = dict(vehicle_parameters or {})
    if options and calibration_id and vehicle_parameters is None:
        overrides = calibration_profile(config.id, calibration_id)
    if tau is not None:
        overrides["tau"] = tau
    if overrides:
        config_dict["vehicle_parameters"] = overrides
    if detector_interval_seconds is not None:
        config_dict["detector_interval_seconds"] = detector_interval_seconds
    if duration_override_seconds is not None:
        config_dict["duration_override_seconds"] = duration_override_seconds
    if options:
        config_dict["av"] = {"scenario": scenario, "settings": options[2], "seed": seed}
    config_hash = compute_config_hash(config_dict)
    
    # Get software versions
    versions = get_software_versions()
    
    # Prepare manifest
    start_time = datetime.now()
    manifest = SimulationManifest(
        run_id=run_id,
        dataset_id=dataset_id,
        scenario=scenario,
        config_hash=config_hash,
        seed=seed,
        calibration_id=calibration_id,
        sumo_version=versions.get('sumo_version', 'UNKNOWN'),
        python_version=versions['python_version'],
        project_version=versions['project_version'],
        started_at=start_time.isoformat(),
        completed_at='',  # Will be filled after run
        duration_seconds=0.0,  # Will be filled after run
        duration_sim_seconds=duration_seconds,
        warmup_sim_seconds=warmup_seconds,
        step_length=step_length,
        output_dir=str(output_dir),
        tripinfo_file='',  # Will be filled after run
        summary_file='',  # Will be filled after run
        collision_file='',  # Will be filled after run
        metrics_file=str(output_dir / 'metrics.json'),
        log_file=str(output_dir / f"{run_id}.log"),
        success=False,
        error_message=None
    )
    
    # Run simulation
    try:
        detector_config = None
        if detector_interval_seconds is not None:
            if not config.sumo.additional_file:
                raise SimulationError("Detector collection requires a SUMO additional file")
            additional = config.get_dataset_root() / config.sumo.additional_file
            detector_tree = ET.parse(additional)
            for loop in detector_tree.getroot().iter("inductionLoop"):
                loop.attrib.pop("freq", None)
                loop.set("period", str(detector_interval_seconds))
                loop.set("file", str((output_dir / "detectors.xml").resolve()))
            detector_config = output_dir / "detector_config.add.xml"
            detector_tree.write(detector_config, encoding="utf-8", xml_declaration=True)

        routes_file = None
        av = None
        if overrides or options:
            routes = ET.parse(config.get_sumo_routes_path())
            if overrides:
                passenger_car = routes.find("./vType[@id='car']")
                if passenger_car is None:
                    raise SimulationError("Parameter overrides require a vehicle type with id 'car'")
                for name, value in overrides.items():
                    passenger_car.set(name, str(value))
            if options:
                av = AVScenario(routes.getroot(), options, seed)
                manifest.av = {"approach": options[0], "penetration_percent": av.penetration,
                               "assignment": av.assignment, "settings": options[2],
                               "demand_sha256": hashlib.sha256(config.get_sumo_routes_path().read_bytes()).hexdigest()}
            if overrides or (av and av.penetration):
                routes_file = output_dir / "vehicle_override.rou.xml"
                routes.write(routes_file, encoding="utf-8", xml_declaration=True)

        print(f"Running simulation: {run_id}")
        print(f"  Dataset: {dataset_id}")
        print(f"  Scenario: {scenario}")
        print(f"  Seed: {seed}")
        print(f"  Duration: {duration_seconds}s (warmup: {warmup_seconds}s)")
        print(f"  Output: {output_dir}")
        print()
        
        gui_settings = sumocfg_file.with_name("gui-settings.xml")
        with inspector_factory(output_dir) if inspector_factory else nullcontext() as inspector:
            def after_step(traci):
                if av:
                    av.after_step(traci)
                if inspector:
                    inspector.after_step(traci)

            result = run_sumo(
                sumocfg=sumocfg_file,
                seed=seed,
                end_time=duration_seconds,
                use_gui=use_gui,
                timeout_s=timeout_s,
                output_dir=output_dir,
                collect_fcd=True,
                routes_file=routes_file,
                detector_config=detector_config,
                after_step=after_step if av or inspector else None,
                gui_settings_file=gui_settings if inspector and use_gui and gui_settings.is_file() else None,
            )
            if inspector:
                manifest.inspection = inspector.summary()
        if av:
            manifest.av.update(applied_av_ids=av.applied, human_departed=av.human_departed,
                               speed_commands=av.commands)
            if av.sumo_version:
                manifest.sumo_version = av.sumo_version
        
        # Fill in result details
        end_time = datetime.now()
        manifest.completed_at = end_time.isoformat()
        manifest.duration_seconds = result.duration_seconds
        manifest.success = result.success
        manifest.error_message = result.error_message
        manifest.log_file = str(result.log_file)
        
        # Find output files
        tripinfo_files = list(output_dir.glob("*tripinfo.xml"))
        if tripinfo_files:
            manifest.tripinfo_file = str(tripinfo_files[0])
        
        summary_files = list(output_dir.glob("*summary.xml"))
        if summary_files:
            manifest.summary_file = str(summary_files[0])
        
        collision_files = list(output_dir.glob("*collisions.xml"))
        if collision_files:
            manifest.collision_file = str(collision_files[0])
        
        # Validate outputs
        if result.success:
            try:
                validation = validate_simulation_outputs(
                    output_dir=output_dir,
                    require_tripinfo=True,
                    require_summary=False,
                    min_trips=1
                )
                print(f"[OK] Output validation passed")
                print(f"  Trips completed: {validation.trip_count}")
            except Exception as e:
                manifest.success = False
                manifest.error_message = f"Output validation failed: {e}"
                print(f"[!] Output validation failed: {e}")
        
        # Write manifest
        manifest_path = output_dir / 'manifest.json'
        with open(manifest_path, 'w') as f:
            json.dump(asdict(manifest), f, indent=2)
        
        print()
        if manifest.success:
            print(f"[OK] Simulation completed successfully")
            print(f"  Run ID: {run_id}")
            print(f"  Duration: {manifest.duration_seconds:.1f}s")
            print(f"  Manifest: {manifest_path}")
        else:
            print(f"[!] Simulation failed")
            print(f"  Error: {manifest.error_message}")
        
        return manifest
    
    except Exception as e:
        # Record failure
        end_time = datetime.now()
        manifest.completed_at = end_time.isoformat()
        manifest.duration_seconds = (end_time - start_time).total_seconds()
        manifest.success = False
        manifest.error_message = str(e)
        
        # Try to write manifest even on failure
        try:
            manifest_path = output_dir / 'manifest.json'
            with open(manifest_path, 'w') as f:
                json.dump(asdict(manifest), f, indent=2)
        except Exception:
            pass
        
        raise SimulationError(
            f"Simulation failed for {dataset_id}, scenario {scenario}, seed {seed}: {e}"
        ) from e
