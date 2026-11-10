"""
Tests for Calibration Objective Functions
"""

import pytest
import numpy as np
import math
from src.calibration.objectives import (
    mean_absolute_percentage_error,
    root_mean_squared_error,
    normalized_rmse,
    kolmogorov_smirnov_statistic,
    wasserstein_distance,
    flow_only_objective,
    multi_metric_objective,
    objective_to_fit_score,
    is_acceptable_fit,
    ObjectiveWeights,
    ACCEPTABLE_FIT_THRESHOLD
)


class TestMAPE:
    """Test Mean Absolute Percentage Error"""
    
    def test_mape_perfect_match(self):
        """Test MAPE with perfect match"""
        observed = np.array([100, 200, 300])
        simulated = np.array([100, 200, 300])
        
        mape = mean_absolute_percentage_error(observed, simulated)
        
        assert mape == 0.0
    
    def test_mape_simple_case(self):
        """Test MAPE with known values"""
        observed = np.array([100, 200])
        simulated = np.array([110, 180])
        
        # Expected: (|100-110|/100 + |200-180|/200) / 2 = (0.1 + 0.1) / 2 = 0.1
        mape = mean_absolute_percentage_error(observed, simulated)
        
        assert abs(mape - 0.1) < 0.001
    
    def test_mape_with_zeros(self):
        """Test MAPE with zero values (should filter them out)"""
        observed = np.array([0, 100, 200])
        simulated = np.array([10, 110, 180])
        
        # Should skip the zero observation
        mape = mean_absolute_percentage_error(observed, simulated)
        
        # Expected: (|100-110|/100 + |200-180|/200) / 2 = 0.1
        assert abs(mape - 0.1) < 0.001
    
    def test_mape_all_zeros(self):
        """Test MAPE when all observed are zero"""
        observed = np.array([0, 0, 0])
        simulated = np.array([10, 20, 30])
        
        mape = mean_absolute_percentage_error(observed, simulated)
        
        assert math.isnan(mape)


class TestRMSE:
    """Test Root Mean Squared Error"""
    
    def test_rmse_perfect_match(self):
        """Test RMSE with perfect match"""
        observed = np.array([10, 20, 30])
        simulated = np.array([10, 20, 30])
        
        rmse = root_mean_squared_error(observed, simulated)
        
        assert rmse == 0.0
    
    def test_rmse_simple_case(self):
        """Test RMSE with known values"""
        observed = np.array([10, 20, 30])
        simulated = np.array([11, 19, 31])
        
        # Expected: sqrt((1² + 1² + 1²) / 3) = sqrt(3/3) = 1.0
        rmse = root_mean_squared_error(observed, simulated)
        
        assert abs(rmse - 1.0) < 0.001


class TestNRMSE:
    """Test Normalized RMSE"""
    
    def test_nrmse_simple_case(self):
        """Test NRMSE with known values"""
        observed = np.array([10, 20, 30])  # Range = 20
        simulated = np.array([12, 22, 32])  # RMSE = 2
        
        # Expected: 2 / 20 = 0.1
        nrmse = normalized_rmse(observed, simulated)
        
        assert abs(nrmse - 0.1) < 0.001
    
    def test_nrmse_zero_range(self):
        """Test NRMSE when observed has zero range"""
        observed = np.array([10, 10, 10])
        simulated = np.array([11, 11, 11])
        
        nrmse = normalized_rmse(observed, simulated)
        
        assert math.isnan(nrmse)


