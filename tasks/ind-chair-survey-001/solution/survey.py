"""Solve using the six survey photos, marker sheet and stated calibration."""

import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.distance import cdist
from scipy.spatial.transform import Rotation

cv.setNumThreads(2)


def xyz(xy, d, cal):
    f, u, v, baseline = cal
    a = np.array(xy, float) - [u, v]
    return np.c_[a, np.full(len(a), f)] * (baseline / np.array(d))[:, None]


def uv(p, cal):
    return p[:, :2] * cal[0] / p[:, 2:] + cal[1:3]


def move(p, T):
    return p @ T[:3, :3].T + T[:3, 3]


def stereo(a, b, n=224, block=5):
    s = cv.StereoSGBM_create(
        minDisparity=0,
        numDisparities=n,
        blockSize=block,
        P1=8 * block**2,
        P2=32 * block**2,
        disp12MaxDiff=2,
        preFilterCap=63,
        uniquenessRatio=6,
        speckleWindowSize=24,
        speckleRange=2,
        mode=cv.STEREO_SGBM_MODE_SGBM_3WAY,
    )
    # Padding avoids an artificial left blind strip of width n.
    return (
        s.compute(
            cv.copyMakeBorder(a, 0, 0, n, 0, cv.BORDER_REPLICATE),
            cv.copyMakeBorder(b, 0, 0, n, 0, cv.BORDER_REPLICATE),
        )[:, n:]
        / 16.0
    )


def features(a, d, cal):
    det = cv.SIFT_create(nfeatures=7500, contrastThreshold=0.015)
    key, desc = det.detectAndCompute(a, None)
    xy = np.array([x.pt for x in key])
    x, y = np.rint(xy).astype(int).T
    pad = np.pad(d, 4, mode="edge")
    vals = np.lib.stride_tricks.sliding_window_view(pad, (9, 9))[y, x]
    disp = np.median(vals, axis=(1, 2))
    stable = np.mean(abs(vals - disp[:, None, None]) < 1.7, axis=(1, 2)) > 0.8
    valid = stable & (disp > 0)
    return xy[valid], xyz(xy[valid], disp[valid], cal), desc[valid]


def align(A, B, c1, c2, ratio=0.82):
    """Initialize by PnP, then minimize reprojection errors in both stations."""
    good = cv.BFMatcher().knnMatch(A[2], B[2], k=2)
    i, j = np.array(
        [(m.queryIdx, m.trainIdx) for m, n in good if m.distance < ratio * n.distance]
    ).T
    X, Y = A[1][i], B[1][j]
    x, y = A[0][i], B[0][j]
    f, u, v, _ = c2
    K = np.array([[f, 0, u], [0, f, v], [0, 0, 1.0]])
    cv.setRNGSeed(48)
    ok, r, t, ix = cv.solvePnPRansac(
        X,
        y,
        K,
        None,
        iterationsCount=5000,
        reprojectionError=10,
        flags=cv.SOLVEPNP_EPNP,
    )
    assert ok

    def matrix(z):
        T = np.eye(4)
        T[:3, :3] = Rotation.from_rotvec(z[:3]).as_matrix()
        T[:3, 3] = z[3:]
        return T

    def err(z):
        T = matrix(z)
        return np.c_[
            uv(move(X, T), c2) - y, uv(move(Y, np.linalg.inv(T)), c1) - x
        ].ravel()

    z = np.r_[r.ravel(), t.ravel()]
    for width in (8, 3, 1.8):
        z = least_squares(err, z, loss="cauchy", f_scale=width).x
    residual = np.linalg.norm(err(z).reshape(-1, 4), axis=1)
    return matrix(z), dict(
        total=len(i),
        support=int((residual < 8).sum()),
        median=float(np.median(residual[residual < 8])),
    )


