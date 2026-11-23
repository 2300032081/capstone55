import pandas as pd
import pytest

from src.common.errors import SimulationError
from src.evaluation.ngsim_transfer import entry_conditions, read_window


def test_entry_conditions_exclude_interior_and_log_sparse_lane_blocks():
    observed = pd.DataFrame(
        [{"position": 20, "lane": lane, "tick": tick, "speed": 5 + lane}
         for lane in range(1, 7) for tick in range(20)]
        + [{"position": 350, "lane": 1, "tick": 0, "speed": 50}] * 30
    )
    conditions, sparse = entry_conditions(observed, .5, duration=120)
    assert conditions[1] == [6, 6]
    assert conditions[6] == [11, 11]
    assert sparse == [[lane, 1] for lane in range(1, 7)]


def test_screen_cannot_read_heldout_rows(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Loaded Parquet after rejecting the requested partition")

    monkeypatch.setattr(pd, "read_parquet", forbidden)
    with pytest.raises(SimulationError, match="crosses the frozen cutoff"):
        read_window(tmp_path / "source.parquet", 0, 2, 1000, tmp_path)
    with pytest.raises(SimulationError, match="written revision closure"):
        read_window(tmp_path / "source.parquet", 1000, 2, 1000, tmp_path, validation=True)
