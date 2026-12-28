"""Offline reference for the four public chess photos.

The manual input file records positions of visible features in image space.
The ambiguous light rook has only two turret locations, no base or cell label.
Estimate its base using independent same-height landmarks. No inventory lookup.
"""
import json
import sys
from itertools import product
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.optimize import linprog


def grid(gray, hint):
    """Re-estimate the phase of each 50-pixel lattice from internal edges."""
    phase = []
    for ax, start in ((1, hint[0]), (0, hint[1])):
        v = np.abs(np.diff(gray, axis=ax)).mean(axis=1-ax)
        candidates = [(v[i:i+400:50].sum(), i+1) for i in range(start-6, start+7)]
        val, x = max(candidates)
        if val <= 8 * np.median(v):
            raise ValueError("No usable board lattice")
        phase.append(x)
    return phase


def addresses(corner, offset):
    for i, j in product(range(8), repeat=2):
        file, rank = {"h8": (7-j, 7-i), "h1": (7-i, j), "a8": (i, 7-j)}[corner]
        yield 8*rank+file+1, (offset[0]+50*i, offset[1]+50*j)


def fit(samples, turret, cell, anchor_error=4, grid_error=2):
    """Minimize common pixel disagreement in the rectified board plane.

    With a single camera center and equal heights, H = scale * B + t.
    First three bases are clicked landmarks within anchor_error. The unassigned
    turret's base is free anywhere in the candidate square plus grid_error.
    Bound each image coordinate independently. Scales in the two views differ.
    """
    constraints, rhs = [], []
    c = [cell[0]+25, cell[1]+25, *turret]
    for i, pair in enumerate([*samples, c]):
        delta = anchor_error if i < len(samples) else 25 + grid_error
        for ax in range(2):
            for sign in (-1, 1):
                # sign * (s * base + t - top) <= error + s * delta
                row = [sign*pair[ax]-delta, 0, 0, -1]
                row[ax+1] = sign
                constraints.append(row)
                rhs.append(sign*pair[ax+2])
    result = linprog([0, 0, 0, 1], A_ub=constraints, b_ub=rhs,
                     bounds=[(1, None), (None, None), (None, None), (0, None)],
                     method="highs")
    if not result.success:
        raise ValueError("Could not fit projection")
    return float(result.fun)


def collect(folder, notes, anchor_error=4, grid_error=2):
    readings, cost, phases = {}, {}, {}
    for k, landmarks in notes["observations"].items():
        im = np.asarray(Image.open(folder/(k+".png")).convert("L"), float)
        x, y, corner = notes["frames"][k]
        phases[k] = grid(im, (x, y))
        cells = dict(addresses(corner, phases[k]))
        observations = {}
        for u, v, variants in landmarks:
            p, = [a for a, (ix, iy) in cells.items()
                  if ix <= u < ix+50 and iy <= v < iy+50]
            if p in observations:
                raise ValueError("Two base readings in one square")
            observations[p] = set(variants)
        readings[k] = observations
        if k not in notes["calibration"]:
            continue
        spec = notes["calibration"][k]
        tx, ty = spec["turret"]
        if np.ptp(im[ty-15:ty+16, tx-15:tx+16]) < 20:
            raise ValueError("Inadequate contrast at the measured crest")
        cost[k] = {a: fit(spec["samples"], spec["turret"], pos, anchor_error, grid_error)
                   for a, pos in cells.items()}
    return readings, cost, phases


def infer(data):
    readings, cost, phases = data
    ranked = sorted((max(v[p] for v in cost.values()), p) for p in range(1, 65))
    if ranked[1][0] <= ranked[0][0] + 1e-6:
        raise ValueError("Ambiguous projection")
    rook = ranked[0][1]
    solution, variants = [], {}
    for p in range(1, 65):
        types = []
        for scene in ("a", "b"):
            views = [v[p] for k, v in readings.items() if k.startswith(scene) and p in v]
            if scene == "a" and p == rook:
                views.append({"R"})
            possibles = set.intersection(*views) if views else {"."}
            if not possibles:
                raise ValueError("Inconsistent readings at address %d" % p)
            types.append(sorted(possibles))
        decisions = {a == b and a != "." for a, b in product(*types)}
        if len(decisions) != 1:
            raise ValueError("Underdetermined comparison at address %d" % p)
        if True in decisions:
            solution.append(p)
        variants[p] = types
    return {"keep": solution}, dict(phases=phases, projection=cost, ranking=ranked, types=variants)


if __name__ == "__main__":
    workspace = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/workspace")
    notes = json.loads(Path(__file__).with_name("observations.json").read_text())
    answer, diagnostics = infer(collect(workspace/"assets", notes))
    if "--report" in sys.argv:
        print(json.dumps(diagnostics, indent=2))
    else:
        (workspace/"answer.json").write_text(json.dumps(answer)+"\n")
