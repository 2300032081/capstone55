from pathlib import Path

import pandas as pd

from src.data.ngsim import NgsimAdapter
from src.data.pems import PemsAdapter
from src.data.registry import load_dataset_config
from src.data.split import SplitManifest


FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def fixture_config(tmp_path, dataset_id, fixture_name, *, shuffle=False):
    raw = tmp_path / "raw"
    raw.mkdir()
    rows = pd.read_csv(FIXTURES / fixture_name)
    if shuffle:
        rows = rows.iloc[::-1]
    rows.to_csv(raw / fixture_name, index=False)
    return load_dataset_config(dataset_id).model_copy(
        update={
            "raw_data_path": str(raw),
            "processed_data_path": str(tmp_path / "processed"),
        }
    )


def test_ngsim_holds_out_complete_later_timestamps(tmp_path):
    config = fixture_config(tmp_path, "ngsim_i80", "ngsim_tiny.csv", shuffle=True)
    adapter = NgsimAdapter(config)
    processed = adapter.prepare()

    calibration = adapter.observations()
    validation = adapter.observations(split="validation")
    manifest = SplitManifest.load("ngsim_i80", processed)
    assert calibration["Global_Time"].max() < validation["Global_Time"].min()
    assert set(calibration.index).isdisjoint(validation.index)
    assert len(calibration) + len(validation) == 18
    assert manifest.seed == 42


def test_pems_holds_out_whole_stations_reproducibly(tmp_path):
    config = fixture_config(tmp_path, "pems", "pems_tiny.csv")
    adapter = PemsAdapter(config)
    processed = adapter.prepare()
    manifest = SplitManifest.load("pems", processed)

    station_column = manifest.metadata["location_column"]
    calibration = adapter.observations()
    validation = adapter.observations(split="validation")
    assert set(calibration[station_column]).isdisjoint(validation[station_column])
    assert len(validation[station_column].unique()) == 1
    assert len(calibration) + len(validation) == 12
    assert manifest.seed == 42

    adapter.prepare(force=True)
    repeated = SplitManifest.load("pems", processed)
    assert repeated.validation_ids == manifest.validation_ids