class TestDistributionComparison:
    """Test distribution comparison metrics"""
    
    def test_ks_perfect_match(self):
        """Test KS statistic with identical distributions"""
        dist1 = np.array([1, 2, 3, 4, 5])
        dist2 = np.array([1, 2, 3, 4, 5])
        
        ks = kolmogorov_smirnov_statistic(dist1, dist2)
        
        assert ks == 0.0
    
    def test_ks_different_distributions(self):
        """Test KS statistic with different distributions"""
        dist1 = np.array([1, 2, 3, 4, 5])
        dist2 = np.array([10, 20, 30, 40, 50])
        
        ks = kolmogorov_smirnov_statistic(dist1, dist2)
        
        # Should be 1.0 (maximum difference)
        assert ks == 1.0
    
    def test_wasserstein_perfect_match(self):
        """Test Wasserstein distance with identical distributions"""
        dist1 = np.array([1, 2, 3, 4, 5])
        dist2 = np.array([1, 2, 3, 4, 5])
        
        wass = wasserstein_distance(dist1, dist2)
        
        assert wass == 0.0
    
    def test_wasserstein_simple_case(self):
        """Test Wasserstein distance with known case"""
        dist1 = np.array([0, 0, 0, 0, 0])
        dist2 = np.array([1, 1, 1, 1, 1])
        
        wass = wasserstein_distance(dist1, dist2)
        
        # All mass needs to move distance 1
        assert wass == 1.0
    
    def test_distribution_empty_input(self):
        """Test distribution metrics with empty input"""
        empty = np.array([])
        nonempty = np.array([1, 2, 3])
        
        ks = kolmogorov_smirnov_statistic(empty, nonempty)
        wass = wasserstein_distance(empty, nonempty)
        
        assert math.isnan(ks)
        assert math.isnan(wass)


class TestFlowOnlyObjective:
    """Test flow-only calibration objective"""
    
    def test_flow_only_perfect_fit(self):
        """Test flow-only objective with perfect fit"""
        observed = np.array([100, 200, 300])
        simulated = np.array([100, 200, 300])
        
        obj = flow_only_objective(observed, simulated)
        
        assert obj == 0.0
    
    def test_flow_only_imperfect_fit(self):
        """Test flow-only objective with imperfect fit"""
        observed = np.array([100, 200])
        simulated = np.array([110, 180])
        
        # Expected MAPE: 0.1
        obj = flow_only_objective(observed, simulated)
        
        assert abs(obj - 0.1) < 0.001


class TestMultiMetricObjective:
    """Test multi-metric calibration objective"""
    
    def test_multi_metric_perfect_fit(self):
        """Test multi-metric objective with perfect fit"""
        observed = {
            'flow': np.array([100, 200, 300]),
            'speed': np.array([15, 16, 17])
        }
        simulated = {
            'flow': np.array([100, 200, 300]),
            'speed': np.array([15, 16, 17])
        }
        
        obj, components = multi_metric_objective(observed, simulated)
        
        assert obj == 0.0
        assert 'flow' in components
        assert 'speed' in components
    
    def test_multi_metric_imperfect_fit(self):
        """Test multi-metric objective with imperfect fit"""
        observed = {
            'flow': np.array([100, 200]),
            'speed': np.array([10, 20])
        }
        simulated = {
            'flow': np.array([110, 180]),
            'speed': np.array([12, 22])
        }
        
        obj, components = multi_metric_objective(observed, simulated)
        
        # Should have non-zero objective
        assert obj > 0
        assert 'flow' in components
        assert 'speed' in components
    
    def test_multi_metric_missing_data(self):
        """Test multi-metric objective with missing metric"""
        observed = {
            'flow': np.array([100, 200]),
            # 'speed' missing
        }
        simulated = {
            'flow': np.array([110, 180]),
            'speed': np.array([15, 16])
        }
        
        obj, components = multi_metric_objective(observed, simulated)
        
        # Should use only flow
        assert not math.isnan(obj)
        assert 'flow' in components
        assert 'speed' not in components
    
    def test_multi_metric_no_available_metrics(self):
        """Test multi-metric objective with no available metrics"""
        observed = {}
        simulated = {}
        
        obj, components = multi_metric_objective(observed, simulated)
        
        assert math.isnan(obj)
        assert len(components) == 0
    
    def test_multi_metric_custom_weights(self):
        """Test multi-metric objective with custom weights"""
        observed = {
            'flow': np.array([100, 200]),
            'speed': np.array([10, 20])
        }
        simulated = {
            'flow': np.array([110, 190]),
            'speed': np.array([15, 25])
        }
        
        # Custom weights favoring flow
        weights = ObjectiveWeights(
            flow_weight=0.9,
            speed_weight=0.1,
            speed_variance_weight=0.0,
            headway_weight=0.0
        )
        
        obj_weighted, _ = multi_metric_objective(observed, simulated, weights=weights)
        
        # Default weights
        obj_default, _ = multi_metric_objective(observed, simulated)
        
        # Should give different results
        assert obj_weighted != obj_default


