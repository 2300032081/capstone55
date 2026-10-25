# ADR-005: Calibration Tool Selection Deferred to Phase 3

**Date:** 2026-10-25  
**Status:** Accepted  
**Deciders:** ROBO-28 Project Team

## Context

The project requires calibration of SUMO car-following parameters in two stages:

- **O1 (Objective 1)**: Network topology and demand generation parameters
  - Minimize discrepancy between observed and simulated traffic metrics
  - Parameters: route distribution, departure times, speed limits
  
- **O2 (Objective 2)**: AV car-following behavior parameters
  - Maximize target KPIs (throughput, speed, safety)
  - Parameters: AV tau, accel, decel, minGap, speedMode

Requirements:

- Black-box optimization (no gradients available)
- Multi-objective support (O2 has 5 competing KPIs)
- Constraint handling (parameter bounds, physical limits)
- Reproducibility (seed control)
- Trial history logging

Candidate tools:

1. **Optuna**: Bayesian optimization, multi-objective, pruning, SQLite storage
2. **Hyperopt**: Tree-structured Parzen Estimator, less active development
3. **Scipy.optimize**: Basic methods (Nelder-Mead, Powell), no trial history
4. **Genetic algorithms (DEAP, pymoo)**: Multi-objective, but slower convergence

## Decision

We will **defer the calibration tool choice to Phase 3** when calibration is implemented. At that time:

- Baseline KPIs will be measured (O1 completed)
- Simulation runtime characteristics will be known
- Multi-objective tradeoffs will be better understood

**Initial recommendation**: Optuna for both O1 and O2.

- O1: Single-objective minimization (sum of squared errors)
- O2: Multi-objective with weighted sum or Pareto frontier exploration

## Rationale for Deferral

1. **No calibration in Prompt 1**: Repository foundation phase, no experiments yet
2. **Baseline data needed**: Cannot tune KPI weights without baseline measurements
3. **Tool interchangeability**: All candidate tools have similar APIs, easy to swap
4. **Phase 3 focus**: Calibration implementation phase is the natural decision point

## Provisional Implementation Plan

### Phase 3 Calibration Implementation

1. Create `src/calibration/optimizer.py`:
   - Abstract `Optimizer` class with `optimize(objective_fn, bounds, n_trials)`
   - Concrete implementations: `OptunaOptimizer`, `ScipyOptimizer`, etc.

2. Create objective functions:
   - `O1_objective(params)`: Run simulation, compute SSE vs observed data
   - `O2_objective(params)`: Run simulation, compute weighted KPI sum

3. Record calibration runs:
   - Save best parameters to `results/calibration/<calibration_id>/best_params.json`
   - Save trial history to `results/calibration/<calibration_id>/trials.csv`
   - Optuna: persist SQLite database `results/calibration/<calibration_id>/study.db`

### Configuration

Calibration parameters defined in YAML:

```yaml
# configs/calibration/o2_config.yaml
optimizer: "optuna"
n_trials: 100
timeout_seconds: 3600
sampler: "TPE"  # Tree-structured Parzen Estimator

parameters:
  av_tau:
    type: "float"
    min: 0.5
    max: 2.0
  av_accel:
    type: "float"
    min: 1.0
    max: 4.0
  # ... other parameters

objectives:
  - name: "throughput"
    weight: 0.25
  - name: "speed"
    weight: 0.25
  # ... other objectives
```

## Alternatives Considered

1. **Choose Optuna now**: Low risk, but premature commitment
2. **Build custom optimizer**: High development cost, reinventing wheel
3. **No optimization (manual tuning)**: Not reproducible, labor-intensive

## Consequences

### Positive

- Decision made with full context (baseline data, runtime characteristics)
- Flexibility to choose best tool for measured requirements
- No wasted effort if initial choice proves unsuitable
- Phase 3 team can evaluate latest tool versions

### Negative

- Slightly delays calibration implementation (must choose tool then)
- Risk of analysis paralysis in Phase 3

## Implementation Notes for Phase 3

- Add `optuna` to requirements.in if chosen
- Create abstract `Optimizer` interface for future tool swaps
- Store calibration_id in RunManifest to link experiment runs to calibration
- Record Optuna version in manifest for reproducibility
- Use deterministic samplers with seed for reproducible calibration
- CLI: `robo28 calibration run --objective o1 --dataset ngsim_i80 --trials 100`
