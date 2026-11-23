import json
from types import SimpleNamespace

import pandas as pd
import pytest

from src.calibration.ngsim_pilot import DATASET, DURATION, START_MS, _inputs, _read_fcd
from src.common.errors import SimulationError


def test_i80_reads_only_requested_calibration_time_range(tmp_path, monkeypatch):
    cutoff = START_MS + DURATION * 1000 + 100
    path = tmp_path / "split_manifest.json"
    path.write_text(json.dumps({"dataset_id": DATASET, "split_method": "temporal",
                                "metadata": {"time_cutoff": str(cutoff)}}))
    reads = []

    def read_parquet(path, *, columns, filters):
        reads.append(filters)
        data = {column: [1] * (DURATION * 10) for column in columns}
        data["Global_Time"] = range(START_MS, START_MS + DURATION * 1000, 100)
        return pd.DataFrame(data)

    monkeypatch.setattr(pd, "read_parquet", read_parquet)
    (tmp_path / "trajectories.parquet").write_bytes(b"test provenance")
    config = SimpleNamespace(processed_data_path=tmp_path)
    data, audit = _inputs(config, tmp_path)
    assert len(data) == DURATION * 10
    assert audit["partition"] == "calibration"
    assert reads == [[("Global_Time", ">=", START_MS), ("Global_Time", "<", START_MS + DURATION * 1000)]]

    path.write_text(json.dumps({"dataset_id": DATASET, "split_method": "temporal",
                                "metadata": {"time_cutoff": str(START_MS + 100)}}))
    with pytest.raises(SimulationError, match="outside the frozen calibration partition"):
        _inputs(config, tmp_path)
    assert len(reads) == 1


def test_fcd_translates_rightmost_sumo_lane_and_boundaries(tmp_path):
    path = tmp_path / "fcd.xml"
    path.write_text('<fcd-export><timestep time="60.1"><vehicle id="a" lane="downstream_0" pos="10" speed="7"/>'
                    '<vehicle id="b" lane="merge_zone_1" pos="10" speed="8"/>'
                    '<vehicle id="c" lane="merge_zone_0" pos="10" speed="9"/>'
                    '<vehicle id="d" lane="approach_5" pos="10" speed="10"/></timestep></fcd-export>')
    data = _read_fcd(path).set_index("id")
    assert list(data["tick"]) == [601] * 4
    assert data["lane"].to_dict() == {"a": 6, "b": 6, "c": 7, "d": 1}
    assert data["position"].to_dict() == {"a": 215.0, "b": 138.0, "c": 138.0, "d": 10.0}
