"""
Independent Analytical Oracle

Closed-form expectations for traffic flow based on car-following theory.
Provides independent validation of SUMO simulation outputs.

These formulas are derived from first principles, NOT from SUMO's implementation.
Discrepancies indicate either model limitations or implementation differences.
"""

import math
from typing import Dict, Optional, Tuple
from dataclasses import dataclass


@dataclass
class CarFollowingParams:
    """Car-following model parameters"""
    tau: float  # Desired time headway (s)
    v_max: float  # Maximum speed (m/s)
    accel: float  # Maximum acceleration (m/s²)
    decel: float  # Maximum deceleration (m/s²)
    min_gap: float  # Minimum standing gap (m)
    vehicle_length: float  # Vehicle length (m)
    sigma: float = 0.0  # Driver imperfection (0 = deterministic)


@dataclass
class NetworkGeometry:
    """Simple network geometry"""
    length: float  # Total network length (m)
    num_lanes: int  # Number of lanes
    speed_limit: float  # Speed limit (m/s)


@dataclass
class OracleResult:
    """Result from oracle computation with documentation"""
    value: float
    units: str
    formula: str
    assumptions: str
    confidence: str  # HIGH, MEDIUM, LOW


def steady_state_capacity_per_lane(params: CarFollowingParams) -> OracleResult:
    """
    Compute steady-state capacity per lane from car-following parameters.
    
    Theory: At capacity, vehicles travel at equilibrium headway with max speed.
    
    Headway = tau × v + (vehicle_length + min_gap)
    Flow = 3600 / headway  [veh/hour]
    
    At maximum speed v = v_max:
    Capacity = 3600 / (tau × v_max + vehicle_length + min_gap)
    
    This assumes:
    - Homogeneous traffic (all vehicles identical)
    - Steady-state (no acceleration/deceleration)
    - Single lane (no lane changing)
    - No stochasticity (sigma = 0)
    
    Args:
        params: Car-following parameters
        
    Returns:
        OracleResult with capacity in veh/hour
    """
    # Equilibrium headway at max speed (seconds)
    time_headway = params.tau
    
    # Space headway at max speed (meters)
    space_headway = params.tau * params.v_max + params.vehicle_length + params.min_gap
    
    # Capacity (vehicles per hour per lane)
    # 1 vehicle per space_headway at speed v_max
    # = v_max / space_headway [veh/s] × 3600 [s/hour]
    capacity = (params.v_max / space_headway) * 3600.0
    
    formula = "Q = (v_max / (tau × v_max + L + s_0)) × 3600"
    
    assumptions = (
        "Steady-state, homogeneous traffic, no stochasticity (sigma=0), "
        "single lane, equilibrium spacing at max speed. "
        "Does NOT account for: lane changing, driver heterogeneity, "
        "acceleration/deceleration zones, on-ramps."
    )
    
    confidence = "MEDIUM"
    if params.sigma > 0.1:
        confidence = "LOW"
        assumptions += f" NOTE: sigma={params.sigma} > 0, stochasticity reduces capacity."
    
    return OracleResult(
        value=capacity,
        units="veh/hour/lane",
        formula=formula,
        assumptions=assumptions,
        confidence=confidence
    )


def free_flow_travel_time(
    network: NetworkGeometry,
    params: CarFollowingParams
) -> OracleResult:
    """
    Compute free-flow travel time through network.
    
    Theory: With no congestion, vehicles travel at speed limit.
    
    Travel time = length / speed
    
    This assumes:
    - No congestion (density well below capacity)
    - Constant speed (no acceleration/deceleration)
    - No stops or interruptions
    
    Args:
        network: Network geometry
        params: Car-following parameters (for speed limit)
        
    Returns:
        OracleResult with travel time in seconds
    """
    # Effective speed is minimum of speed limit and vehicle max speed
    effective_speed = min(network.speed_limit, params.v_max)
    
    # Travel time (seconds)
    travel_time = network.length / effective_speed
    
    formula = "T = L / v"
    
    assumptions = (
        "Free-flow conditions (no congestion), constant speed, "
        "no acceleration/deceleration, no stops. "
        "Does NOT account for: initial acceleration, queue discharge, "
        "bottlenecks, traffic signals."
    )
    
    confidence = "HIGH"
    
    return OracleResult(
        value=travel_time,
        units="seconds",
        formula=formula,
        assumptions=assumptions,
        confidence=confidence
    )


def jam_density(params: CarFollowingParams) -> OracleResult:
    """
    Compute jam density (vehicles per km at standstill).
    
    Theory: At jam, vehicles are bumper-to-bumper with minimum gap.
    
    Space per vehicle = vehicle_length + min_gap
    Jam density = 1000 / space_per_vehicle  [veh/km]
    
    Args:
        params: Car-following parameters
        
    Returns:
        OracleResult with jam density in veh/km
    """
    # Space occupied per vehicle at standstill (meters)
    space_per_vehicle = params.vehicle_length + params.min_gap
    
    # Jam density (vehicles per kilometer)
    density = 1000.0 / space_per_vehicle
    
    formula = "k_jam = 1000 / (L + s_0)"
    
    assumptions = (
        "Standstill traffic jam, homogeneous vehicles. "
        "Does NOT account for: vehicle length distribution, "
        "driver behavior variations."
    )
    
    confidence = "HIGH"
    
    return OracleResult(
        value=density,
        units="veh/km",
        formula=formula,
        assumptions=assumptions,
        confidence=confidence
    )


