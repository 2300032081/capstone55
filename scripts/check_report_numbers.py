"""Print the numeric provenance and detect unsourced edits to the report."""

import re

from make_report import render_report
from research_evidence import REPORTS


def main():
    expected, evidence = render_report()
    actual = (REPORTS / "final_report.md").read_text(encoding="utf-8")
    if actual != expected:
        raise SystemExit("Final report differs from the evidence-backed output. Run scripts/make_report.py.")
    # File paths and dataset or project names are identifiers, rather than measurements.
    prose = re.sub(r"\[[^]]+\]\([^)]+\)|ROBO-28|NGSIM I-80|NGSIM US-101", "", actual)
    numbers = sorted(re.findall(r"\d+(?:\.\d+)?", prose))
    sources = sorted(value for _, value, _, _ in evidence)
    if numbers != sources:
        raise SystemExit(f"Report numeric values differ from the source list: {numbers} vs {sources}")
    for label, value, path, location in evidence:
        print(f"{label}\t{value}\t{path}\t{location}")


if __name__ == "__main__":
    main()
