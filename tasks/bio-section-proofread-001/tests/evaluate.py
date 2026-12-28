"""Score one complete edit. Cross-check the dense trace and the original survey."""
import json
import os
from pathlib import Path
import stat
import sys

import numpy as np
from scipy import ndimage

HERE = Path(__file__).resolve().parent
LIMIT = 8192
SITE_COUNT = 74


def reference():
    meta = json.loads((HERE / "gt.json").read_text())
    x, y = np.array(meta["xy"]).T
    sx, sy = meta["seed_xy"]
    z = meta["section"] - 1
    with np.load(HERE / "tissue.npz", allow_pickle=False) as ref:
        mask = np.unpackbits(ref["occupancy"], axis=2, count=meta["shape"][2])
        survey = ref["survey"]
    if list(mask.shape) != meta["shape"] or mask.shape[1:] != survey.shape:
        raise RuntimeError("Damaged reference volume")
    labels, _ = ndimage.label(mask, ndimage.generate_binary_structure(3, 1))
    seed = labels[0, sy, sx]
    path = labels[z, y, x] == seed
    archive = survey[y, x] == meta["instance"]
    if not seed or len(x) != SITE_COUNT or not path.any() or not np.array_equal(archive, path):
        raise RuntimeError("Disagreement between source IDs and seed connectivity")
    return set((np.flatnonzero(path) + 1).tolist())


def object_once(pairs):
    if len({key.strip() for key, _ in pairs}) != len(pairs):
        raise ValueError("Duplicate key")
    return dict(pairs)


def submitted(path):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("Expected a regular file")
        raw = stream.read(LIMIT + 1)
    if not 0 < len(raw) <= LIMIT:
        raise ValueError("Invalid length")
    doc = json.loads(raw.decode("utf-8"), object_pairs_hook=object_once)
    if type(doc) is not dict or set(doc) != {"join"}:
        raise ValueError("Invalid fields")
    ids = doc["join"]
    if type(ids) is not list or not all(type(x) is int and 1 <= x <= SITE_COUNT for x in ids):
        raise ValueError("Invalid point")
    if len(ids) != len(set(ids)):
        raise ValueError("Repeated point")
    return set(ids)


def grade(path):
    truth = reference()
    try:
        ids = submitted(path)
    except (ValueError, OSError, RecursionError, OverflowError):
        return {"valid": False, "score": 0}
    return {
        "valid": True,
        "score": int(ids == truth),
        "correct": len(ids & truth),
        "missed": sorted(truth - ids),
        "spurious": sorted(ids - truth),
    }


if __name__ == "__main__":
    answer, reward, report = map(Path, sys.argv[1:])
    result = grade(answer)
    report.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    reward.write_text(str(result["score"]) + "\n")
