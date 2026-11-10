"""
SUMO Simulation Instrumentation

TraCI-based step hooks for collecting per-step vehicle metrics.
Supports configurable sampling rates to balance detail vs performance.
"""

from typing import List, Dict, Optional, Set
from dataclasses import dataclass, field
from pathlib import Path
import json


@dataclass
class VehicleStepData:
    """Per-vehicle data collected at a simulation step"""
    step: int
    time: float
    vehicle_id: str
    speed: float  # m/s
    lane_id: str
    position: float  # m along lane
    leader_gap: Optional[float]  # m, None if no leader
    collision: bool
    emergency_brake: bool


@dataclass
class StepSummary:
    """Summary statistics for a simulation step"""
    step: int
    time: float
    vehicle_count: int
    mean_speed: float
    collisions: int
    emergency_brakes: int


class SimulationInstrument:
    """
    Collects per-step vehicle data during SUMO simulation via TraCI.
    
    Supports configurable sampling to reduce data volume:
    - sample_every_n_steps: Only collect data every N steps
    - sample_vehicle_fraction: Randomly sample fraction of vehicles
    """
    
    def __init__(
        self,
        sample_every_n_steps: int = 1,
        sample_vehicle_fraction: float = 1.0,
        collect_vehicle_data: bool = True,
        collect_step_summaries: bool = True
    ):
        """
        Initialize instrumentation.
        
        Args:
            sample_every_n_steps: Collect data every N steps (1 = every step)
            sample_vehicle_fraction: Fraction of vehicles to sample (1.0 = all)
            collect_vehicle_data: Whether to collect per-vehicle data
            collect_step_summaries: Whether to collect step summaries
        """
        self.sample_every_n_steps = sample_every_n_steps
        self.sample_vehicle_fraction = sample_vehicle_fraction
        self.collect_vehicle_data = collect_vehicle_data
        self.collect_step_summaries = collect_step_summaries
        
        # Data storage
        self.vehicle_data: List[VehicleStepData] = []
        self.step_summaries: List[StepSummary] = []
        
        # Tracked vehicles (for consistent sampling)
        self.sampled_vehicles: Set[str] = set()
        
        # Previous speeds for acceleration/emergency brake detection
        self.previous_speeds: Dict[str, float] = {}
        
        # Collision tracking (persistent across steps)
        self.collision_count = 0
        self.emergency_brake_count = 0
    
    def on_step(self, traci_connection, step: int, current_time: float):
        """
        Called at each simulation step to collect data.
        
        Args:
            traci_connection: Active TraCI connection
            step: Current simulation step
            current_time: Current simulation time (seconds)
        """
        # Skip if not sampling this step
        if step % self.sample_every_n_steps != 0:
            return
        
        # Get all vehicles
        vehicle_ids = traci_connection.vehicle.getIDList()
        
        if len(vehicle_ids) == 0:
            return
        
        # Collect vehicle data
        if self.collect_vehicle_data:
            self._collect_vehicle_data(traci_connection, step, current_time, vehicle_ids)
        
        # Collect step summary
        if self.collect_step_summaries:
            self._collect_step_summary(traci_connection, step, current_time, vehicle_ids)
    
    def _collect_vehicle_data(self, traci, step: int, time: float, vehicle_ids: List[str]):
        """Collect per-vehicle data"""
        import random
        
        for veh_id in vehicle_ids:
            # Sample vehicles if fraction < 1.0
            if self.sample_vehicle_fraction < 1.0:
                if veh_id not in self.sampled_vehicles:
                    if random.random() > self.sample_vehicle_fraction:
                        continue
                    else:
                        self.sampled_vehicles.add(veh_id)
                elif veh_id not in self.sampled_vehicles:
                    continue
            
            try:
                # Get vehicle state
                speed = traci.vehicle.getSpeed(veh_id)
                lane_id = traci.vehicle.getLaneID(veh_id)
                position = traci.vehicle.getLanePosition(veh_id)
                
                # Get leader info
                leader_info = traci.vehicle.getLeader(veh_id, dist=200)
                leader_gap = leader_info[1] if leader_info else None
                
                # Collision detection - would need collision output file parsed separately
                collision = False
                
                # Emergency brake detection: deceleration > 6 m/s^2
                # Acceleration = (v_current - v_previous) / dt
                # dt = 1 second (SUMO default step length)
                emergency_brake = False
                if veh_id in self.previous_speeds:
                    decel = self.previous_speeds[veh_id] - speed  # Positive = deceleration
                    if decel > 6.0:
                        emergency_brake = True
                        self.emergency_brake_count += 1
                
                # Update previous speed
                self.previous_speeds[veh_id] = speed
                
                data = VehicleStepData(
                    step=step,
                    time=time,
                    vehicle_id=veh_id,
                    speed=speed,
                    lane_id=lane_id,
                    position=position,
                    leader_gap=leader_gap,
                    collision=collision,
                    emergency_brake=emergency_brake
                )
                
                self.vehicle_data.append(data)
            
            except Exception as e:
                # Vehicle may have left simulation
                continue
    
    def _collect_step_summary(self, traci, step: int, time: float, vehicle_ids: List[str]):
        """Collect summary statistics for this step"""
        if len(vehicle_ids) == 0:
            return
        
        # Get speeds
        speeds = []
        step_emergency_brakes = 0
        
        for veh_id in vehicle_ids:
            try:
                speed = traci.vehicle.getSpeed(veh_id)
                speeds.append(speed)
                
                # Check for emergency braking
                if veh_id in self.previous_speeds:
                    decel = self.previous_speeds[veh_id] - speed
                    if decel > 6.0:
                        step_emergency_brakes += 1
            except Exception:
                continue
        
        if len(speeds) == 0:
            return
        
        summary = StepSummary(
            step=step,
            time=time,
            vehicle_count=len(vehicle_ids),
            mean_speed=sum(speeds) / len(speeds),
            collisions=0,  # Would need collision output file
            emergency_brakes=step_emergency_brakes
        )
        
        self.step_summaries.append(summary)
    
    def save_results(self, output_dir: Path, run_id: str):
        """
        Save collected data to files.
        
        Args:
            output_dir: Output directory
            run_id: Run identifier for filenames
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Save vehicle data
        if self.vehicle_data:
            vehicle_file = output_dir / f"{run_id}_vehicle_data.json"
            data_dicts = [
                {
                    'step': d.step,
                    'time': d.time,
                    'vehicle_id': d.vehicle_id,
                    'speed': d.speed,
                    'lane_id': d.lane_id,
                    'position': d.position,
                    'leader_gap': d.leader_gap,
                    'collision': d.collision,
                    'emergency_brake': d.emergency_brake
                }
                for d in self.vehicle_data
            ]
            
            with open(vehicle_file, 'w') as f:
                json.dump(data_dicts, f)
            
            print(f"  Saved vehicle data: {vehicle_file} ({len(data_dicts)} records)")
        
        # Save step summaries
        if self.step_summaries:
            summary_file = output_dir / f"{run_id}_step_summaries.json"
            summary_dicts = [
                {
                    'step': s.step,
                    'time': s.time,
                    'vehicle_count': s.vehicle_count,
                    'mean_speed': s.mean_speed,
                    'collisions': s.collisions,
                    'emergency_brakes': s.emergency_brakes
                }
                for s in self.step_summaries
            ]
            
            with open(summary_file, 'w') as f:
                json.dump(summary_dicts, f)
            
            print(f"  Saved step summaries: {summary_file} ({len(summary_dicts)} records)")
    
    def get_summary_stats(self) -> Dict[str, float]:
        """
        Get summary statistics from collected data.
        
        Returns:
            Dictionary with summary metrics
        """
        if not self.step_summaries:
            return {}
        
        vehicle_counts = [s.vehicle_count for s in self.step_summaries]
        mean_speeds = [s.mean_speed for s in self.step_summaries]
        
        return {
            'total_steps_sampled': len(self.step_summaries),
            'mean_vehicle_count': sum(vehicle_counts) / len(vehicle_counts),
            'mean_speed_overall': sum(mean_speeds) / len(mean_speeds),
            'total_collisions': self.collision_count,
            'total_emergency_brakes': self.emergency_brake_count
        }