def planesweep(q, i, j, images, D, C, T, keep=None):
    """Score candidate depths along a marked ray using all available views."""
    # Coarse working range in millimetres, with 3 mm depth increments.
    z = np.arange(550.0, 2301.0, 3.0)
    x = np.tile(q, (len(z), 1))
    ps = xyz(x, C[i][0] * C[i][3] / z, C[i]) + [C[i][3] * j, 0, 0]
    scores = np.zeros_like(z)
    stats = []
    offs = np.array([(dx, dy) for dx in [-4, 0, 4] for dy in [-4, 0, 4]])
    ref = images[i, j][q[1] + offs[:, 1], q[0] + offs[:, 0]].astype(float)
    for k, h in images:
        if keep is not None and k not in keep:
            continue
        p = move(ps, np.linalg.inv(T[k]) @ T[i]) - [C[k][3] * h, 0, 0]
        xy = uv(p, C[k])
        proj = np.rint(xy).astype(int)
        good = np.all((xy >= 5) & (xy < np.array(images[k, h].shape[::-1]) - 5), axis=1)
        x, y = (proj[good, None, :] + offs[None, :, :]).transpose(2, 0, 1)
        d = D[k, h][y, x]
        dg = d - (C[k][0] * C[k][3] / p[good, 2:3])
        c = images[k, h][y, x].astype(float)
        cd = np.median(abs(c - ref), axis=1)
        weight = np.exp(-(cd**2) / (2 * 36**2))
        support = np.mean(np.exp(-0.5 * (dg / 1.35) ** 2) * (d > 0), axis=1)
        behind = np.mean((dg < -3.5) & (d > 0), axis=1)
        # A foreground return can simply occlude the site. A farther surface
        # contradicts an unobstructed ray only if pose and stereo both agree.
        vote = (0.35 + 0.65 * weight) * support - 0.37 * behind
        scores[good] += vote
        trace = np.zeros_like(z)
        trace[good] = vote
        stats.append(trace)
    winner = scores.argmax()
    alt = np.abs(z - z[winner]) > 55
    return (
        float(z[winner]),
        float(scores[winner]),
        float(scores[alt].max()),
        np.array(stats)[:, winner],
    )


# Calibration and ID order copied literally from the public tables.
# Harbor supplies the prompt to the agent separately from its working directory.
def read_public(directory):
    C = {
        1: [1758.23, 947.17, 552.44, 78.28],
        2: [1758.23, 977.42, 552.15, 88.39],
        3: [1758.23, 955.43, 552.26, 56.46],
    }
    order = {
        "AL": [6, 15],
        "AR": [12, 16, 2],
        "BL": [5, 7, 3],
        "BR": [13, 10, 14],
        "CL": [8, 1, 9],
        "CR": [4, 11],
    }
    images = {}
    spots = {}
    guide = cv.imread(str(directory / "assets/sites.png"))
    for i, letter in enumerate("ABC", 1):
        for j, h in enumerate("LR"):
            name = letter + h
            images[i, j] = cv.imread(str(directory / "assets" / (name + ".png")), 0)
            ids = order[name]
            panel = guide[1080 * j : 1080 * (j + 1), 960 * (i - 1) : 960 * i]
            mag = np.uint8((panel == [255, 0, 255]).all(2))
            n, _, _, xy = cv.connectedComponentsWithStats(mag)
            assert len(ids) == n - 1
            for m, q in zip(ids, sorted(xy[1:], key=lambda v: v[1])):
                spots[m] = (i, j, np.rint(q).astype(int))
    return C, images, dict(sorted(spots.items())), 15, 210


def component(points, seed, radius):
    ids = list(points)
    spans = cdist(np.array(list(points.values())), np.array(list(points.values())))
    seen = {seed}
    while True:
        add = {ids[j] for i, j in zip(*np.where(spans <= radius)) if ids[i] in seen}
        if not add - seen:
            break
        seen.update(add)
    return sorted(seen - {seed})


def measure(data, block=5, n=224, ratio=0.82):
    C, images, spots, seed, radius = data
    D = {}
    F = {}
    for i in C:
        a, b = images[i, 0], images[i, 1]
        D[i, 0] = stereo(a, b, n, block)
        D[i, 1] = stereo(b[:, ::-1], a[:, ::-1], n, block)[:, ::-1]
        F[i] = features(a, D[i, 0], C[i])
    T = {2: np.eye(4)}
    stats = {}
    for i in [1, 3]:
        T[i], stats[i] = align(F[i], F[2], C[i], C[2], ratio=ratio)
    return D, T, stats


def locate(data, D, T, keep=None):
    C, images, spots, seed, radius = data
    points = {}
    details = []
    for m, (i, j, q) in spots.items():
        z, v, v2, per = planesweep(q, i, j, images, D, C, T, keep)
        disp = C[i][0] * C[i][3] / z
        p = move(xyz(q[None], np.array([disp]), C[i]) + [C[i][3] * j, 0, 0], T[i])[0]
        points[m] = p
        details.append(
            dict(
                site=m,
                photo="ABC"[i - 1] + "LR"[j],
                pixel=q.tolist(),
                depth_mm=z,
                mm=p.tolist(),
                d=float(D[i, j][q[1], q[0]]),
                support=v,
                alternative=v2,
                contributions=per.tolist(),
            )
        )
    return points, details, component(points, seed, radius)


if __name__ == "__main__":
    data = read_public(Path(sys.argv[1]))
    D, T, stats = measure(data)
    points, sites, peers = locate(data, D, T)
    report = dict(
        alignment=stats,
        transforms={i: t.tolist() for i, t in T.items()},
        votes=["AL", "AR", "BL", "BR", "CL", "CR"],
        sites=sites,
    )
    ans = {"peers": peers}
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(json.dumps(ans) + "\n")
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(ans))
