"""
Calibration Objective Functions

Defines objective functions for parameter calibration with documented units,
weights, and normalization. Weights are set before seeing any results.
"""

import numpy as np
import math
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from scipy import stats
from pathlib import Path


@dataclass
class ObjectiveWeights:
    """
    Weights for multi-metric objective function.
    
    FROZEN BEFORE CALIBRATION: These weights must not be changed after
    seeing any calibration results. Set based on domain knowledge only.
    """
    # Flow accuracy weight
    flow_weight: float = 0.40  # 40% - most important for traffic model fit
    
    # Speed match weight  
    speed_weight: float = 0.30  # 30% - second priority
    
    # Speed variance weight (if available)
    speed_variance_weight: float = 0.20  # 20% - distribution shape
    
    # Headway distribution weight (if available)
    headway_weight: float = 0.10  # 10% - car-following detail
    
    def normalize(self) -> 'ObjectiveWeights':
        """Normalize weights to sum to 1.0"""
        total = self.flow_weight + self.speed_weight + self.speed_variance_weight + self.headway_weight
        return ObjectiveWeights(
            flow_weight=self.flow_weight / total,
            speed_weight=self.speed_weight / total,
            speed_variance_weight=self.speed_variance_weight / total,
            headway_weight=self.headway_weight / total
        )
    
    def get_active_weights(self, available_metrics: List[str]) -> Dict[str, float]:
        """
        Get weights for available metrics, normalized to sum to 1.0
        
        Args:
            available_metrics: List of available metric names
            
        Returns:
            Dictionary of metric names to weights
        """
        weights = {}
        
        if 'flow' in available_metrics:
            weights['flow'] = self.flow_weight
        if 'speed' in available_metrics:
            weights['speed'] = self.speed_weight
        if 'speed_variance' in available_metrics:
            weights['speed_variance'] = self.speed_variance_weight
        if 'headway' in available_metrics:
            weights['headway'] = self.headway_weight
        
        # Normalize to sum to 1.0
        total = sum(weights.values())
        if total > 0:
            weights = {k: v / total for k, v in weights.items()}
        
        return weights


def mean_absolute_percentage_error(observed: np.ndarray, simulated: np.ndarray) -> float:
    """
    Compute Mean Absolute Percentage Error (MAPE).
    
    MAPE = (1/n) × Σ |observed - simulated| / |observed|
    
    Units: dimensionless (percentage)
    Range: [0, ∞) where 0 = perfect match
    
    Args:
        observed: Observed values
        simulated: Simulated values
        
    Returns:
        MAPE value
    """
    # Filter out zeros to avoid division by zero
    mask = np.isfinite(observed) & np.isfinite(simulated) & (observed != 0)
    if not np.any(mask):
        return np.nan
    
    errors = np.abs((observed[mask] - simulated[mask]) / observed[mask])
    return float(np.mean(errors))


def root_mean_squared_error(observed: np.ndarray, simulated: np.ndarray) -> float:
    """
    Compute Root Mean Squared Error (RMSE).
    
    RMSE = sqrt((1/n) × Σ (observed - simulated)²)
    
    Units: same as input data
    Range: [0, ∞) where 0 = perfect match
    
    Args:
        observed: Observed values
        simulated: Simulated values
        
    Returns:
        RMSE value in same units as input
    """
    return np.sqrt(np.mean((observed - simulated) ** 2))


def normalized_rmse(observed: np.ndarray, simulated: np.ndarray) -> float:
    """
    Compute Normalized Root Mean Squared Error (NRMSE).
    
    NRMSE = RMSE / (max(observed) - min(observed))
    
    Units: dimensionless
    Range: [0, ∞) where 0 = perfect match
    
    Args:
        observed: Observed values
        simulated: Simulated values
        
    Returns:
        NRMSE value (dimensionless)
    """
    paired = np.isfinite(observed) & np.isfinite(simulated)
    if not paired.any():
        return np.nan
    observed, simulated = observed[paired], simulated[paired]
    rmse = root_mean_squared_error(observed, simulated)
    obs_range = np.max(observed) - np.min(observed)
    
    if obs_range == 0:
        return np.nan
    
    return rmse / obs_range


def kolmogorov_smirnov_statistic(
    observed_distribution: np.ndarray,
    simulated_distribution: np.ndarray
) -> float:
    """
    Compute Kolmogorov-Smirnov test statistic for distribution comparison.
    
    KS statistic = max|F_obs(x) - F_sim(x)| over all x
    
    Units: dimensionless
    Range: [0, 1] where 0 = perfect match
    
    Args:
        observed_distribution: Observed distribution samples
        simulated_distribution: Simulated distribution samples
        
    Returns:
        KS statistic (0 = perfect, 1 = maximally different)
    """
    observed_distribution = observed_distribution[np.isfinite(observed_distribution)]
    simulated_distribution = simulated_distribution[np.isfinite(simulated_distribution)]
    if len(observed_distribution) == 0 or len(simulated_distribution) == 0:
        return np.nan
    
    # Two-sample KS test
    ks_stat, _ = stats.ks_2samp(observed_distribution, simulated_distribution)
    return float(ks_stat)


