"""Regenerate CSV, Markdown and LaTeX tables from archived results."""

import csv
import io

from research_evidence import (
    ACCEPTANCE, APPROACHES, RECOVERY_PROTOCOL, REPORTS, STABILITY, profiles, read, write,
)

OUT = REPORTS / "tables"


def latex_cell(value):
    escapes = {"\\": r"\textbackslash{}", "_": r"\_", "&": r"\&", "%": r"\%",
               "#": r"\#", "$": r"\$", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}",
               "^": r"\textasciicircum{}", "<": r"\textless{}", ">": r"\textgreater{}"}
    return "".join(escapes.get(char, char) for char in str(value))


def table(name, headers, rows, *, publication=True):
    rows = list(rows)
    output = io.StringIO(newline="")
    csv.writer(output, lineterminator="\n").writerows([headers, *rows])
    write(OUT / f"{name}.csv", output.getvalue())
    if not publication:
        return
    markdown = ["| " + " | ".join(str(field).replace("|", r"\|") for field in row) + " |"
                for row in [headers, ["---"] * len(headers), *rows]]
    write(OUT / f"{name}.md", "\n".join(markdown) + "\n")
    latex = ["\\begin{tabularx}{\\linewidth}{" + "l" + "X" * (len(headers) - 1) + "}"]
    for index, row in enumerate([headers, *rows]):
        latex.append(" & ".join(map(latex_cell, row)) + r" \\")
        if index == 0:
            latex.append(r"\hline")
    write(OUT / f"{name}.tex", "\n".join([*latex, r"\end{tabularx}"]) + "\n")


def kpi_rows(findings):
    fit, stability, agreement, recovery, safety = (findings[f"KPI{i}"]["value"] for i in range(1, 6))
    recovery_penetration = read(RECOVERY_PROTOCOL)["av_percent"]
    values = [
        ("Calibration fit", "Observed calibration window", "80/100", f"{fit:.2f}/100"),
        ("AV conclusion stability", "Frozen seed-variability reference", "80/100 per approach",
         ", ".join(f"{name} {stability[key]:.2f}/100" for key, name in APPROACHES.items())),
        ("Independent agreement", f"{agreement['baseline_percent']:.2f}%",
         f"{agreement['target_percent']:.2f}%", f"{agreement['calibrated_percent']:.2f}%"),
        ("Safe recovery", f"{recovery['baseline_percent']:.2f}% (human)",
         f"{recovery['baseline_percent'] + 3:.2f}%",
         f"{recovery['av_percent']:.2f}% at {recovery_penetration}% AV"),
        ("Safety violations", "Zero-event target", "0", f"At least {safety['events']} events"),
    ]
    for i, row in enumerate(values, 1):
        key = f"KPI{i}"
        yield (key, *row, findings[key]["status"])


def main():
    findings = read(ACCEPTANCE)["findings"]
    table("i80_kpis", ["KPI", "Measure", "Reference", "Target", "Achieved", "Status"], kpi_rows(findings))
    table("i80_negative_tests", ["Check", "Status", "Observed outcome"],
          [(key, f["status"], f["detail"]) for key, f in findings.items()
           if key.startswith("NT") or key == "Leakage"])
    accepted = profiles()
    keys = list(accepted[0]["params"])
    table("i80_calibrations", ["Profile", "Fit (/100)", *keys],
          [(r["trial"], f"{r['fit_score']:.2f}", *(r["params"][key] for key in keys))
           for r in accepted])
    study = read(STABILITY)
    table("i80_av_effects", ["Calibration", "Approach", "AV (%)", "Metric", "Mean effect",
          "95% CI low", "95% CI high", "Matched seeds"],
          [(r["calibration"], APPROACHES[r["approach"]], r["penetration"], r["metric"],
            r["mean"], *r["ci95"], r["n_pairs"]) for r in study["paired_effects"]], publication=False)
    table("i80_flip_results", ["Approach", "AV (%)", "Metric", "Threshold", "Result", "Qualifying flips"],
          [(APPROACHES[r["approach"]], r["penetration"], r["metric"], r["threshold"], r["status"],
            len(r["flips"])) for r in study["comparisons"]], publication=False)


if __name__ == "__main__":
    main()
