"""Load the reviewed evidence used by the research report."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
I80 = Path("results/ngsim_i80")

ACCEPTANCE = Path("reports/ngsim_i80/acceptance_report.json")
FIT = I80 / "boundary_calibration/b7d2899906f5/report.json"
ALTERNATIVES = I80 / "empirical_alternatives/report.json"
VALIDATION = I80 / "validation/faf80600fb2f/validation_report_reviewed.json"
STABILITY = I80 / "av_stability/report.json"
RECOVERY = I80 / "recovery/report.json"
RECOVERY_PROTOCOL = I80 / "recovery/protocol.json"
TRANSFER = Path("results/ngsim_us101/cross_site/report.json")
ABLATION = Path("results/calibration/sumo_example_ablation.json")
APPROACHES = {"a": "CACC", "b": "TraCI ACC"}


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def profiles():
    return read(ALTERNATIVES)["selection"]["accepted"]


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
