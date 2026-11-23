from collections import Counter

from src.common.errors import SimulationError
from src.experiments import matrix


def test_matrix_factors_and_pairing():
    profiles, seeds = ["c0", "c1", "c2", "c3", "c4"], [10, 21, 32]
    cells = matrix.enumerate_cells("sumo_example", profiles, seeds)
    assert len(cells) == len({cell.id for cell in cells}) == 150
    assert Counter(cell.seed for cell in cells) == {seed: 50 for seed in seeds}
    for profile in profiles:
        for approach in ("a", "b"):
            for level in (0, 25, 50, 75, 100):
                assert [cell.seed for cell in cells if
                        (cell.calibration, cell.approach, cell.penetration) == (profile, approach, level)] == seeds
    smoke = matrix.enumerate_cells("sumo_example", profiles, seeds, smoke=True)
    assert [(c.calibration, c.approach, c.penetration, c.seed) for c in smoke] == [
        ("c0", "a", 0, 10), ("c0", "a", 100, 10)]


def test_cache_requires_input_and_output_hashes(tmp_path):
    manifest = tmp_path / "cell.json"
    output = tmp_path / "trips.xml"
    output.write_text("<tripinfos/>", encoding="utf-8")
    row = {"status": "COMPLETE", "config_hash": "input-v1",
           "output_hashes": {str(output): matrix.file_hash(output)}}
    matrix.write_json(manifest, row)
    assert matrix.read_cache(manifest, "input-v1") == row
    assert matrix.read_cache(manifest, "input-v2") is None
    output.write_text("<corrupted/>", encoding="utf-8")
    assert matrix.read_cache(manifest, "input-v1") is None


def test_failure_retries_once_and_resumes_without_repeating(monkeypatch, tmp_path):
    calls = []

    def fail(*args, **kwargs):
        calls.append(args)
        raise SimulationError("simulation failure")

    monkeypatch.setattr(matrix, "run_dataset_scenario", fail)
    cell = matrix.Cell("sumo_example", "c0", "a", 25, 10)
    manifest = tmp_path / "cell.json"
    row = matrix.run_cell(cell, {}, 650, "input-v1", manifest)
    assert row["status"] == "FAILED" and row["metrics"] is None and len(row["attempts"]) == 2
    assert matrix.run_cell(cell, {}, 650, "input-v1", manifest) == row
    assert len(calls) == 2
    assert matrix.run_cell(cell, {}, 650, "input-v2", manifest)["status"] == "FAILED"
    assert len(calls) == 4


def test_aggregation_preserves_missing_values_and_reports_identical_profiles():
    def row(id_, seed, level, value):
        return {"id": id_, "seed": seed, "penetration": level, "calibration": "c0", "approach": "a",
                "status": "COMPLETE", "metrics": {"speed": {"mean": {"value": value}}}}

    summary, defects = matrix.statistics([row("x", 1, 0, 2), row("y", 2, 0, None), row("z", 1, 100, 2)])
    assert defects == [["x", "z"]]
    assert summary[0]["n_valid"] == 1 and summary[0]["n_planned"] == 2
    assert summary[0]["mean"] == 2 and summary[0]["sd"] is None and summary[0]["ci95_low"] is None