def critical_density(params: CarFollowingParams) -> OracleResult:
    """
    Compute critical density (density at capacity).
    
    Theory: At capacity, vehicles travel at speed with equilibrium spacing.
    
    Space per vehicle = tau × v_max + vehicle_length + min_gap
    Critical density = 1000 / space_per_vehicle  [veh/km]
    
    Args:
        params: Car-following parameters
        
    Returns:
        OracleResult with critical density in veh/km
    """
    # Space occupied per vehicle at capacity (meters)
    space_per_vehicle = params.tau * params.v_max + params.vehicle_length + params.min_gap
    
    # Critical density (vehicles per kilometer)
    density = 1000.0 / space_per_vehicle
    
    formula = "k_crit = 1000 / (tau × v_max + L + s_0)"
    
    assumptions = (
        "Steady-state at capacity, homogeneous traffic, sigma=0. "
        "Critical density separates free-flow from congested regime."
    )
    
    confidence = "MEDIUM"
    if params.sigma > 0.1:
        confidence = "LOW"
        assumptions += f" NOTE: sigma={params.sigma} > 0 affects spacing distribution."
    
    return OracleResult(
        value=density,
        units="veh/km",
        formula=formula,
        assumptions=assumptions,
        confidence=confidence
    )


def minimum_safe_following_distance(
    speed: float,
    params: CarFollowingParams
) -> OracleResult:
    """
    Compute minimum safe following distance at given speed.
    
    Theory: Distance needed to avoid collision if leader brakes maximally.
    
    Safe distance = tau × v + min_gap + v² / (2 × decel)
    
    Components:
    - tau × v: Reaction distance during time headway
    - min_gap: Standing gap
    - v² / (2 × decel): Braking distance
    
    Args:
        speed: Current speed (m/s)
        params: Car-following parameters
        
    Returns:
        OracleResult with distance in meters
    """
    # Reaction distance
    reaction_distance = params.tau * speed
    
    # Braking distance (assuming constant deceleration)
    braking_distance = (speed ** 2) / (2.0 * params.decel)
    
    # Total safe distance
    safe_distance = reaction_distance + params.min_gap + braking_distance
    
    formula = "d_safe = tau × v + s_0 + v² / (2 × b)"
    
    assumptions = (
        "Leader stops instantaneously, follower reacts after tau seconds, "
        "constant deceleration. This is a CONSERVATIVE estimate. "
        "Does NOT account for: leader's braking capability, "
        "perception-reaction details."
    )
    
    confidence = "MEDIUM"
    
    return OracleResult(
        value=safe_distance,
        units="meters",
        formula=formula,
        assumptions=assumptions,
        confidence=confidence
    )


def compare_with_sumo(
    oracle_value: float,
    sumo_value: float,
    tolerance_percent: float = 10.0
) -> Tuple[bool, float, str]:
    """
    Compare oracle prediction with SUMO simulation result.
    
    Args:
        oracle_value: Value from oracle formula
        sumo_value: Value from SUMO simulation
        tolerance_percent: Acceptable percentage difference
        
    Returns:
        Tuple of (matches, percent_diff, interpretation)
    """
    if oracle_value == 0 and sumo_value == 0:
        return True, 0.0, "Both zero - perfect match"
    
    if oracle_value == 0 or sumo_value == 0:
        return False, float('inf'), "One value is zero - cannot compute percentage"
    
    # Percentage difference: |oracle - sumo| / oracle × 100
    percent_diff = abs(oracle_value - sumo_value) / abs(oracle_value) * 100.0
    
    matches = percent_diff <= tolerance_percent
    
    if matches:
        interpretation = f"MATCH within {tolerance_percent}% tolerance"
    else:
        interpretation = f"MISMATCH: {percent_diff:.1f}% difference exceeds {tolerance_percent}% tolerance"
    
    # Additional interpretation based on magnitude
    if percent_diff > 50:
        interpretation += " - MAJOR discrepancy, investigate model assumptions"
    elif percent_diff > 25:
        interpretation += " - Significant difference, check implementation details"
    elif percent_diff > 10:
        interpretation += " - Moderate difference, acceptable for approximate models"
    else:
        interpretation += " - Close agreement"
    
    return matches, percent_diff, interpretation


# Standard test parameters for single-lane deterministic scenario
STANDARD_TEST_PARAMS = CarFollowingParams(
    tau=1.0,
    v_max=16.67,  # ~60 km/h
    accel=2.6,
    decel=4.5,
    min_gap=2.5,
    vehicle_length=5.0,
    sigma=0.0  # Deterministic
)

STANDARD_TEST_NETWORK = NetworkGeometry(
    length=1000.0,  # 1 km
    num_lanes=1,
    speed_limit=16.67  # ~60 km/h
)
