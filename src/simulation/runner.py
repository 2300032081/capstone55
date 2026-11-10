"""
SUMO Simulation Runner

Executes SUMO simulations via TraCI with timeout, logging, and error handling.
"""

import os
import sys
import time
import socket
import subprocess
from pathlib import Path
from typing import Optional, List
from dataclasses import dataclass
from datetime import datetime
import logging

from src.common.errors import SimulationError, SumoNotFoundError


@dataclass
class SimulationResult:
    """Result of a SUMO simulation run"""
    run_id: str
    success: bool
    steps_completed: int
    duration_seconds: float
    departed_vehicles: int
    arrived_vehicles: int
    output_dir: Path
    log_file: Path
    error_message: Optional[str] = None


def find_free_port(start_port: int = 8813, max_attempts: int = 100) -> int:
    """
    Find a free port for TraCI connection.
    
    Args:
        start_port: Starting port to check
        max_attempts: Maximum number of ports to try
    
    Returns:
        Available port number
    
    Raises:
        SimulationError: If no free port found
    """
    for port in range(start_port, start_port + max_attempts):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.bind(('localhost', port))
            sock.close()
            return port
        except OSError:
            continue
    
    raise SimulationError(
        f"No free port found in range {start_port}-{start_port + max_attempts}"
    )


def run_sumo(
    sumocfg: Path,
    seed: Optional[int] = None,
    duration: Optional[int] = None,
    use_gui: bool = False,
    timeout_s: Optional[int] = 300,
    output_dir: Optional[Path] = None
) -> SimulationResult:
    """
    Run SUMO simulation via TraCI.
    
    Args:
        sumocfg: Path to SUMO configuration file
        seed: Random seed for reproducibility
        duration: Maximum simulation duration in steps (None = run until end)
        use_gui: Whether to use sumo-gui instead of sumo
        timeout_s: Timeout in seconds (None = no timeout)
        output_dir: Directory for output files (default: same as sumocfg)
    
    Returns:
        SimulationResult with execution details
    
    Raises:
        SimulationError: If simulation fails, times out, or crashes
        SumoNotFoundError: If SUMO not found
    """
    # Validate inputs
    if not sumocfg.exists():
        raise SimulationError(
            f"SUMO configuration file not found: {sumocfg}. "
            "Please provide a valid .sumocfg file path."
        )
    
    # Ensure SUMO is available
    from .sumo_env import check_sumo_environment
    try:
        sumo_env = check_sumo_environment()
    except SumoNotFoundError as e:
        raise e
    
    # Import traci after ensuring SUMO is available
    try:
        import traci
    except ImportError:
        raise SumoNotFoundError(
            "TraCI not importable. Ensure SUMO_HOME is set and points to a valid SUMO installation."
        )
    
    # Determine output directory
    if output_dir is None:
        output_dir = sumocfg.parent
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate unique run ID
    run_id = f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    log_file = output_dir / f"{run_id}.log"
    
    # Find free port
    port = find_free_port()
    
    # Build SUMO command
    sumo_binary = "sumo-gui" if use_gui else "sumo"
    sumo_cmd = [
        sumo_binary,
        "-c", str(sumocfg)
    ]
    
    if seed is not None:
        sumo_cmd.extend(["--seed", str(seed)])
    
    # Override output file locations to write to output_dir
    tripinfo_file = output_dir / f"{run_id}_tripinfo.xml"
    summary_file = output_dir / f"{run_id}_summary.xml"
    collision_file = output_dir / f"{run_id}_collisions.xml"
    sumo_cmd.extend([
        "--tripinfo-output", str(tripinfo_file),
        "--summary-output", str(summary_file),
        "--collision-output", str(collision_file)
    ])
    
    # Open log file
    log_fh = open(log_file, 'w', encoding='utf-8')
    
    start_time = time.time()
    steps_completed = 0
    departed_vehicles = 0
    arrived_vehicles = 0
    success = False
    error_message = None
    
    try:
        # Start SUMO process
        log_fh.write(f"SUMO Run: {run_id}\n")
        log_fh.write(f"Start time: {datetime.now().isoformat()}\n")
        log_fh.write(f"Command: {' '.join(sumo_cmd)}\n")
        log_fh.write(f"Config: {sumocfg}\n")
        log_fh.write(f"Port: {port}\n")
        log_fh.write(f"Seed: {seed}\n")
        log_fh.write(f"Duration: {duration}\n")
        log_fh.write(f"Timeout: {timeout_s}s\n")
        log_fh.write("-" * 70 + "\n")
        log_fh.flush()
        
        # Start TraCI connection
        traci.start(sumo_cmd, port=port)
        
        # Run simulation
        max_steps = duration if duration is not None else float('inf')
        total_departed = 0
        total_arrived = 0
        
        while steps_completed < max_steps:
            # Check timeout
            if timeout_s is not None and (time.time() - start_time) > timeout_s:
                raise SimulationError(
                    f"Simulation timeout after {timeout_s}s. "
                    f"Completed {steps_completed} steps. "
                    f"Log file: {log_file}"
                )
            
            # Check if simulation ended
            if traci.simulation.getMinExpectedNumber() == 0:
                break
            
            # Step simulation
            traci.simulationStep()
            steps_completed += 1
            
            # Accumulate statistics (these return counts per step)
            total_departed += traci.simulation.getDepartedNumber()
            total_arrived += traci.simulation.getArrivedNumber()
            
            # Log progress every 50 steps
            if steps_completed % 50 == 0:
                log_fh.write(
                    f"Step {steps_completed}: "
                    f"departed={total_departed}, "
                    f"arrived={total_arrived}, "
                    f"active={traci.simulation.getMinExpectedNumber()}\n"
                )
                log_fh.flush()
        
        departed_vehicles = total_departed
        arrived_vehicles = total_arrived
        success = True
        
    except Exception as e:
        error_message = str(e)
        log_fh.write(f"\nERROR: {error_message}\n")
        log_fh.flush()
        raise SimulationError(
            f"SUMO simulation failed: {error_message}. Log file: {log_file}"
        )
    
    finally:
        # Always close TraCI connection
        try:
            traci.close()
            log_fh.write("\nTraCI connection closed\n")
        except Exception as e:
            log_fh.write(f"\nWarning: Error closing TraCI: {e}\n")
        
        # Record end time
        end_time = time.time()
        duration_seconds = end_time - start_time
        
        log_fh.write(f"End time: {datetime.now().isoformat()}\n")
        log_fh.write(f"Duration: {duration_seconds:.2f}s\n")
        log_fh.write(f"Steps completed: {steps_completed}\n")
        log_fh.write(f"Departed vehicles: {departed_vehicles}\n")
        log_fh.write(f"Arrived vehicles: {arrived_vehicles}\n")
        log_fh.write(f"Success: {success}\n")
        
        if error_message:
            log_fh.write(f"Error: {error_message}\n")
        
        log_fh.close()
    
    return SimulationResult(
        run_id=run_id,
        success=success,
        steps_completed=steps_completed,
        duration_seconds=duration_seconds,
        departed_vehicles=departed_vehicles,
        arrived_vehicles=arrived_vehicles,
        output_dir=output_dir,
        log_file=log_file,
        error_message=error_message
    )
