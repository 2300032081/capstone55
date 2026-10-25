# ADR-001: Choice of SUMO as Simulation Platform

**Date:** 2026-10-25  
**Status:** Accepted  
**Deciders:** ROBO-28 Project Team

## Context

The project requires a microscopic traffic simulation platform to evaluate autonomous vehicle (AV) impact on traffic flow. Key requirements:

- Microscopic car-following models with calibratable parameters
- Ability to model mixed traffic (human-driven and AV)
- Support for multiple real-world datasets (NGSIM I-80, PeMS)
- Reproducibility (deterministic simulations with seed control)
- Programmable control during simulation (AV behavior injection)
- Open-source and well-documented

## Decision

We will use **SUMO (Simulation of Urban MObility)** version 1.x as the core simulation platform.

- SUMO provides calibratable car-following models (Krauss, IDM)
- TraCI (Traffic Control Interface) allows runtime control of vehicle behavior
- Supports importing NGSIM trajectories and building networks from OSM/shape files
- Deterministic with `--seed` parameter
- Mature ecosystem with sumolib and traci Python libraries
- Active community and extensive documentation

## Alternatives Considered

1. **VISSIM**: Commercial, not open-source, limited scriptability
2. **MATSim**: Agent-based, different paradigm, steeper learning curve for car-following calibration
3. **AIMSUN**: Commercial, expensive licensing
4. **Custom simulator**: High development cost, validation burden

## Consequences

### Positive

- Free and open-source, reproducible by others
- TraCI enables precise AV behavior modeling
- Strong Python integration via traci/sumolib
- Well-documented calibration workflows

### Negative

- Requires SUMO_HOME environment variable and separate installation
- traci/sumolib not pip-installable (must be on PYTHONPATH)
- XML configuration can be verbose
- Large-scale simulations (full I-80 dataset) may require optimization

## Implementation Notes

- Require SUMO version >= 1.15 (for recent TraCI features)
- Check SUMO_HOME at CLI startup, raise SumoNotFoundError if missing
- Use sumolib for network/demand generation
- Use traci for runtime control (AV behavior injection during O2 calibration and experiments)
- Store SUMO version in RunManifest for reproducibility
