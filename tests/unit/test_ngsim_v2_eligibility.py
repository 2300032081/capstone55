"""Exercise the timestamp and provenance check with simulator imports disabled."""

import subprocess
import sys


def test_eligibility_runs_without_sumo_bindings(tmp_path):
    source = tmp_path / "window.csv"
    source.write_text(
        "Global_Time,Vehicle_ID,Local_Y,v_Vel,Lane_ID,v_Class\n"
        "900,1,unused,unused,1,2\n"
        "1000,1,unused,unused,1,2\n"
        "1100,1,unused,unused,1,2\n"
        "1200,1,unused,unused,1,2\n",
        encoding="utf-8",
    )
    program = """
import importlib.abc
from pathlib import Path
import sys

class DenySumoBindings(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'traci', 'libsumo'}:
            raise AssertionError(f'Unexpected simulator import: {fullname}')

sys.meta_path.insert(0, DenySumoBindings())
from src.evaluation.ngsim_v2_eligibility import check_window, sha256
source = Path(sys.argv[1])
check_window(source, sha256(source), [('previous', 0, 900)], 1000, 1200)
"""
    result = subprocess.run([sys.executable, "-c", program, str(source)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert "3/3 ticks" in result.stdout
