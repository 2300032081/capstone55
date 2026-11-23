import json

import pytest
import yaml

from src.experiments import pipeline


def plan_file(tmp_path, stages):
    path = tmp_path / "plan.yaml"
    path.write_text(yaml.safe_dump({
        "dataset": "sumo_example", "budget": {"max_seconds": 1000, "max_storage_mb": 2000},
        "retry": {"attempts": 2, "backoff_seconds": 0}, "stages": [*stages, {"name": "report"}],
    }), encoding="utf-8")
    return path


def telemetry(root):
    return [json.loads(line) for line in (root / "events.jsonl").read_text().splitlines()]


def test_interrupted_stage_resumes_reusing_verified_predecessor(tmp_path, monkeypatch):
    path = plan_file(tmp_path, [{"name": "validate"}, {"name": "prepare", "needs": ["validate"]}])
    root = tmp_path / "run"
    calls = []

    def validate(*_):
        calls.append("validate")
        return {"data": {"value": 1}}

    def prepare(*_):
        calls.append("prepare")
        if calls.count("prepare") == 1:
            raise KeyboardInterrupt
        return {"data": {"value": 2}}

    monkeypatch.setitem(pipeline.STAGES, "validate", validate)
    monkeypatch.setitem(pipeline.STAGES, "prepare", prepare)
    first = pipeline.run_pipeline("sumo_example", path, workspace=root)
    assert first["status"] == "INTERRUPTED"
    second = pipeline.run_pipeline("sumo_example", path, workspace=root, resume=True)
    assert second["status"] == "COMPLETE"
    assert calls == ["validate", "prepare", "prepare"]
    assert first["run_id"] == second["run_id"]
    assert first["stages"]["prepare"]["work"] == second["stages"]["prepare"]["work"]


def test_corruption_and_changed_configuration_invalidate_cache(tmp_path):
    path = plan_file(tmp_path, [{"name": "validate"}, {"name": "prepare", "needs": ["validate"]}])
    root = tmp_path / "run"
    interrupted = pipeline.run_pipeline("sumo_example", path, workspace=root, fault="corrupt_output")
    assert interrupted["status"] == "INTERRUPTED"
    resumed = pipeline.run_pipeline("sumo_example", path, workspace=root, resume=True, fault="corrupt_output")
    assert resumed["status"] == "COMPLETE"
    assert resumed["stages"]["prepare"]["result"] != interrupted["stages"]["prepare"]["result"]
    log = telemetry(root)
    assert any(e["event"] == "stage_invalidated" and e["stage"] == "prepare" for e in log)
    assert any(e["event"] == "stage_reused" and e["stage"] == "validate" for e in log)
    settings = yaml.safe_load(path.read_text())
    settings["budget"]["max_seconds"] += 1
    path.write_text(yaml.safe_dump(settings), encoding="utf-8")
    changed = pipeline.run_pipeline("sumo_example", path, workspace=root, resume=True)
    assert changed["stages"]["validate"]["cache_key"] != resumed["stages"]["validate"]["cache_key"]


def test_blocked_runner_allows_only_configured_independent_stage(tmp_path, monkeypatch):
    path = plan_file(tmp_path, [{"name": "validate"}, {"name": "prepare", "run_if_blocked": True},
                                {"name": "validate_assets"}])
    monkeypatch.setitem(pipeline.STAGES, "validate", lambda *_: {"status": "BLOCKED", "data": {"reason": "blocked"}})
    result = pipeline.run_pipeline("sumo_example", path, workspace=tmp_path / "run")
    assert result["status"] == "BLOCKED"
    assert result["stages"]["prepare"]["status"] == "COMPLETE"
    assert result["stages"]["validate_assets"]["status"] == "BLOCKED"
    assert "Independent" in result["stages"]["validate_assets"]["reason"]
