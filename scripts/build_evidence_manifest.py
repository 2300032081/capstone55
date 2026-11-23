"""Hash the published evidence for the ROBO-28 release review."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "reports/evidence_manifest.json"
CLI = "python -m src.cli.main"

COMMANDS = {
    "reports/figures/*": "python scripts/make_figures.py",
    "reports/tables/*": "python scripts/make_tables.py",
    "reports/final_report.md": "python scripts/make_report.py",
    "reports/ngsim_i80_calibrated_replay.gif": "python scripts/render_ngsim_replay.py",
    "reports/ngsim_i80_demo_verification.json": "python scripts/verify_ngsim_replay.py <replay directory recorded in report>",
    "results/ngsim_i80/braking_revision/entry_screen/*.json*": "python -m src.evaluation.ngsim_braking_revision --entry-screen --workers 6",
    "results/ngsim_i80/braking_revision/idm_screen/*.json*": "python -m src.evaluation.ngsim_braking_revision --idm-screen --workers 6",
    "results/ngsim_i80/braking_revision/geometry_screen/*.json*": "python -m src.evaluation.ngsim_braking_revision --geometry-screen --workers 6",
    "reports/final_report.tex": "LaTeX skeleton authored for Prompt 16",
    "reports/number_trace.tsv": "python scripts/check_report_numbers.py",
    "reports/review_packet/*": "Prepared manually for independent review",
    "reports/FINAL_ACCEPTANCE.md": "Prepared manually from the clean-room log and acceptance reports",
    "docs/remediation/v2_outcome.md": "Outcome record from python -m src.evaluation.ngsim_v2_eligibility",
    "docs/limitations.md": "Updated from the archived findings and recorded eligibility outcome",
    "docs/00_requirements/status_register.csv": "Updated from the archived findings and clean-room audit",
    "reports/clean_room/setup.log": "git clone --no-hardlinks . <temporary checkout>; python -m venv .venv; python -m pip install --upgrade pip; python -m pip install -r requirements.txt",
    "reports/clean_room/checkout.log": "git rev-parse HEAD; git ls-files; git status --short",
    "reports/clean_room/candidate_*install.log": "python -m pip install -r requirements.txt (candidate retry)",
    "reports/clean_room/candidate_pytest*": "python -m pytest -q -rs --junitxml candidate_pytest.xml",
    "reports/clean_room/fresh_pytest*": "python -m pytest -q -rs --junitxml fresh_pytest.xml",
    "reports/clean_room/final_pytest*": "python -m pytest -q -rs --junitxml final_pytest.xml",
    "reports/clean_room/candidate_pip_check.log": "python -m pip check",
    "reports/clean_room/raw_hash.log": "Get-FileHash datasets/ngsim_i80/raw/ngsim_i80_usdot.csv",
    "reports/clean_room/i80_prepare_hash_compare.log": "SHA-256 and split-manifest comparison against the archived preparation",
    "reports/clean_room/i80_acceptance_comparison.log": "Compare archived and replayed acceptance counts, finding statuses and values",
    "reports/clean_room/i80_archived_replay*": f"{CLI} evaluation acceptance --dataset ngsim_i80 (with archived evidence)",
    "reports/clean_room/pipeline_*scratch*": f"{CLI} pipeline run --dataset sumo_example --config configs/experiments/pipeline_sumo_example.yaml",
    "reports/clean_room/pipeline_budget_gate.log": f"{CLI} pipeline run --dataset sumo_example --config configs/experiments/pipeline_sumo_example.yaml",
    "reports/clean_room/fresh_*acceptance.json": "Dataset-specific evaluation acceptance commands in fresh_checks.tsv",
    "reports/clean_room/synthetic_post_pipeline_acceptance.*": f"{CLI} evaluation acceptance --dataset sumo_example",
    "reports/clean_room/stubs.tsv": "CLI stub invocations recorded in the Command column",
    "reports/clean_room/cli_portability_pytest.log": "python -m pytest tests/unit/test_cli.py -q -rs (first portability retry)",
    "reports/clean_room/fixed_datasets.tsv": "Dataset validation exit codes recorded during the first output-encoding retry",
    "reports/clean_room/pipeline_final_events.jsonl": f"{CLI} pipeline run --dataset sumo_example --config configs/experiments/pipeline_sumo_example.yaml [--resume]",
    "reports/clean_room/pipeline_hash_compare.log": "Compare scratch and resume checkpoint hashes and canonical archived metric digests",
    "reports/ngsim_i80/*": f"{CLI} evaluation acceptance --dataset ngsim_i80",
    "reports/sumo_example/*": f"{CLI} evaluation acceptance --dataset sumo_example",
    "datasets/ngsim_i80/raw/ngsim_i80_*": "python scripts/download_ngsim_i80.py",
    "datasets/ngsim_i80/processed/*": f"{CLI} data prepare --dataset ngsim_i80",
    "datasets/ngsim_us101/raw/ngsim_us101_*": "Official USDOT NGSIM US-101 query recorded in ngsim_us101_source.json",
    "results/ngsim_i80/boundary_calibration/b7d2899906f5/report.json":
        "python -m src.calibration.ngsim_boundary --hov --budget 12",
    "results/ngsim_i80/empirical_alternatives/*.json*": "python -m src.evaluation.ngsim_i80_alternatives",
    "results/ngsim_i80/validation/faf80600fb2f/validation_report_reviewed.json":
        f"{CLI} evaluation validate --dataset ngsim_i80 --calibration best; reviewed finding",
    "results/ngsim_i80/validation/heldout_access.jsonl": f"{CLI} evaluation validate --dataset ngsim_i80 --calibration best",
    "results/ngsim_i80/validation/calibration_closure.json": f"{CLI} evaluation validate --dataset ngsim_i80 --calibration best",
    "results/ngsim_i80/validation/*/calibrated_*/*_fcd.xml": f"{CLI} evaluation validate --dataset ngsim_i80 --calibration best",
    "results/ngsim_i80/av_stability/report.json": "python -m src.evaluation.ngsim_av_stability --workers 8",
    "results/ngsim_i80/av_stability/protocol.json": "python -m src.evaluation.ngsim_av_stability --workers 8",
    "results/ngsim_i80/av_stability/empirical_baseline.json": "python -m src.evaluation.ngsim_av_stability --workers 8",
    "results/ngsim_i80/av_stability/variance_by_metric.json": "Decompose the archived variance score by metric using the frozen formula",
    "results/ngsim_i80/braking_headway_screen.log": "python -m src.evaluation.ngsim_braking_revision --headway-screen --workers 6",
    "results/ngsim_i80/braking_revision/headway_screen/*.json*": "python -m src.evaluation.ngsim_braking_revision --headway-screen --workers 6",
    "results/ngsim_i80/recovery/*.json": "python -m src.evaluation.ngsim_recovery --workers 4",
    "results/ngsim_i80/recovery/*/telemetry.json": "python -m src.evaluation.ngsim_recovery --workers 4",
    "results/ngsim_i80/safety_audit.json": "python -m src.evaluation.ngsim_safety",
    "results/ngsim_us101/cross_site/*.json": "python -m src.evaluation.ngsim_us101",
    "results/ngsim_us101/independent_replication/*.json*": "python -m src.evaluation.ngsim_us101 --replicate",
    "results/ngsim_us101/independent_replication/segment.net.xml": "python -m src.evaluation.ngsim_us101 --replicate",
    "results/ngsim_us101/independent_replication/*/*.sumocfg": "python -m src.evaluation.ngsim_us101 --replicate",
    "results/ngsim_us101/independent_replication/*/*_fcd.xml": "python -m src.evaluation.ngsim_us101 --replicate",
    "results/ngsim_us101/replication.log": "python -m src.evaluation.ngsim_us101 --replicate",
    "results/calibration/sumo_example_ablation.json": f"{CLI} evaluation ablation --dataset sumo_example --confirm",
}


def inventory():
    files = {}
    commands = COMMANDS.copy()
    for audit_name, log_prefix in (("candidate_checks", ""), ("fresh_checks", "fresh_"),
                                   ("fixed_checks", "fixed_"), ("redirect_checks", "redirect_")):
        checks = ROOT / f"reports/clean_room/{audit_name}.tsv"
        if not checks.is_file():
            continue
        with checks.open(encoding="utf-8", newline="") as stream:
            for check in csv.DictReader(stream, delimiter="\t"):
                commands[f"reports/clean_room/{log_prefix}{check['Check']}.log"] = check["Command"]
        commands[checks.relative_to(ROOT).as_posix()] = "Clean-room command audit recorded by the verification runner"
    for path in sorted(ROOT.glob("reports/clean_room/pipeline_*resume*")):
        commands[path.relative_to(ROOT).as_posix()] = (
            f"{CLI} pipeline run --dataset sumo_example --config configs/experiments/pipeline_sumo_example.yaml --resume"
        )
    for pattern, command in commands.items():
        matches = sorted(path for path in ROOT.glob(pattern) if path.is_file())
        if not matches:
            raise SystemExit(f"Missing evidence: {pattern}")
        for path in matches:
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            files[path.relative_to(ROOT).as_posix()] = {
                "sha256": digest, "size_bytes": path.stat().st_size, "producing_command": command,
            }
    return {"schema_version": 1, "files": dict(sorted(files.items()))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    manifest = inventory()
    if args.verify:
        recorded = json.loads(OUTPUT.read_text(encoding="utf-8"))
        if recorded != manifest:
            changed = sorted(key for key in set(recorded["files"]) | set(manifest["files"])
                             if recorded["files"].get(key) != manifest["files"].get(key))
            raise SystemExit("Evidence manifest mismatch: " + ", ".join(changed))
    else:
        OUTPUT.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"{'Verified' if args.verify else 'Recorded'} {len(manifest['files'])} evidence files.")


if __name__ == "__main__":
    main()
