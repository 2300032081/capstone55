"""
Tests for Independent Analytical Oracle

Validates oracle formulas and SUMO comparison logic.
"""

import pytest
import math
from src.evaluation.oracle import (
    CarFollowingParams,
    NetworkGeometry,
    steady_state_capacity_per_lane,
    free_flow_travel_time,
    jam_density,
    critical_density,
    minimum_safe_following_distance,
    compare_with_sumo,
    STANDARD_TEST_PARAMS,
    STANDARD_TEST_NETWORK
)


class TestCapacityFormula:
    """Test steady-state capacity computation"""
    
    def test_capacity_basic(self):
        """Test capacity with standard parameters"""
        params = CarFollowingParams(
            tau=1.0,
            v_max=16.67,  # ~60 km/h
            accel=2.6,
            decel=4.5,
            min_gap=2.5,
            vehicle_length=5.0,
            sigma=0.0
        )
        
        result = steady_state_capacity_per_lane(params)
        
        # Expected capacity calculation:
        # space_headway = tau * v_max + vehicle_length + min_gap
        #               = 1.0 * 16.67 + 5.0 + 2.5 = 24.17 m
        # capacity = (v_max / space_headway) * 3600
        #          = (16.67 / 24.17) * 3600 ≈ 2484 veh/hour
        
        assert result.units == "veh/hour/lane"
        assert 2400 < result.value < 2600  # Approximate range
        assert result.confidence in ["HIGH", "MEDIUM", "LOW"]
    
    def test_capacity_with_different_tau(self):
        """Test that higher tau reduces capacity"""
        params_low_tau = CarFollowingParams(
            tau=0.5, v_max=16.67, accel=2.6, decel=4.5,
            min_gap=2.5, vehicle_length=5.0, sigma=0.0
        )
        params_high_tau = CarFollowingParams(
            tau=2.0, v_max=16.67, accel=2.6, decel=4.5,
            min_gap=2.5, vehicle_length=5.0, sigma=0.0
        )
        
        capacity_low = steady_state_capacity_per_lane(params_low_tau)
        capacity_high = steady_state_capacity_per_lane(params_high_tau)
        
        # Higher tau (larger headway) should reduce capacity
        assert capacity_low.value > capacity_high.value
    
    def test_capacity_confidence_with_sigma(self):
        """Test that sigma > 0 reduces confidence"""
        params_deterministic = STANDARD_TEST_PARAMS
        
        params_stochastic = CarFollowingParams(
            tau=1.0, v_max=16.67, accel=2.6, decel=4.5,
            min_gap=2.5, vehicle_length=5.0, sigma=0.5
        )
        
        result_det = steady_state_capacity_per_lane(params_deterministic)
        result_stoch = steady_state_capacity_per_lane(params_stochastic)
        
        # Confidence should be lower with stochasticity
        # (Although capacity value itself doesn't change in this simple formula)
        assert result_stoch.confidence == "LOW"


class TestFreeFlowTravelTime:
    """Test free-flow travel time computation"""
    
    def test_travel_time_basic(self):
        """Test travel time with standard parameters"""
        result = free_flow_travel_time(STANDARD_TEST_NETWORK, STANDARD_TEST_PARAMS)
        
        # Expected: 1000 m / 16.67 m/s = 60 seconds
        assert result.units == "seconds"
        assert abs(result.value - 60.0) < 0.1
        assert result.confidence == "HIGH"
    
    def test_travel_time_speed_limit_binding(self):
        """Test when speed limit is lower than vehicle max speed"""
        params = CarFollowingParams(
            tau=1.0, v_max=30.0, accel=2.6, decel=4.5,
            min_gap=2.5, vehicle_length=5.0, sigma=0.0
        )
        network = NetworkGeometry(
            length=1000.0, num_lanes=1, speed_limit=15.0
        )
        
        result = free_flow_travel_time(network, params)
        
        # Expected: 1000 m / 15.0 m/s = 66.67 seconds (speed limit binds)
        assert abs(result.value - 66.67) < 0.1


class TestDensityFormulas:
    """Test jam and critical density computations"""
    
    def test_jam_density(self):
        """Test jam density calculation"""
        result = jam_density(STANDARD_TEST_PARAMS)
        
        # Expected: 1000 / (5.0 + 2.5) = 133.33 veh/km
        assert result.units == "veh/km"
        assert abs(result.value - 133.33) < 0.1
        assert result.confidence == "HIGH"
    
    def test_critical_density(self):
        """Test critical density calculation"""
        result = critical_density(STANDARD_TEST_PARAMS)
        
        # Expected: 1000 / (1.0 * 16.67 + 5.0 + 2.5) ≈ 41.4 veh/km
        assert result.units == "veh/km"
        assert 40 < result.value < 45
        assert result.confidence in ["MEDIUM", "HIGH"]
    
    def test_jam_greater_than_critical(self):
        """Test that jam density > critical density"""
        jam = jam_density(STANDARD_TEST_PARAMS)
        critical = critical_density(STANDARD_TEST_PARAMS)
        
        # Jam density (vehicles stopped) should be higher than critical
        assert jam.value > critical.value


