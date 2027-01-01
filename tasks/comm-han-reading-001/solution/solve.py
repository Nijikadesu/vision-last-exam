"""Worked transcription of this impression using visible seal-script landmarks.

This is a specimen-specific annotation. The checks establish the layout, not
uniqueness among historical scripts. The human reading still uses paleography.
"""
from pathlib import Path
import json
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi


def red_ink(image):
    """Otsu threshold on R-G separates the cinnabar ink from the paper."""
    rgb = np.asarray(image.convert("RGB"), dtype=np.int32)
    red = rgb[:, :, 0] - rgb[:, :, 1]
    levels, counts = np.unique(red, return_counts=True)
    if len(levels) < 2:
        raise ValueError("No ink contrast")
    left = np.cumsum(counts)[:-1]
    right = red.size - left
    moment = np.cumsum(levels * counts)[:-1]
    delta = moment / left - (red.sum() - moment) / right
    threshold = levels[np.argmax(left * right * delta**2)]
    return red > threshold


def components(mask, diagonal):
    structure = ndi.generate_binary_structure(2, 2 if diagonal else 1)
    labels, _ = ndi.label(mask, structure)
    sizes = np.bincount(labels.ravel())
    objects = ndi.find_objects(labels)
    return labels, [(sizes[i], i, box) for i, box in enumerate(objects, 1)]


def segment(im):
    ink = red_ink(im)
    fg, objects = components(ink, True)
    # Ignore specks and the broken short segment of the outer border.
    major = sorted([o for o in objects if o[0] > .05 * ink.sum()], reverse=True)
    if len(major) != 2:
        raise ValueError("Expected connected outer strokes and an isolated lower form")
    _, frame, (oy, ox) = major[0]
    _, inner, (iy, ix) = major[1]
    if not (ox.start < ix.start < ix.stop < ox.stop and
            (oy.start + oy.stop) / 2 < (iy.start + iy.stop) / 2 < oy.stop):
        raise ValueError("Expected the small element below the center")

    # Seal-script 口 has rising ends above a horizontal and one enclosed space.
    unit = fg == inner
    holes = ndi.binary_fill_holes(unit) & ~unit
    _, pockets = components(holes, False)
    mouth = [box for area, _, box in pockets if area > .05 * unit.sum()]
    if len(mouth) != 1:
        raise ValueError("Expected exactly one large hole in the inner element")
    hy, hx = mouth[0]
    arm_y = (iy.start + hy.start) // 2
    if (hy.start - iy.start < .25 * (iy.stop - iy.start)
            or not unit[arm_y, ix.start:hx.start + 12].any()
            or not unit[arm_y, hx.stop - 12:ix.stop].any()
            or unit[arm_y, (hx.start + hx.stop)//2]):
        raise ValueError("Missing upward arms of the seal-script mouth")

    # The two long outside strokes continue below the same horizontal.
    # Look between the mouth and the border on both sides at two heights.
    rails = []
    for y in (arm_y, hy.start + (hy.stop - hy.start)//2):
        xs = np.flatnonzero(fg[y] == frame)
        left = xs[xs < ix.start]
        right = xs[xs >= ix.stop]
        if not left.size or not right.size:
            raise ValueError("Missing a side of the hanging frame")
        rails.append((int(left[-1]), int(right[0])))
    if max(abs(x - y) for x, y in zip(*rails)) > .16 * (ox.stop - ox.start):
        raise ValueError("Expected two approximately vertical sides")

    # Find the negative space above the horizontal on the central axis.
    bg, gaps = components(~ink, False)
    cx = (ix.start + ix.stop)//2
    caps = [(n, i, y, x) for n, i, (y, x) in gaps
            if oy.start < y.start < y.stop < iy.start and
            x.start < cx < x.stop and x.stop - x.start > ix.stop - ix.start
            and n > .01 * ink.sum()]
    if len(caps) != 1:
        raise ValueError("Expected one upper space over the crossbar")
    _, i, _, mx = caps[0]
    width = mx.stop - mx.start
    cuts = [mx.start + int(f * width) for f in (.1, .5, .9)]
    extents = [np.flatnonzero(bg[:, x] == i) for x in cuts]
    roof = [int(ys[0]) for ys in extents]
    floor = [int(ys[-1]) for ys in extents]
    if (min(roof[0], roof[-1]) - roof[1] < .12 * width
            or max(floor) - min(floor) > .09 * width):
        raise ValueError("Expected a pitched roof and an almost level base")
    bar_y = max(floor) + 4
    if not np.all(fg[bar_y, cuts[0]:cuts[-1]] == frame):
        raise ValueError("The middle stroke should be continuous")
    return ("亼", "𠔼"), "口"


def main(root):
    with Image.open(root / "image.png") as im:
        outlines, shared = segment(im)
    # Read along the converging strokes first, then along the hanging frame.
    # In seal writing 亼 with 口 gives 合, and 𠔼 with 口 gives 同.
    readings = {("亼", "口"): "合", ("𠔼", "口"): "同"}
    result = "".join(readings[component, shared] for component in outlines)
    (root / "answer.json").write_text(json.dumps(result, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
