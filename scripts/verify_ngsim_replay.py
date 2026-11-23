"""Verify an I-80 replay against the saved calibration run."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from statistics import mean
from xml.etree import ElementTree as ET

from PIL import Image, ImageChops


def trips(folder):
    path, = folder.glob("*_tripinfo.xml")
    return {r.attrib["id"]: r.attrib for r in ET.parse(path).getroot().findall("tripinfo")}


def trajectory_digest(folder):
    path, = folder.glob("*_fcd.xml")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for line in stream:
            if line.lstrip().startswith(b"<timestep "):
                digest.update(line)
                break
        else:
            raise ValueError(f"Missing timesteps in {path}")
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def verify(replay):
    calibration = Path("results/ngsim_i80/boundary_calibration")
    pointer = json.loads((calibration / "latest_hov.json").read_bytes())
    report = json.loads(Path(pointer["report"]).read_bytes())
    selected = report["best_by_fit"]
    archived = Path(selected["output_dir"])
    source = Path("datasets/ngsim_i80/raw")
    provenance = json.loads((source / "ngsim_i80_source.json").read_bytes())
    with (source / "ngsim_i80_usdot.csv").open("rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    fit = mean(row["fit_score"] for row in [selected, *report["confirmations"]])
    original, reproduced = trips(archived), trips(replay)
    with (replay / "inspector.csv").open(newline="") as stream:
        times = [float(row["time_s"]) for row in csv.DictReader(stream)]
    with Image.open("reports/ngsim_i80_calibrated_replay.gif") as animation:
        frames = animation.n_frames
        region = (25, 90, 1000, 255)
        first = animation.convert("RGB").crop(region)
        animation.seek(100)
        moving = ImageChops.difference(first, animation.convert("RGB").crop(region)).getbbox() is not None
    checks = {
        "original_ngsim_source": checksum == provenance["sha256"] and not report["is_synthetic"],
        "confirmed_fit": fit == report["average_across_seeds"] and fit >= report["fit_cutoff"],
        "every_trip_attribute_matches": bool(original) and original == reproduced,
        "all_trajectory_timesteps_match": trajectory_digest(archived) == trajectory_digest(replay),
        "complete_telemetry": len(times) == 9600 and all(t == i / 10 for i, t in enumerate(times, 1)),
        "animation_has_motion": frames == 200 and moving,
    }
    result = {"scope": "Functional reproduction of calibrated NGSIM I-80 demonstration",
              "status": "PASS" if all(checks.values()) else "FAIL", "checks": checks,
              "mean_fit": fit, "trip_count": len(reproduced), "telemetry_samples": len(times),
              "animation_frames": frames, "source_sha256": checksum, "replay": str(replay)}
    Path("reports/ngsim_i80_demo_verification.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result))
    return all(checks.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay", type=Path)
    raise SystemExit(0 if verify(parser.parse_args().replay) else 1)