def wasserstein_distance(
    observed_distribution: np.ndarray,
    simulated_distribution: np.ndarray
) -> float:
    """
    Compute Wasserstein distance (Earth Mover's Distance) between distributions.
    
    Also known as the 1-Wasserstein distance or Earth Mover's Distance.
    Measures minimum "cost" to transform one distribution into another.
    
    Units: same as input data
    Range: [0, ∞) where 0 = perfect match
    
    Args:
        observed_distribution: Observed distribution samples
        simulated_distribution: Simulated distribution samples
        
    Returns:
        Wasserstein distance in same units as input
    """
    observed_distribution = observed_distribution[np.isfinite(observed_distribution)]
    simulated_distribution = simulated_distribution[np.isfinite(simulated_distribution)]
    if len(observed_distribution) == 0 or len(simulated_distribution) == 0:
        return np.nan
    
    return stats.wasserstein_distance(observed_distribution, simulated_distribution)


def flow_only_objective(
    observed_flow: np.ndarray,
    simulated_flow: np.ndarray
) -> float:
    """
    Flow-only calibration objective (simple baseline).
    
    Objective = MAPE(flow)
    
    Units: dimensionless (percentage)
    Range: [0, ∞) where 0 = perfect match
    Lower is better.
    
    Args:
        observed_flow: Observed flow counts (veh/5min or similar)
        simulated_flow: Simulated flow counts (same units)
        
    Returns:
        MAPE value (lower is better)
    """
    return mean_absolute_percentage_error(observed_flow, simulated_flow)


def multi_metric_objective(
    observed_metrics: Dict[str, np.ndarray],
    simulated_metrics: Dict[str, np.ndarray],
    weights: Optional[ObjectiveWeights] = None,
    distribution_metric: str = 'wasserstein'
) -> Tuple[float, Dict[str, float]]:
    """
    Multi-metric calibration objective combining flow, speed, variance, and headway.
    
    Objective = Σ (weight_i × normalized_error_i)
    
    Components:
    - Flow: MAPE (dimensionless)
    - Speed: NRMSE (dimensionless)
    - Speed variance: Wasserstein or KS distance (normalized by observed range)
    - Headway: Wasserstein or KS distance (normalized by observed range)
    
    Units: dimensionless (all components normalized)
    Range: [0, ∞) where 0 = perfect match
    Lower is better.
    
    Args:
        observed_metrics: Dictionary with keys 'flow', 'speed', 'speed_variance', 'headway'
        simulated_metrics: Dictionary with same keys as observed
        weights: Optional ObjectiveWeights (uses defaults if None)
        distribution_metric: 'wasserstein' or 'ks' for distribution comparisons
        
    Returns:
        Tuple of (total_objective_value, component_scores_dict)
    """
    if weights is None:
        weights = ObjectiveWeights().normalize()
    
    # Determine which metrics are available
    available_metrics = []
    for metric in ['flow', 'speed', 'speed_variance', 'headway']:
        if metric in observed_metrics and metric in simulated_metrics:
            if observed_metrics[metric] is not None and simulated_metrics[metric] is not None:
                if len(observed_metrics[metric]) > 0 and len(simulated_metrics[metric]) > 0:
                    available_metrics.append(metric)
    
    if len(available_metrics) == 0:
        return np.nan, {}
    
    # Compute component scores
    components = {}
    
    # Flow component (MAPE)
    if 'flow' in available_metrics:
        flow_mape = mean_absolute_percentage_error(
            observed_metrics['flow'],
            simulated_metrics['flow']
        )
        components['flow'] = flow_mape
    
    # Speed component (NRMSE)
    if 'speed' in available_metrics:
        speed_nrmse = normalized_rmse(
            observed_metrics['speed'],
            simulated_metrics['speed']
        )
        components['speed'] = speed_nrmse
    
    # Speed variance component (distribution comparison)
    if 'speed_variance' in available_metrics:
        if distribution_metric == 'wasserstein':
            speed_var_dist = wasserstein_distance(
                observed_metrics['speed_variance'],
                simulated_metrics['speed_variance']
            )
            # Normalize by observed range
            obs_range = np.max(observed_metrics['speed_variance']) - np.min(observed_metrics['speed_variance'])
            if obs_range > 0:
                speed_var_dist /= obs_range
        else:  # KS statistic
            speed_var_dist = kolmogorov_smirnov_statistic(
                observed_metrics['speed_variance'],
                simulated_metrics['speed_variance']
            )
        components['speed_variance'] = speed_var_dist
    
    # Headway component (distribution comparison)
    if 'headway' in available_metrics:
        if distribution_metric == 'wasserstein':
            headway_dist = wasserstein_distance(
                observed_metrics['headway'],
                simulated_metrics['headway']
            )
            # Normalize by observed range
            obs_range = np.max(observed_metrics['headway']) - np.min(observed_metrics['headway'])
            if obs_range > 0:
                headway_dist /= obs_range
        else:  # KS statistic
            headway_dist = kolmogorov_smirnov_statistic(
                observed_metrics['headway'],
                simulated_metrics['headway']
            )
        components['headway'] = headway_dist
    
    active_weights = weights.get_active_weights([
        name for name, value in components.items() if math.isfinite(value)
    ])
    if not active_weights:
        return np.nan, components
    return sum(active_weights[name] * components[name] for name in active_weights), components


