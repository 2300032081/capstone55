import json

import pytest

from src.common.errors import SimulationError
from src.evaluation import ngsim_transfer, ngsim_validation
from src.evaluation.validation import check_calibration_access


def test_calibration_cannot_request_holdout(monkeypatch, tmp_path):
    reads = []
    monkeypatch.setattr(ngsim_transfer.pd, "read_parquet", lambda *args, **kwargs: reads.append(kwargs))
    with pytest.raises(SimulationError, match="crosses the frozen cutoff"):
        ngsim_transfer.read_window(tmp_path / "tracks.parquet", 1000, 2, 2000, tmp_path)
    with pytest.raises(SimulationError, match="revision closure"):
        ngsim_transfer.read_window(tmp_path / "tracks.parquet", 2000, 2, 2000, tmp_path, validation=True)
    assert reads == []


def test_holdout_reader_requires_saved_matching_closure(monkeypatch, tmp_path):
    reads = []
    monkeypatch.setattr(ngsim_validation, "ROOT", tmp_path)
    monkeypatch.setattr(ngsim_validation.pd, "read_parquet", lambda *args, **kwargs: reads.append(kwargs))
    closure = {"calibration_closed": True, "start_ms": 2000, "end_exclusive_ms": 3000}
    (tmp_path / "calibration_closure.json").write_text(json.dumps({**closure, "start_ms": 1900}), encoding="utf-8")
    with pytest.raises(SimulationError, match="saved and verified calibration closure"):
        ngsim_validation._read_holdout(closure, tmp_path / "tracks.parquet")
    assert reads == []


def test_archived_access_guard_rejects_missing_or_leaked_records():
    allowed = {"partition": "calibration", "start_ms": 1000, "end_exclusive_ms": 2000, "split_sha256": "frozen"}
    check_calibration_access([allowed], 2000, "frozen")
    for records in ([], [{**allowed, "end_exclusive_ms": 2001}], [{**allowed, "partition": "validation"}]):
        with pytest.raises(SimulationError, match="holdout"):
            check_calibration_access(records, 2000, "frozen")
