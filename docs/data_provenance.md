# Data provenance

## NGSIM I-80

The project archived the official USDOT trajectory download and its selection predicate, download timestamp, row count and SHA-256 digest. The processed trajectories and frozen partition manifest record preparation and split provenance. The original export provides traffic observations. SUMO outputs provide modeled traffic and AV telemetry. [Dataset notes and procurement instructions](datasets/ngsim_i80.md) · [Raw source metadata](../datasets/ngsim_i80/raw/ngsim_i80_source.json) · [Split manifest](../datasets/ngsim_i80/processed/split_manifest.json) · [Calibration audit](../results/ngsim_i80/boundary_calibration/audit.json)

## NGSIM US-101

The raw USDOT export retains the published rows. The transfer evaluator counts exact repeats once when computing derived observations and records the excluded repeats in its result. The protocol records the source and model digests and the scoring segment. [Source metadata](../datasets/ngsim_us101/raw/ngsim_us101_source.json) · [Transfer protocol](../results/ngsim_us101/cross_site/protocol.json) · [Transfer results](../results/ngsim_us101/cross_site/report.json)

## Synthetic pipeline verification

The SUMO example network and reference runs provide a test case for the objective ablation. The ablation report labels its origin and the published figure contains a SYNTHETIC watermark. [Ablation result](../results/calibration/sumo_example_ablation.json)
