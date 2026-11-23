import json
from pathlib import Path

import pytest
import yaml

from src.experiments.pipeline import run_pipeline
from src.simulation.sumo_env import get_tool_version

pytestmark = pytest.mark.skipif(get_tool_version("sumo") is None, reason="SUMO unavailable")


def test_synthetic_fast_pipeline(tmp_path):
    original = Path("configs/experiments/pipeline_sumo_example.yaml")
    data = yaml.safe_load(original.read_bytes())
    for stage in data["stages"]:
        if stage["name"] == "baseline":
            stage["options"]["duration_seconds"] = 320
        if stage["name"] == "alternatives":
            stage["options"]["seeds"] = [903]
        if stage["name"] == "av_matrix":
            stage["options"].update(duration_seconds=320, max_profiles=1, seeds=[1], penetrations=[0, 100])
    plan = tmp_path / "fast.yaml"
    plan.write_text(yaml.safe_dump(data), encoding="utf-8")
    workspace = tmp_path / "pipeline"
    state = run_pipeline("sumo_example", plan, workspace=workspace)
    assert state["status"] == "COMPLETE"
    assert all(row["status"] == "COMPLETE" for row in state["stages"].values())
    assert len(json.loads((workspace / "report.json").read_bytes())["manifest_chain"]) >= 7
    resume = run_pipeline("sumo_example", plan, workspace=workspace, resume=True)
    assert all(resume["stages"][name].get("output_hashes") == row.get("output_hashes")
               for name, row in state["stages"].items())


@pytest.mark.parametrize("fault", ["kill_sumo", "non_convergence"])
def test_real_recovery_hooks(fault, tmp_path):
    config = "configs/experiments/pipeline_recovery_sumo_example.yaml"
    state = run_pipeline("sumo_example", config, workspace=tmp_path, fault=fault)
    event = json.loads((tmp_path / f"{fault}.json").read_bytes())
    if fault == "kill_sumo":
        assert event["pid"] > 0 and state["status"] == "COMPLETE"
        failures = state["stages"]["baseline"]["attempts"]
        assert len(failures) == 1 and "Injected SUMO crash" in failures[0]["error"]
    else:
        assert event["stage"] == "calibration"
        assert state["status"] == "DEGRADED"
        assert state["stages"]["calibration"]["reason"] == "Injected optimizer non-convergence"
