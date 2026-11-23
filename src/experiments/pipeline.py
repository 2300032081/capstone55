"""Configuration-driven stage planning, checkpointing, and recovery."""

from datetime import datetime, timezone
import json
from pathlib import Path
import shlex
import sys
import time
from uuid import uuid4

import yaml

from src.calibration.engine import study_lock
from src.common.errors import DatasetNotReadyError, Robo28Error, SimulationError
from src.data.registry import clear_cache, load_dataset_config
from src.experiments.matrix import file_hash, verify_prerequisites, write_json
from src.experiments.pipeline_stages import STAGES
from src.simulation.dataset_runner import compute_config_hash
from src.simulation.sumo_env import get_tool_version

FAULTS = ("kill_sumo", "non_convergence", "corrupt_output")
USABLE = {"COMPLETE", "DEGRADED"}


def pipeline_root(dataset):
    return Path(load_dataset_config(dataset).output_base_dir) / "pipeline"


def default_config(dataset):
    return Path("configs/experiments") / f"pipeline_{dataset}.yaml"


def load_plan(dataset, path):
    plan = yaml.safe_load(path.read_bytes())
    if plan["dataset"] != dataset:
        raise SimulationError("Pipeline configuration belongs to a different dataset")
    seen = set()
    required = {"alternatives": {"calibration"}, "av_matrix": {"alternatives"}, "evaluation": {"av_matrix"}}
    for spec in plan["stages"]:
        name = spec["name"]
        needs = set(spec.get("needs", []))
        if name in seen or name not in {*STAGES, "report"} or needs - seen or required.get(name, set()) - needs:
            raise SimulationError(f"Invalid or out-of-order stage or dependencies: {name}")
        seen.add(name)
    if not plan["stages"] or plan["stages"][-1]["name"] != "report":
        raise SimulationError("The final pipeline stage must be report")
    retry = plan["retry"]
    if retry["attempts"] < 1 or retry["backoff_seconds"] < 0:
        raise SimulationError("Invalid pipeline retry policy")
    return plan


def _fingerprints(config, plan_path):
    root = config.get_dataset_root()
    raw = config.get_raw_data_path()
    paths = [config.get_sumo_network_path(), config.get_sumo_routes_path(), config.get_sumo_config_path(),
             root / "data/metadata.json"]
    if config.sumo.additional_file:
        paths.append(root / config.sumo.additional_file)
    if raw:
        paths.extend(list(raw.rglob("*")) if raw.is_dir() else [raw])
    scientific = [
        *Path("docs/00_requirements").glob("*.json"),
        *Path("configs/calibration").glob("*.yaml"),
        *Path("configs/av_scenarios").glob("*.yaml"),
        Path("docs/calibration/alternative_rules.md"),
    ]
    dataset = {str(path): file_hash(path) if path.is_file() else None for path in paths if not path.is_dir()}
    sources = {p.as_posix(): file_hash(p) for p in sorted(Path("src").rglob("*.py"))}
    return {
        "config_hash": file_hash(plan_path),
        "dataset_hash": compute_config_hash({"config": config.model_dump(mode="json"), "inputs": dataset}),
        "code_version": compute_config_hash({"sources": sources, "python": sys.version,
                                             "sumo": get_tool_version("sumo")}),
        "scientific_inputs": {str(p): file_hash(p) for p in scientific if p.is_file()},
    }


def estimate_plan(plan):
    """Estimate attempts from measured SUMO smoke and sensitivity runtime/storage."""
    timings = {}
    storage_mb = 0
    for spec in plan["stages"]:
        opts = spec.get("options", {})
        name = spec["name"]
        if name == "baseline":
            timings[name] = 12
            storage_mb += 60
        elif name == "sensitivity" and opts.get("refresh_if_stale"):
            timings[name] = 27 * 10
            storage_mb += 27 * 60
        elif name in {"calibration", "alternatives"}:
            studies = 1 if name == "calibration" else len(opts["seeds"])
            max_runs = studies * (1 + 2 * opts["budget"])
            timings[name] = max_runs * 12
            storage_mb += max_runs * 60
        elif name == "av_matrix":
            cells = len(opts["seeds"]) * len(opts["approaches"]) * len(opts["penetrations"]) * opts["max_profiles"]
            fraction = opts.get("duration_seconds", 3600) / 3600
            per_run = 5 + (70 if "b" in opts["approaches"] else 12) * fraction
            timings[name] = round(cells * 2 * per_run)
            storage_mb += round(cells * 2 * 60 * fraction)
    return {"estimated_seconds": sum(timings.values()) * plan["retry"]["attempts"],
            "estimated_storage_mb": storage_mb * plan["retry"]["attempts"], "stage_seconds": timings}


