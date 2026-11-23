"""Download a freeway site from the official USDOT NGSIM trajectories."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime, timezone
import gzip
from hashlib import file_digest
import io
import json
from pathlib import Path
import shutil
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = "https://data.transportation.gov/resource/8ect-6jqj"
SOURCE = "https://data.transportation.gov/Automobiles/Next-Generation-Simulation-NGSIM-Vehicle-Trajector/8ect-6jqj"
FIELDS = (
    "Vehicle_ID", "Frame_ID", "Total_Frames", "Global_Time", "Local_X", "Local_Y",
    "Global_X", "Global_Y", "v_Length", "v_Width", "v_Class", "v_Vel", "v_Acc",
    "Lane_ID", "Preceding", "Following", "Space_Headway", "Time_Headway", "Location",
)
SITES = {"ngsim_i80": "i-80", "ngsim_us101": "us-101"}
WINDOW_MS = 60000
LIMIT = 150000


def fetch(extension, query):
    url = f"{BASE}.{extension}?{urlencode(query)}"
    for attempt in range(4):
        try:
            with urlopen(Request(url, headers={"Accept-Encoding": "gzip"}), timeout=75) as response:
                payload = response.read()
                if response.headers.get("Content-Encoding") == "gzip":
                    return gzip.decompress(payload)
                return payload
        except OSError:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def read_window(begin, end, location="i-80"):
    raw = fetch("csv", {"$select": ",".join(name.lower() for name in FIELDS),
                        "$where": f"location='{location}' AND global_time >= {begin} AND global_time < {end}",
                        "$order": "global_time,vehicle_id,frame_id,:id", "$limit": LIMIT})
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig")))
    if next(reader) != [name.lower() for name in FIELDS]:
        raise ValueError("Unexpected official trajectory header")
    rows = list(reader)
    if len(rows) == LIMIT:
        midpoint = (begin + end) // 2
        if midpoint == begin:
            raise ValueError("One timestamp window exceeds the download limit")
        return read_window(begin, midpoint, location) + read_window(midpoint, end, location)
    if any(len(row) != len(FIELDS) or row[-1] != location or not begin <= int(row[3]) < end for row in rows):
        raise ValueError("Unexpected location, timestamp, or column count in official trajectory response")
    return rows


def download(output, workers, dataset="ngsim_i80"):
    location = SITES[dataset]
    selection = f"location='{location}'"
    output.mkdir(parents=True, exist_ok=True)
    destination = output / f"{dataset}_usdot.csv"
    provenance = output / f"{dataset}_source.json"
    if destination.exists() and provenance.is_file():
        previous = json.loads(provenance.read_bytes())
        with destination.open("rb") as stream:
            if file_digest(stream, "sha256").hexdigest() == previous["sha256"]:
                print(f"Verified saved source: {previous['rows']:,} rows at {destination}")
                return
        raise ValueError(f"Saved trajectory file does not match its source record: {destination}")
    if destination.exists():
        raise ValueError(f"Existing raw trajectories lack source provenance: {destination}")

    metadata, = json.loads(fetch("json", {"$select": "count(*) as rows,min(global_time) as first,max(global_time) as last",
                                          "$where": selection}))
    expected, begin, end = (int(metadata[key]) for key in ("rows", "first", "last"))
    end += 1
    cache = output / ".download" / f"{begin}-{end}-{expected}"
    cache.mkdir(parents=True, exist_ok=True)

    def download_window(start):
        path = cache / f"{start}.part"
        if not path.is_file():
            rows = read_window(start, min(start + WINDOW_MS, end), location)
            temporary = path.with_suffix(".tmp")
            with temporary.open("w", encoding="utf-8", newline="") as stream:
                csv.writer(stream, lineterminator="\n").writerows(rows)
            temporary.replace(path)
            print(f"{start}: {len(rows):,} rows", flush=True)
        return path

    with ThreadPoolExecutor(max_workers=workers) as executor:
        parts = list(executor.map(download_window, range(begin, end, WINDOW_MS)))
    total = 0
    temporary = destination.with_suffix(".tmp")
    with temporary.open("wb") as combined:
        combined.write((",".join(FIELDS) + "\n").encode("utf-8"))
        for path in parts:
            with path.open("rb") as stream:
                total += sum(chunk.count(b"\n") for chunk in iter(lambda: stream.read(1024 * 1024), b""))
                stream.seek(0)
                shutil.copyfileobj(stream, combined)
    if total != expected:
        raise ValueError(f"Expected {expected:,} rows from the portal, downloaded {total:,}")
    with temporary.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    temporary.replace(destination)
    record = {"dataset": dataset, "source": SOURCE, "endpoint": BASE, "selection": selection,
              "rows": total, "first_global_time_ms": begin, "last_global_time_ms": end - 1,
              "downloaded_at": datetime.now(timezone.utc).isoformat(), "sha256": digest}
    provenance.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {total:,} {location} rows: {destination}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", choices=SITES, default="ngsim_i80")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--workers", type=int, default=5)
    args = parser.parse_args()
    download(args.output or Path("datasets") / args.dataset / "raw", args.workers, args.dataset)
