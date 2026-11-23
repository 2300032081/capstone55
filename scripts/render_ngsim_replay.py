"""Render the first 20 measured seconds after warm-up from the selected SUMO run."""

import json
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image, ImageDraw, ImageFont


def main():
    pointer = Path("results/ngsim_i80/boundary_calibration/latest_hov.json")
    report = json.loads(Path(json.loads(pointer.read_bytes())["report"]).read_bytes())
    chosen = report["best_by_fit"]
    folder = Path(chosen["output_dir"])
    fcd, = folder.glob("*_fcd.xml")
    lanes = ET.parse(folder / "network.net.xml").findall(".//lane")
    shapes = [[tuple(map(float, pair.split(","))) for pair in lane.attrib["shape"].split()]
              for lane in lanes if lane.get("shape")]

    def screen(x, y):
        return round(35 + x * 1.9), round(110 - y * 5)

    base = Image.new("RGB", (1030, 305), "#f2f5f7")
    pen = ImageDraw.Draw(base)
    title = ImageFont.load_default(size=23)
    body = ImageFont.load_default(size=15)
    pen.text((28, 12), "NGSIM I-80   |   Calibrated SUMO traffic", font=title, fill="#132a38")
    pen.text((28, 47), f"Seed {chosen['seed']}    •    Mean calibration fit {report['average_across_seeds']:.2f}/100",
             font=body, fill="#324e5f")
    for shape in shapes:
        pen.line([screen(x, y) for x, y in shape], width=16, fill="#435460")
    pen.text((28, 270), "Vehicle positions from SUMO trajectory output. Lane spacing enlarged for visibility.",
             font=body, fill="#324e5f")
    frames = []
    for _, step in ET.iterparse(fcd, events=("end",)):
        if step.tag != "timestep":
            continue
        time = float(step.attrib["time"])
        if time >= 80:
            break
        if time >= 60:
            frame = base.copy()
            draw = ImageDraw.Draw(frame)
            draw.text((805, 18), f"Simulation  {time:04.1f} s", font=body, fill="#132a38")
            for car in step.findall("vehicle"):
                x, y = screen(float(car.attrib["x"]), float(car.attrib["y"]))
                truck = "truck" in car.get("type", "")
                draw.rounded_rectangle((x - (14 if truck else 7), y - 3, x, y + 3), radius=2,
                                       fill="#ffbe71" if truck else "#75e2db")
            frames.append(frame)
        step.clear()
    if len(frames) != 200:
        raise RuntimeError(f"Expected 200 measured frames, found {len(frames)} in {fcd}")
    target = Path("reports/ngsim_i80_calibrated_replay.gif")
    frames[0].save(target, save_all=True, append_images=frames[1:], duration=100, loop=0)
    print(f"{len(frames)} frames from {fcd} written to {target}")


if __name__ == "__main__":
    main()