def read_state(root):
    return json.loads((root / "state.json").read_bytes())


class PipelineContext:
    def __init__(self, config, root, state, fault, reproduction_command):
        self.config = config
        self.root = root
        self.state = state
        self.fault = fault
        self.reproduction_command = reproduction_command

    def read(self, name):
        return json.loads(Path(self.state["stages"][name]["result"]).read_bytes())

    def log(self, event, **values):
        row = {"time": datetime.now(timezone.utc).isoformat(), "event": event, **values}
        with (self.root / "events.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(row, allow_nan=False) + "\n")

    def pending_fault(self, fault):
        return self.fault == fault and not (self.root / "work" / self.state["run_id"] / f"{fault}.json").exists()

    def fire_fault(self, fault, **values):
        record = self.root / "work" / self.state["run_id"] / f"{fault}.json"
        record.parent.mkdir(parents=True, exist_ok=True)
        write_json(record, values)
        write_json(self.root / f"{fault}.json", values)
        self.log("fault_injected", fault=fault, **values)

    def save(self):
        write_json(self.root / "state.json", self.state)


def _prior_result_valid(record, key):
    if record.get("cache_key") != key or record.get("status") not in USABLE:
        return False
    try:
        return bool(record["output_hashes"]) and all(file_hash(path) == digest
                                                   for path, digest in record["output_hashes"].items())
    except OSError:
        return False


def _run_stage(context, spec, fingerprints, retry, resume):
    name = spec["name"]
    stages = context.state["stages"]
    deps = spec.get("needs", [])
    inputs = {**fingerprints, "stage": spec, "upstream": {
        dep: {"status": stages[dep]["status"], "hashes": stages[dep].get("output_hashes", {})} for dep in deps
    }}
    key = compute_config_hash(inputs)
    record = stages.get(name, {})
    if resume and _prior_result_valid(record, key):
        context.log("stage_reused", stage=name, cache_key=key)
        return
    if record:
        context.log("stage_invalidated", stage=name, reason="input, output, or checkpoint changed", cache_key=key)
    previous = record
    work = (Path(previous["work"]) if (previous.get("status") == "RUNNING"
                                      and previous.get("cache_key") == key and "work" in previous)
            else context.root / "work" / context.state["run_id"] / name / uuid4().hex[:12])
    attempts = previous.get("attempts", []) if str(work) == previous.get("work") else []
    record = stages[name] = {"status": "RUNNING", "cache_key": key, "input_hashes": inputs,
                             "attempts": attempts, "work": str(work)}
    context.log("stage_started", stage=name, cache_key=key)
    context.save()
    if any(stages[dep]["status"] not in USABLE for dep in deps):
        return _finish_stage(context, name, record, "BLOCKED", {"reason": "Upstream stage unavailable"})
    if (not spec.get("run_if_blocked") and any(
        row["status"] in {"BLOCKED", "FAILED"} for stage, row in stages.items()
        if stage != name and stage in context.state["seen"]
    )):
        return _finish_stage(context, name, record, "BLOCKED", {"reason": "Independent continuation not configured"})
    work.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    for attempt in range(len(attempts) + 1, retry["attempts"] + 1):
        try:
            result = STAGES[name](context, spec.get("options", {}), work)
            data, status = result["data"], result.get("status", "COMPLETE")
            artifact = work / "result.json"
            write_json(artifact, data)
            outputs = {str(path): file_hash(path) for path in [artifact, *result.get("artifacts", [])]
                       if Path(path).is_file()}
            record.update(result=str(artifact), output_hashes=outputs)
            _finish_stage(context, name, record, status, data, started)
            if name == "prepare" and context.pending_fault("corrupt_output"):
                context.fire_fault("corrupt_output", stage=name, path=str(artifact))
                artifact.write_text("injected corruption\n", encoding="utf-8")
                raise KeyboardInterrupt
            return
        except DatasetNotReadyError as error:
            return _finish_stage(context, name, record, "BLOCKED", {"reason": str(error)}, started)
        except (Robo28Error, OSError, ValueError, KeyError) as error:
            record["attempts"].append({"attempt": attempt, "error": str(error)})
            context.log("stage_attempt_failed", stage=name, attempt=attempt, error=str(error))
            context.save()
            crash = isinstance(error, SimulationError) and name in {"baseline", "av_matrix"}
            if not crash or attempt == retry["attempts"]:
                return _finish_stage(context, name, record, "FAILED", {"reason": str(error)}, started)
            time.sleep(retry["backoff_seconds"] * 2 ** (attempt - 1))
    return _finish_stage(context, name, record, "FAILED", {"reason": "Retry budget exhausted"}, started)


def _finish_stage(context, name, record, status, data, started=None):
    record.update(status=status, elapsed_seconds=time.monotonic() - started if started else 0)
    reason = data.get("reason") or data.get("degraded_reason")
    if reason:
        record["reason"] = reason
    if status == "BLOCKED" and isinstance(data.get("findings"), list):
        record["findings"] = data["findings"]
    context.log("stage_finished", stage=name, status=status, elapsed_seconds=record["elapsed_seconds"], reason=reason)
    context.save()


def _publish(context):
    state = context.state
    rows = {key: value for key, value in state["stages"].items() if key in state["seen"]}
    statuses = {row["status"] for row in rows.values()}
    final = next((value for value in ("FAILED", "BLOCKED", "DEGRADED") if value in statuses), "COMPLETE")
    report = {"dataset": state["dataset"], "is_synthetic": state["is_synthetic"], "status": final,
              "run_id": state["run_id"],
              "stages": {name: {k: row[k] for k in ("status", "result", "reason", "findings", "attempts") if k in row}
                         for name, row in rows.items()},
              "manifest_chain": sorted({path for row in rows.values() for path in row.get("output_hashes", {})
                                        if Path(path).name == "manifest.json"})}
    output = context.root / "report.json"
    write_json(output, report)
    state["stages"]["report"] = {"status": final, "result": str(output),
                                "input_hashes": {name: row.get("output_hashes", {}) for name, row in rows.items()},
                                "output_hashes": {str(output): file_hash(output)}}
    state["status"] = final
    context.log("pipeline_finished", status=final, report=str(output))
    context.save()
    return state


def run_pipeline(dataset, config_file=None, *, resume=False, dry_run=False, confirm=False, fault=None,
                 workspace=None):
    verify_prerequisites()
    clear_cache()
    config = load_dataset_config(dataset)
    path = Path(config_file) if config_file else default_config(dataset)
    plan = load_plan(dataset, path)
    estimate = estimate_plan(plan)
    print(f"{dataset}: {[spec['name'] for spec in plan['stages']]}")
    print(f"Estimated seconds including retries: {estimate['estimated_seconds']}. "
          f"Estimated storage: {estimate['estimated_storage_mb']} MB.")
    if dry_run:
        return {"status": "DRY_RUN", "estimate": estimate}
    limits = plan["budget"]
    if not confirm and (estimate["estimated_seconds"] > limits["max_seconds"]
                        or estimate["estimated_storage_mb"] > limits["max_storage_mb"]):
        raise SimulationError("Pipeline estimate exceeds configured budget. Pass --confirm.")
    root = Path(workspace) if workspace is not None else pipeline_root(dataset)
    if fault and workspace is None:
        root = root / "faults" / fault
    root.mkdir(parents=True, exist_ok=True)
    with study_lock(root / "pipeline.lock"):
        if resume and (root / "state.json").is_file():
            state = read_state(root)
            if state["dataset"] != dataset:
                raise SimulationError("Checkpoint belongs to a different dataset")
        else:
            state = {"dataset": dataset, "is_synthetic": config.is_synthetic,
                     "run_id": uuid4().hex[:16], "stages": {}}
        state.update(status="RUNNING", seen=[], estimate=estimate)
        cmd = f"python run_experiment.py --dataset {dataset} --config {shlex.quote(str(path))} --resume"
        context = PipelineContext(config, root, state, fault, cmd)
        inputs = _fingerprints(config, path)
        context.log("pipeline_started", resume=resume, estimate=estimate, run_id=state["run_id"])
        context.save()
        try:
            for spec in plan["stages"][:-1]:
                state["seen"].append(spec["name"])
                _run_stage(context, spec, inputs, plan["retry"], resume)
        except KeyboardInterrupt:
            state["status"] = "INTERRUPTED"
            context.log("pipeline_interrupted", stage=state["seen"][-1])
            context.save()
            return state
        return _publish(context)