def objective_to_fit_score(objective_value: float, objective_range: Tuple[float, float] = (0.0, 1.0)) -> float:
    """
    Return the legacy objective diagnostic on a 0-100 scale.

    Use calibration_fit_score for the frozen five-component rubric.
    
    Mapping (for MAPE-like objectives where lower is better):
    - objective = 0.0 → score = 100 (perfect fit)
    - objective = objective_range[1] → score = 0 (worst fit)
    
    Linear interpolation between these points.
    
    Args:
        objective_value: Raw objective function value (lower is better)
        objective_range: (min, max) range for normalization
        
    Returns:
        Fit score in range [0, 100]
    """
    if math.isnan(objective_value):
        return 0.0
    
    min_obj, max_obj = objective_range
    
    # Clamp to range
    objective_value = max(min_obj, min(max_obj, objective_value))
    
    # Linear mapping: score = 100 × (1 - (obj - min) / (max - min))
    if max_obj == min_obj:
        return 100.0 if objective_value == min_obj else 0.0
    
    normalized = (objective_value - min_obj) / (max_obj - min_obj)
    score = 100.0 * (1.0 - normalized)
    
    return max(0.0, min(100.0, score))


# Acceptable fit threshold from rubrics.md
ACCEPTABLE_FIT_THRESHOLD = 80.0  # Score ≥ 80 = "Good fit or better"


def is_acceptable_fit(fit_score: float) -> bool:
    """
    Check if fit score meets acceptable threshold per rubrics.md.
    
    Args:
        fit_score: Calibration fit score (0-100)
        
    Returns:
        True if score >= 80 (acceptable), False otherwise
    """
    return fit_score >= ACCEPTABLE_FIT_THRESHOLD


def calibration_fit_score(observed, simulated):
    """Return KPI1 and its components, with an unavailable score if evidence is missing."""
    lane_scores = [
        100 * (1 - kolmogorov_smirnov_statistic(samples, simulated["lane_speeds"][lane]))
        for lane, samples in observed["lane_speeds"].items()
        if lane in simulated["lane_speeds"]
    ]
    speed = math.nan
    if lane_scores and observed["lane_speeds"].keys() == simulated["lane_speeds"].keys():
        speed = float(np.mean(lane_scores))
    flow_error = mean_absolute_percentage_error(observed["flow"], simulated["flow"])
    headway_error = kolmogorov_smirnov_statistic(
        observed["headway"][observed["headway"] < 5],
        simulated["headway"][simulated["headway"] < 5],
    )
    observed_rate = observed["lane_change_rate"]
    lane_change = math.nan if observed_rate <= 0 else max(
        0.0, 100 * (1 - abs(observed_rate - simulated["lane_change_rate"]) / observed_rate)
    )

    correlations = []
    obs_flow, sim_flow = observed["flow_series"], simulated["flow_series"]
    for lag in range(-2, 3):
        obs_window = obs_flow[max(-lag, 0):len(obs_flow) - max(lag, 0)]
        sim_window = sim_flow[max(lag, 0):len(sim_flow) - max(-lag, 0)]
        paired = np.isfinite(obs_window) & np.isfinite(sim_window)
        x, y = obs_window[paired], sim_window[paired]
        if len(x) >= 2 and np.ptp(x) and np.ptp(y):
            correlations.append(float(np.corrcoef(x, y)[0, 1]))

    components = {
        "speed_distribution": speed,
        "flow_accuracy": max(0.0, 100 * (1 - flow_error)) if math.isfinite(flow_error) else math.nan,
        "headway_distribution": 100 * (1 - headway_error),
        "lane_change_frequency": lane_change,
        "temporal_correlation": 100 * min(1.0, max(0.0, max(correlations))) if correlations else math.nan,
    }
    weights = dict(zip(components, (0.30, 0.25, 0.20, 0.15, 0.10)))
    score = sum(components[name] * weight for name, weight in weights.items())
    return float(score), {name: float(value) for name, value in components.items()}
