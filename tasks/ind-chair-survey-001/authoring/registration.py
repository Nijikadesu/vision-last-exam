"""Pinhole projection and robust rigid alignment, no data loaded at import."""

import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation


def unproject(xy, d, cal):
    f, cx, cy, b = cal
    p = (np.array(xy, float) - [cx, cy]) / f
    return (
        np.concatenate([p, np.ones((*p.shape[:-1], 1))], axis=-1)
        * (f * b / np.asarray(d))[..., None]
    )


def apply(X, T):
    return np.asarray(X) @ T[:3, :3].T + T[:3, 3]


def cloud(disparity, cal, k=5, phase=0):
    rows, cols = np.where(np.isfinite(disparity) & (disparity > 0))
    ok = ((rows - phase) % k == 0) & ((cols - phase) % k == 0)
    rows, cols = rows[ok], cols[ok]
    return unproject(np.c_[cols, rows], disparity[rows, cols], cal)


def pointplane(a, b, T, k=18):
    tree = cKDTree(b)
    n = np.zeros_like(b)
    for start in range(0, len(b), 5000):
        x = b[start : start + 5000]
        nb = b[tree.query(x, k=k)[1]]
        nb -= nb.mean(1, keepdims=True)
        n[start : start + 5000] = np.linalg.eigh(nb.transpose(0, 2, 1) @ nb)[1][:, :, 0]
    for cutoff, width in [(35, 9), (18, 5), (10, 3), (7, 1.8), (5, 1.0)]:
        for _ in range(14):
            y = apply(a, T)
            e, ix = tree.query(y, distance_upper_bound=cutoff)
            take = np.isfinite(e)
            x = y[take]
            ix = ix[take]
            normal = n[ix]
            tgt = b[ix]
            rhs = ((tgt - x) * normal).sum(1)
            M = np.c_[np.cross(x, normal), normal]
            w = 1 / np.sqrt(1 + (rhs / width) ** 2)
            q = np.linalg.lstsq(w[:, None] * M, w * rhs, rcond=None)[0]
            dt = np.eye(4)
            dt[:3, :3] = Rotation.from_rotvec(q[:3]).as_matrix()
            dt[:3, 3] = q[3:]
            T = dt @ T
            if np.linalg.norm(q[3:]) < 0.003:
                break
    return T, dict(
        used=len(rhs), fraction=len(rhs) / len(a), median=float(np.median(np.abs(rhs)))
    )
