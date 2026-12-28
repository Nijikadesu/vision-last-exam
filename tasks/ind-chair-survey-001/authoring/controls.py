"""Compare ordinary depth lookups to multi-view ray checks and re-score controls."""

import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial.distance import cdist

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
import survey as visual
from rebuild import inputs, poses
from registration import apply, unproject

DIR = Path(__file__).resolve().parent
TASK = DIR.parent


def sample(d, x, y, op):
    if op == "raw":
        return d[y, x]
    r = 80 if op == "nearest" else op
    p = d[y - r : y + r + 1, x - r : x + r + 1]
    a, b = np.where(p > 0)
    if len(a) == 0:
        return -1
    if op == "nearest":
        ix = np.argmin((a - r) ** 2 + (b - r) ** 2)
        return p[a[ix], b[ix]]
    return np.median(p[p > 0])


def local(data, disp, transforms):
    C, _, marks, seed, radius = data
    found = {}
    for op in ["raw", "nearest", 5, 11, 20, 40, 80]:
        points = {}
        for m, (k, j, q) in marks.items():
            d = sample(disp[k, j], *q, op)
            if d <= 0:
                # A missing depth cannot provide a link.
                points[m] = np.array([m * 1e6, 0, 0])
            else:
                p = unproject(q, float(d), C[k]) + [C[k][3] * j, 0, 0]
                points[m] = apply(p, transforms[k])
        found[str(op)] = visual.component(points, seed, radius)
    return found


def probes(base):
    cal, measured, marks = inputs(base)
    ref = poses(cal, measured, 4, 0)
    privileged = {k + 1: t for k, t in ref.items()}
    data = visual.read_public(TASK / "environment")
    key = json.loads((DIR / "survey.json").read_text())
    labels = key["peers"]
    points = np.array([p["mm"] for p in key["targets"]])
    # Retrospective sensitivity check. Substitute two intermediate CL depth
    # hypotheses at site 1, holding the other 15 measured positions fixed.
    competing = {}
    k, j, x, y = marks[1]
    f, cx, cy, b = cal[k]
    for z in [1016, 1338]:
        proposal = points.copy()
        cam = np.array([(x - cx) * z / f + j * b, (y - cy) * z / f, z])
        proposal[0] = apply(cam, ref[k])
        competing[z] = visual.component(dict(enumerate(proposal, 1)), 15, 210)
    cases = []
    short = []
    omit = {}
    edits = {}
    for block, n, ratio in [
        (5, 224, 0.82),
        (3, 224, 0.82),
        (7, 224, 0.82),
        (9, 224, 0.82),
        (5, 256, 0.76),
        (5, 192, 0.85),
    ]:
        D, T, _ = visual.measure(data, block, n, ratio)
        coords, _, result = visual.locate(data, D, T)
        xyz = np.array([coords[i] for i in sorted(coords)])
        diff = (cdist(xyz, xyz) <= 210) != (cdist(points, points) <= 210)
        cases.append(
            dict(
                block=block,
                disparities=n,
                ratio=ratio,
                peers=result,
                wrong_links=int(np.triu(diff, 1).sum()),
                max_point_error_mm=round(
                    float(np.linalg.norm(xyz - points, axis=1).max()), 3
                ),
            )
        )
        short.extend(local(data, D, privileged).values())
        if len(cases) == 1:
            short.extend(local(data, D, T).values())
            for k in (1, 2, 3):
                omit["ABC"[k - 1]] = visual.locate(data, D, T, keep={1, 2, 3} - {k})[2]
            # Move the guide coordinate only. Keep all image evidence, row order,
            # camera poses and the other 15 queries unchanged.
            for m, x in [(1, 392), (8, 524)]:
                k, j, _, y = marks[m]
                q = np.array([x, y])
                xyz2 = points.copy()
                p = unproject(q, measured[k, j][y, x], cal[k]) + [j * cal[k][3], 0, 0]
                xyz2[m - 1] = apply(p, ref[k])
                other = dict(data[2])
                other[m] = (k + 1, j, q)
                alt = (*data[:2], other, *data[3:])
                edits[m] = dict(
                    photo="CL",
                    new_pixel=q.tolist(),
                    survey=visual.component(dict(enumerate(xyz2, 1)), 15, 210),
                    rgb=visual.locate(alt, D, T)[2],
                )
    return dict(
        rgb=cases,
        local_total=len(short),
        first_raw_lookup=short[0],
        local_best_symmetric_difference=min(len(set(a) ^ set(labels)) for a in short),
        local_exact=sum(a == labels for a in short),
        omit_station_votes=omit,
        single_site_1_depth_mm=competing,
        changed_sites=edits,
    )


if __name__ == "__main__":
    print(json.dumps(probes(Path(sys.argv[1])), indent=2))
