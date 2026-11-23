# Reproducibility

Run the commands from the repository root. Install the project dependencies from `pyproject.toml` into the local virtual environment. The reference environment used Python 3.11.9 and SUMO 1.27.1. The native matrix and recovery runners used libsumo and sumo-data 1.27.1 on Windows. [Environment report](../results/env_report.json) · [Native runner notes](av/ngsim_i80_stability_recovery.md)

## Regenerate the research outputs from archived evidence

```powershell
.\venv\Scripts\python.exe scripts\make_report.py
.\venv\Scripts\python.exe scripts\check_report_numbers.py
```

The first command regenerates all figures, tables, and the Markdown report. The second checks each displayed number and prints its JSON source and field. The archive contains result inputs under `results` and the reviewed acceptance report under `reports/ngsim_i80`. The figure and table scripts can also be run individually.

## Rerun the scientific evaluation

```powershell
.\venv\Scripts\python.exe scripts\verify_frozen.py
.\venv\Scripts\python.exe -m src.calibration.ngsim_boundary --hov --budget 12
.\venv\Scripts\python.exe -m src.evaluation.ngsim_i80_alternatives
.\venv\Scripts\python.exe -m src.cli.main evaluation validate --dataset ngsim_i80 --calibration best
.\venv\Scripts\python.exe -m src.evaluation.ngsim_av_stability --workers 8
.\venv\Scripts\python.exe -m src.evaluation.ngsim_recovery --workers 4
.\venv\Scripts\python.exe -m pytest tests\negative -q -rs
.\venv\Scripts\python.exe -m src.cli.main evaluation acceptance --dataset ngsim_i80
```

Use an isolated copy of the archived data and assets when replaying archived experiments. The I-80 acceptance command writes its reports and returns a failing status for the recorded empirical outcome. The reviewed holdout report applies the conjunctive interpretation documented in the original validation notes. The report generator reads that explicit reviewed artifact.

Calibration uses seeds 42, 43 and 44. The holdout, matrix and recovery use matched seeds 45, 46 and 47. The matrix's frozen seed-variability reference uses seeds 45 through 54. The reporting scripts use no random sampling. SUMO and libsumo versions, input hashes, seeds and output paths appear in the run manifests and protocols. Scheduling, runtime stamps, absolute paths and PDF metadata can differ across machines or runs. Compare reported metrics and the logged source hashes. [Training report](../results/ngsim_i80/boundary_calibration/b7d2899906f5/report.json) · [Holdout report](../results/ngsim_i80/validation/faf80600fb2f/validation_report_reviewed.json) · [AV protocol and input hashes](../results/ngsim_i80/av_stability/protocol.json) · [Recovery protocol](../results/ngsim_i80/recovery/protocol.json)

To replay the separate cross-site evaluation, run `.\venv\Scripts\python.exe -m src.evaluation.ngsim_us101` with the archived USDOT export and pre-frozen model. [Transfer protocol and hashes](../results/ngsim_us101/cross_site/protocol.json)