class TestSafeFollowingDistance:
    """Test minimum safe following distance computation"""
    
    def test_safe_distance_at_zero_speed(self):
        """Test safe distance at standstill"""
        result = minimum_safe_following_distance(0.0, STANDARD_TEST_PARAMS)
        
        # At v=0: d = tau*0 + min_gap + 0²/(2*decel) = min_gap
        assert result.units == "meters"
        assert abs(result.value - STANDARD_TEST_PARAMS.min_gap) < 0.01
    
    def test_safe_distance_increases_with_speed(self):
        """Test that safe distance increases with speed"""
        dist_10 = minimum_safe_following_distance(10.0, STANDARD_TEST_PARAMS)
        dist_20 = minimum_safe_following_distance(20.0, STANDARD_TEST_PARAMS)
        
        # Higher speed requires larger safe distance
        assert dist_20.value > dist_10.value
    
    def test_safe_distance_formula(self):
        """Test safe distance formula at specific speed"""
        speed = 15.0  # m/s
        result = minimum_safe_following_distance(speed, STANDARD_TEST_PARAMS)
        
        # Expected: tau*v + min_gap + v²/(2*decel)
        #         = 1.0*15 + 2.5 + 15²/(2*4.5)
        #         = 15 + 2.5 + 225/9
        #         = 15 + 2.5 + 25 = 42.5 m
        assert abs(result.value - 42.5) < 0.1


class TestSUMOComparison:
    """Test SUMO comparison logic"""
    
    def test_perfect_match(self):
        """Test comparison with perfect match"""
        matches, diff, interp = compare_with_sumo(100.0, 100.0, tolerance_percent=10.0)
        
        assert matches is True
        assert diff == 0.0
        assert "close agreement" in interp.lower()
    
    def test_within_tolerance(self):
        """Test comparison within tolerance"""
        matches, diff, interp = compare_with_sumo(100.0, 105.0, tolerance_percent=10.0)
        
        assert matches is True
        assert abs(diff - 5.0) < 0.01
        assert "MATCH" in interp
    
    def test_outside_tolerance(self):
        """Test comparison outside tolerance"""
        matches, diff, interp = compare_with_sumo(100.0, 120.0, tolerance_percent=10.0)
        
        assert matches is False
        assert abs(diff - 20.0) < 0.01
        assert "MISMATCH" in interp
    
    def test_both_zero(self):
        """Test comparison when both values are zero"""
        matches, diff, interp = compare_with_sumo(0.0, 0.0, tolerance_percent=10.0)
        
        assert matches is True
        assert diff == 0.0
    
    def test_one_zero(self):
        """Test comparison when one value is zero"""
        matches, diff, interp = compare_with_sumo(0.0, 100.0, tolerance_percent=10.0)
        
        assert matches is False
        assert math.isinf(diff)
    
    def test_interpretation_levels(self):
        """Test interpretation messages at different difference levels"""
        # Small difference
        _, _, interp_small = compare_with_sumo(100.0, 105.0, tolerance_percent=10.0)
        assert "Close agreement" in interp_small
        
        # Moderate difference
        _, _, interp_mod = compare_with_sumo(100.0, 115.0, tolerance_percent=5.0)
        assert "Moderate" in interp_mod or "acceptable" in interp_mod
        
        # Major difference
        _, _, interp_major = compare_with_sumo(100.0, 200.0, tolerance_percent=10.0)
        assert "MAJOR" in interp_major or "investigate" in interp_major.lower()


class TestParameterSensitivity:
    """Test sensitivity of oracle formulas to parameter changes"""
    
    def test_capacity_tau_sensitivity(self):
        """Test capacity sensitivity to tau parameter"""
        capacities = []
        for tau in [0.5, 1.0, 1.5, 2.0]:
            params = CarFollowingParams(
                tau=tau, v_max=16.67, accel=2.6, decel=4.5,
                min_gap=2.5, vehicle_length=5.0, sigma=0.0
            )
            result = steady_state_capacity_per_lane(params)
            capacities.append(result.value)
        
        # Capacity should monotonically decrease with increasing tau
        for i in range(len(capacities) - 1):
            assert capacities[i] > capacities[i+1]
    
    def test_capacity_mingap_sensitivity(self):
        """Test capacity sensitivity to min_gap parameter"""
        capacities = []
        for min_gap in [1.0, 2.0, 3.0, 4.0]:
            params = CarFollowingParams(
                tau=1.0, v_max=16.67, accel=2.6, decel=4.5,
                min_gap=min_gap, vehicle_length=5.0, sigma=0.0
            )
            result = steady_state_capacity_per_lane(params)
            capacities.append(result.value)
        
        # Capacity should monotonically decrease with increasing min_gap
        for i in range(len(capacities) - 1):
            assert capacities[i] > capacities[i+1]


# Fixture for oracle vs SUMO comparison test (integration-level)
# This would be run with actual SUMO simulation in integration tests
@pytest.fixture
def oracle_sumo_comparison_fixture():
    """Fixture for oracle-SUMO comparison test setup"""
    return {
        'params': STANDARD_TEST_PARAMS,
        'network': STANDARD_TEST_NETWORK,
        'tolerance': 15.0  # 15% tolerance for approximate match
    }
