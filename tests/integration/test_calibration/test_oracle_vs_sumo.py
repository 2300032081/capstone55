"""
Integration Test: Oracle vs SUMO Comparison

Validates oracle formulas against actual SUMO simulation outputs.
This is the critical independent validation test.
"""

import shutil

import pytest

from src.evaluation.oracle_fixture import check_capacity_fixture
from src.evaluation.oracle import (
    CarFollowingParams,
    steady_state_capacity_per_lane,
    STANDARD_TEST_PARAMS
)


@pytest.mark.integration
@pytest.mark.slow
class TestOracleVsSUMO:
    """Test oracle predictions against SUMO simulation"""
    
    def test_capacity_oracle_vs_sumo(self, tmp_path):
        if not shutil.which("sumo") or not shutil.which("netconvert"):
            pytest.skip("SUMO and netconvert are required")
        result = check_capacity_fixture(tmp_path)
        assert result["trip_count"] > 0
        assert result["mean_departure_delay_s"] > 0
        assert result["matched"], result

    def test_capacity_oracle_explanation(self):
        """
        Document capacity oracle formula and expected SUMO behavior.
        
        This test DOCUMENTS the oracle formula without running full calibration.
        Actual capacity validation would require steady-state traffic measurement.
        """
        params = CarFollowingParams(
            tau=1.0,
            v_max=16.67,
            accel=2.6,
            decel=4.5,
            min_gap=2.5,
            vehicle_length=5.0,
            sigma=0.0
        )
        
        oracle_result = steady_state_capacity_per_lane(params)
        capacity = oracle_result.value
        
        print()
        print("=" * 70)
        print("ORACLE: Steady-State Capacity Formula")
        print("=" * 70)
        print(f"Formula: {oracle_result.formula}")
        print(f"Predicted capacity: {capacity:.1f} veh/hour/lane")
        print()
        print("Assumptions:")
        print(f"  {oracle_result.assumptions}")
        print()
        print("Confidence: {}".format(oracle_result.confidence))
        print()
        print("Validation approach:")
        print("  1. Run SUMO at steady-state near capacity")
        print("  2. Measure throughput over extended period")
        print("  3. Compare with oracle prediction")
        print("  4. Expect 10-20% discrepancy due to:")
        print("     - Acceleration/deceleration zones")
        print("     - Driver heterogeneity")
        print("     - Random fluctuations")
        print("=" * 70)
        print()
        
        # Expected capacity range for these parameters
        assert 2200 < capacity < 2700, f"Capacity {capacity} outside expected range"
    
    def test_oracle_sensitivity_to_tau(self):
        """
        Test that oracle capacity formula is sensitive to tau parameter.
        
        This validates that the formula responds correctly to parameter changes.
        """
        capacities = []
        tau_values = [0.5, 1.0, 1.5, 2.0]
        
        for tau in tau_values:
            params = CarFollowingParams(
                tau=tau,
                v_max=16.67,
                accel=2.6,
                decel=4.5,
                min_gap=2.5,
                vehicle_length=5.0,
                sigma=0.0
            )
            result = steady_state_capacity_per_lane(params)
            capacities.append(result.value)
        
        print()
        print("Oracle Capacity Sensitivity to tau:")
        for tau, cap in zip(tau_values, capacities):
            print(f"  tau={tau:.1f}s → capacity={cap:.1f} veh/hr/lane")
        print()
        
        # Capacity should monotonically decrease with increasing tau
        for i in range(len(capacities) - 1):
            assert capacities[i] > capacities[i+1], (
                f"Capacity should decrease with increasing tau, "
                f"but got {capacities[i]:.1f} >= {capacities[i+1]:.1f}"
            )


@pytest.mark.integration
class TestOracleDocumentation:
    """Document oracle assumptions and limitations"""
    
    def test_document_oracle_limitations(self):
        """
        Document known limitations of oracle formulas.
        
        This is NOT a test failure if SUMO disagrees - it documents WHY
        disagreements are expected and acceptable.
        """
        print()
        print("=" * 70)
        print("ORACLE LIMITATIONS AND EXPECTED DISCREPANCIES")
        print("=" * 70)
        print()
        print("The analytical oracle provides IDEALIZED predictions based on")
        print("steady-state car-following theory. Real SUMO simulations differ due to:")
        print()
        print("1. ACCELERATION/DECELERATION ZONES")
        print("   - Oracle: Assumes constant speed")
        print("   - SUMO: Vehicles accelerate from stop, decelerate before stop")
        print("   - Impact: Travel time 5-15% higher in SUMO")
        print()
        print("2. DRIVER HETEROGENEITY")
        print("   - Oracle: Homogeneous vehicles, sigma=0")
        print("   - SUMO: Can simulate stochastic behavior (sigma > 0)")
        print("   - Impact: Capacity 5-10% lower in SUMO")
        print()
        print("3. NETWORK GEOMETRY")
        print("   - Oracle: Single lane, no junctions")
        print("   - SUMO: Lane changes, merges, bottlenecks")
        print("   - Impact: Capacity 10-30% lower with bottlenecks")
        print()
        print("4. TRANSIENT EFFECTS")
        print("   - Oracle: Steady-state equilibrium")
        print("   - SUMO: Start-up, queue discharge, wave propagation")
        print("   - Impact: Time-varying behavior")
        print()
        print("ACCEPTABLE DISCREPANCY RANGES:")
        print("  - Free-flow travel time: ±15%")
        print("  - Steady-state capacity: ±20%")
        print("  - Critical density: ±25%")
        print()
        print("UNACCEPTABLE DISCREPANCIES (require investigation):")
        print("  - Oracle and SUMO differ by >50%")
        print("  - Opposite trends (e.g., higher tau → higher capacity)")
        print("  - Formula shows zero sensitivity to parameter changes")
        print("=" * 70)
        print()
        
        # This test always passes - it's documentation
        assert True
