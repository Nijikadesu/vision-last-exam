"""Verify the RGB derivatives, reconstruct the survey from raw measured disparities.

Usage: python3 -B rebuild.py /path/to/parent-of-curule1 > survey.json
Download the public disparity files outside the trial. No solver imports.
"""

import json
import sys
from hashlib import sha256
from itertools import combinations
from pathlib import Path

import numpy as np
from PIL import Image
from registration import apply, cloud, pointplane, unproject
from scipy.sparse.csgraph import connected_components
from scipy.spatial.distance import cdist
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
ASSETS = TASK / "environment" / "assets"


def read_cal(folder):
    lines = (folder / "calib.txt").read_text().splitlines()
    assert lines[0][5:] == lines[1][5:] and lines[2] == "doffs=0"
    matrix = np.array(
        [list(map(float, row.split())) for row in lines[0][6:-1].split(";")]
    )
    return np.array(
        [matrix[0, 0], matrix[0, 2], matrix[1, 2], float(lines[3].split("=")[1])]
    )


def pfm(path):
    with path.open("rb") as f:
        assert f.readline().strip() == b"Pf"
        w, h = map(int, f.readline().split())
        assert float(f.readline()) < 0
        return np.fromfile(f, "<f4").reshape(h, w)[::-1].copy()


def inputs(base):
    for rec in json.loads((HERE / "source.json").read_text())["files"]:
        b = (base / rec["path"]).read_bytes()
        assert len(b) == rec["length"] and sha256(b).hexdigest() == rec["sha256"]
    prompt = (TASK / "instruction.md").read_text().splitlines()
    table = {
        r.split("|")[1].strip(): r.split("|")[2:-1]
        for r in prompt
        if r.startswith("| ")
    }
    guide = np.array(Image.open(ASSETS / "sites.png"))
    D, C, marks = {}, {}, {}
    for k, station in enumerate("ABC"):
        folder = base / f"curule{k + 1}"
        C[k] = read_cal(folder)
        np.testing.assert_allclose(
            C[k], list(map(float, table[station])), atol=1e-7, rtol=0
        )
        for j, eye in enumerate("LR"):
            tag = station + eye
            orig = np.array(Image.open(folder / f"im{j}.png").convert("RGB"))
            assert np.array_equal(orig, np.asarray(Image.open(ASSETS / f"{tag}.png")))
            D[k, j] = pfm(folder / f"disp{j}.pfm")
            panel = guide[1080 * j : 1080 * (j + 1), 960 * k : 960 * (k + 1)]
            dots = np.argwhere((panel == [255, 0, 255]).all(2))
            ids = list(map(int, table[tag][0].split(",")))
            # Use independent row clusters for the non-overlapping dot bands.
            clusters = np.split(dots, np.flatnonzero(np.diff(dots[:, 0]) > 1) + 1)
            assert len(clusters) == len(ids)
            for idx, group in zip(ids, clusters):
                assert len(group) == 49
                y, x = np.mean(group, axis=0)
                assert x.is_integer() and y.is_integer()
                marks[idx] = (k, j, int(x), int(y))
    assert sorted(marks) == list(range(1, 17))
    return C, D, marks


def poses(C, D, step, phase, perturb=0, reverse=False):
    # Rounded starts from an exploratory coarse alignment. The refinement uses
    # only structured-light point clouds, before any target is backprojected.
    initial = {1: np.eye(4)}
    for k, angles, shift in [
        (0, [0, -15, -5], [480, 26, -65]),
        (2, [1, 18, 9], [-523, -30, 129]),
    ]:
        sign = perturb * (1 - k)
        t = np.eye(4)
        t[:3, :3] = Rotation.from_euler(
            "xyz", angles + np.array([0.42, -0.55, 0.32]) * sign, degrees=True
        ).as_matrix()
        t[:3, 3] = shift + np.array([10, -7, 9]) * sign
        initial[k] = t
    scans = {}
    for k in C:
        p = cloud(D[k, 0], C[k], step, phase)
        scans[k] = p[(p[:, 2] < 1820) & (p[:, 2] > 600)]
    T = {1: np.eye(4)}
    for k in [0, 2]:
        if reverse:
            matrix, _ = pointplane(scans[1], scans[k], np.linalg.inv(initial[k]))
            T[k] = np.linalg.inv(matrix)
        else:
            T[k], _ = pointplane(scans[k], scans[1], initial[k])
    return T


def survey(C, D, marks, T):
    points = []
    meta = []
    for i in sorted(marks):
        k, j, x, y = marks[i]
        a, b = np.mgrid[y - 7 : y + 8, x - 7 : x + 8]
        disp = D[k, j][a, b].ravel()
        assert np.all(np.isfinite(disp)) and disp.min() > 0
        cam = unproject(np.c_[b.ravel(), a.ravel()], disp, C[k]) + [j * C[k][3], 0, 0]
        cloud_mm = apply(cam, T[k])
        points.append(cloud_mm)
        other_x = round(x + float(disp[112]) * (2 * j - 1))
        other = D[k, 1 - j][y, other_x]
        gap = (
            cam[112, 2] - C[k][0] * C[k][3] / float(other)
            if np.isfinite(other)
            else None
        )
        meta.append(
            dict(
                id=i,
                photo="ABC"[k] + "LR"[j],
                px=[x, y],
                mm=cloud_mm[112].round(4).tolist(),
                opposite_foreground_gap_mm=None
                if gap is None
                else round(float(gap), 2),
            )
        )
    xyz = np.array(points)[:, 112]
    spans = cdist(xyz, xyz)
    graph = spans <= 210
    n, labels = connected_components(graph, directed=False)
    peers = [i + 1 for i in range(16) if i != 14 and labels[i] == labels[14]]
    upper, lower = [], []
    for i, j in combinations(range(16), 2):
        ds = cdist(points[i], points[j])
        assert ((ds <= 210) == graph[i, j]).all(), (i + 1, j + 1)
        if graph[i, j]:
            upper.append(float(ds.max()))
        else:
            lower.append(float(ds.min()))
    stats = dict(
        max_link_mm=round(float(spans[graph].max()), 3),
        min_nonlink_mm=round(float(spans[~graph].min()), 3),
        max_link_7px_mm=round(max(upper), 3),
        min_nonlink_7px_mm=round(min(lower), 3),
    )
    return dict(
        peers=peers,
        components=int(n),
        targets=meta,
        limits=stats,
        links=[
            [int(i + 1), int(j + 1), round(float(spans[i, j]), 3)]
            for i, j in zip(*np.where(np.triu(graph, 1)))
        ],
    ), spans


def main(base):
    C, D, marks = inputs(base)
    reference, dist = survey(C, D, marks, poses(C, D, 4, 0))
    reference["variants"] = {}
    for name, settings in [
        ("reverse", (5, 2, 0, True)),
        ("plus", (5, 1, 1, False)),
        ("minus", (5, 3, -1, False)),
    ]:
        s, d = survey(C, D, marks, poses(C, D, *settings))
        assert np.array_equal(d <= 210, dist <= 210)
        reference["variants"][name] = dict(
            max_pair_change_mm=round(float(np.max(abs(d - dist))), 4), **s["limits"]
        )
    print(json.dumps(reference, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
