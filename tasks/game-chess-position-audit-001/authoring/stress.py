"""Stress the visual evidence with fixed, disclosed human annotations.

Run from any directory with Python, NumPy, SciPy and Pillow. Writes JSON on
stdout only. Source labels, GT, blind runs and the grader are never imported.
"""
import copy
import io
import itertools
import json
import math
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageOps, ImageFilter

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
from solve import collect, infer


def measure(folder, notes, err=4, extra=2):
    data = collect(folder, notes, err, extra)
    rankings = sorted((max(v[k] for v in data[1].values()), k) for k in range(1, 65))
    h, i = rankings[:2]
    order = sorted(p for e, p in rankings if e <= h[0] + 1e-6)
    record = dict(best=order, residual=round(h[0], 4),
                  margin=round(i[0]-h[0], 4), second=i[1],
                  phases=data[2])
    if len(order) == 1:
        result, detail = infer(data)
        record["decision"] = result
        record["full_transcriptions"] = math.prod(len(x) * len(y) for x,y in detail["types"].values())
    return record


def distort(im, mode):
    if mode == "blank":
        return Image.new("L", im.size, 115)
    if mode == "gray":
        return ImageOps.grayscale(im)
    if mode == "mild_blur":
        return im.filter(ImageFilter.GaussianBlur(.8))
    if mode.startswith("gamma"):
        power = float(mode.split("_")[1])
        return im.point([round(255 * (x / 255)**power) for x in range(256)] * 3)
    if mode == "jpeg_65":
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=65)
        return Image.open(io.BytesIO(buf.getvalue()))
    raise ValueError(mode)


def run():
    images = root / "environment/assets"
    notes = json.loads((root / "solution/observations.json").read_text())
    ref = measure(images, notes)
    tolerance, removal, sensitivity = {}, {}, {}
    for a,b in itertools.product([0,2,4,6], repeat=2):
        tolerance[f"anchors_{a}_grid_{b}"] = measure(images, notes, a, b)
    for view,record in notes["calibration"].items():
        for n in range(len(record["samples"])):
            variant = copy.deepcopy(notes)
            del variant["calibration"][view]["samples"][n]
            removal[f"{view}_drop_{n}"] = measure(images, variant)
        for dx,dy in itertools.product((-4,4), repeat=2):
            variant = copy.deepcopy(notes)
            x,y = variant["calibration"][view]["turret"]
            variant["calibration"][view]["turret"] = [x+dx,y+dy]
            sensitivity[f"{view}_{dx}_{dy}"] = measure(images, variant)
    for view in notes["calibration"]:
        variant = copy.deepcopy(notes)
        del variant["calibration"][view]
        removal[f"without_{view}_calibration"] = measure(images, variant)
    picture = {}
    for mode in ("gray","mild_blur","jpeg_65","gamma_0.8","gamma_1.25","blank"):
        with tempfile.TemporaryDirectory() as temp:
            for p in images.glob("*.png"):
                with Image.open(p) as im:
                    out = distort(im,mode)
                    out.save(Path(temp) / p.name)
            try:
                picture[mode] = measure(Path(temp), notes)
            except ValueError as e:
                picture[mode] = {"error": str(e)}
    assert "error" in picture["blank"]
    result = {"baseline": ref, "allowance_px": tolerance, "landmark_dropout":removal,
              "crest_shift_px": sensitivity, "pixel_perturbation_fixed_clicks": picture}
    for name,group in list(result.items())[1:]:
        cases = [d for k,d in group.items() if k != "blank"]
        result.setdefault("summary", {})[name] = dict(
            same_unique_decision=sum(d.get("decision")==ref["decision"] for d in cases),
            count=len(cases),
            min_margin=round(min(d["margin"] for d in cases if "margin" in d),4))
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
