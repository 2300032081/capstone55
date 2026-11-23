# Research methods

I-80 is the primary empirical dataset. Its chronological split separates calibration traffic from the later scoring observations. The calibration search uses flow, speed, headway and lane-change measurements from the calibration portion. The selected profile and alternatives were each confirmed with matched seeds. [Frozen split](00_requirements/split_definition.md) · [Calibration fit and source audit](calibration/ngsim_i80_boundary_fit.md) · [Alternative-selection rules](calibration/alternative_rules.md)

The independent evaluation freezes the profiles before opening the holdout. It compares simulated flow, headway and lane speeds against observed intervals. A window must meet all required checks to count as agreement. [Independent validation](calibration/ngsim_i80_heldout_validation.md) · [Held-out access log](../results/ngsim_i80/validation/heldout_access.jsonl)

The I-80 AV matrix pairs each simulated AV condition with a human control at the same seed and calibration. Positive effects indicate more throughput, less delay or a lower safety-event rate. The paired Student t intervals summarize between-seed variation. The frozen sign-flip criterion and the overall stability rubric measure different properties of the results. [AV approaches and trade-offs](av/tradeoff_A_vs_B.md) · [Matrix, fault injection and safety methods](av/ngsim_i80_stability_recovery.md) · [Frozen rubrics](00_requirements/rubrics.md)

The independent US-101 transfer uses a pre-frozen model and its own observed traffic episode. The flow-only and multi-metric ablation was a synthetic pipeline verification. [US-101 transfer methods](datasets/ngsim_us101.md) · [Synthetic ablation design](av/prompt_12_verification.md)