class TestObjectiveWeights:
    """Test ObjectiveWeights class"""
    
    def test_normalization(self):
        """Test weight normalization"""
        weights = ObjectiveWeights(
            flow_weight=2.0,
            speed_weight=1.0,
            speed_variance_weight=1.0,
            headway_weight=0.0
        )
        
        normalized = weights.normalize()
        
        # Should sum to 1.0
        total = (normalized.flow_weight + normalized.speed_weight +
                normalized.speed_variance_weight + normalized.headway_weight)
        assert abs(total - 1.0) < 0.001
    
    def test_active_weights(self):
        """Test getting active weights for available metrics"""
        weights = ObjectiveWeights()
        
        available = ['flow', 'speed']
        active = weights.get_active_weights(available)
        
        assert 'flow' in active
        assert 'speed' in active
        assert 'speed_variance' not in active
        assert 'headway' not in active
        
        # Should sum to 1.0
        assert abs(sum(active.values()) - 1.0) < 0.001


class TestFitScore:
    """Test objective to fit score conversion"""
    
    def test_perfect_fit_score(self):
        """Test fit score with perfect objective"""
        score = objective_to_fit_score(0.0, objective_range=(0.0, 1.0))
        
        assert score == 100.0
    
    def test_worst_fit_score(self):
        """Test fit score with worst objective"""
        score = objective_to_fit_score(1.0, objective_range=(0.0, 1.0))
        
        assert score == 0.0
    
    def test_mid_fit_score(self):
        """Test fit score with mid-range objective"""
        score = objective_to_fit_score(0.5, objective_range=(0.0, 1.0))
        
        # Should be 50
        assert abs(score - 50.0) < 0.1
    
    def test_fit_score_clamping(self):
        """Test that fit score is clamped to [0, 100]"""
        score_low = objective_to_fit_score(-1.0, objective_range=(0.0, 1.0))
        score_high = objective_to_fit_score(2.0, objective_range=(0.0, 1.0))
        
        assert score_low == 100.0
        assert score_high == 0.0
    
    def test_nan_objective(self):
        """Test fit score with NaN objective"""
        score = objective_to_fit_score(float('nan'), objective_range=(0.0, 1.0))
        
        assert score == 0.0


class TestAcceptableFit:
    """Test acceptable fit threshold"""
    
    def test_acceptable_fit_threshold(self):
        """Test that threshold is 80 per rubrics"""
        assert ACCEPTABLE_FIT_THRESHOLD == 80.0
    
    def test_is_acceptable_fit(self):
        """Test acceptable fit checking"""
        assert is_acceptable_fit(100.0) is True
        assert is_acceptable_fit(80.0) is True
        assert is_acceptable_fit(79.9) is False
        assert is_acceptable_fit(50.0) is False


class TestObjectiveMonotonicity:
    """Test that objectives are monotonic (worse data = worse score)"""
    
    def test_flow_objective_monotonicity(self):
        """Test that flow objective increases with worse fit"""
        observed = np.array([100, 200, 300])
        
        # Perfect fit
        sim_perfect = np.array([100, 200, 300])
        # Small error
        sim_small = np.array([105, 195, 305])
        # Large error
        sim_large = np.array([120, 180, 320])
        
        obj_perfect = flow_only_objective(observed, sim_perfect)
        obj_small = flow_only_objective(observed, sim_small)
        obj_large = flow_only_objective(observed, sim_large)
        
        # Objectives should increase
        assert obj_perfect < obj_small < obj_large


class TestNaNHandling:
    """Test that objectives handle NaN values gracefully"""
    
    def test_mape_with_nan_input(self):
        """Test MAPE with NaN in input"""
        observed = np.array([100, np.nan, 300])
        simulated = np.array([110, 200, 290])
        
        # Should handle NaN gracefully
        mape = mean_absolute_percentage_error(observed, simulated)
        
        # Result may be NaN or computed on non-NaN values
        # Either is acceptable as long as it doesn't crash
        assert isinstance(mape, (float, np.floating))
