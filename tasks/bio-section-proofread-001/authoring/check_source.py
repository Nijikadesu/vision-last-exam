"""Offline source replay. Pass the original snemi.zip as the only argument."""
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
from PIL import Image
from scipy import ndimage as nd

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "environment/assets"
# Omit the low-contrast left return from the survey only. Keep its voxels.
EXCLUDED_XY = (132, 295)


def load(zf, name):
    with Image.open(io.BytesIO(zf.read(name))) as image:
        planes = []
        for i in range(31):
            image.seek(i)
            planes.append(np.asarray(image).copy())
        return np.stack(planes)


def survey(plane):
    for label, box in enumerate(nd.find_objects(plane), 1):
        if box is None:
            continue
        cc = nd.label(plane[box] == label, np.ones((3, 3)))[0]
        for i, roi in enumerate(nd.find_objects(cc), 1):
            part = cc[roi] == i
            if part.sum() < 425:
                continue
            d = nd.distance_transform_edt(np.pad(part, 1))[1:-1, 1:-1]
            y, x = np.unravel_index(d.argmax(), d.shape)
            if d[y, x] < 10:
                continue
            x = int(x + box[1].start + roi[1].start - 384)
            y = int(y + box[0].start + roi[0].start - 384)
            if min(x, y, 639 - x, 639 - y) >= 28:
                yield (x, y)


def verify(path):
    with path.open("rb") as stream:
        assert hashlib.file_digest(stream, "md5").hexdigest() == "3d25a7025f66698f33c7850ace885939"
    with ZipFile(path) as zf:
        raw = load(zf, "image/train-input.tif")
        labels = load(zf, "seg/train-labels.tif")
    crop = np.s_[:, 384:, 384:]
    for j, image in enumerate(raw[crop], 1):
        png = Image.open(ASSETS / f"section{j:02}.png")
        assert not png.info and np.array_equal(image, np.asarray(png))
    with (ASSETS / "sites.csv").open() as f:
        sites = list(csv.DictReader(f))
    assert [int(p["id"]) for p in sites] == list(range(1, 75))
    points = [(int(p["x"]), int(p["y"])) for p in sites]
    candidates = list(survey(labels[11]))
    assert len(candidates) == len(set(candidates)) == 75
    candidates.remove(EXCLUDED_XY)
    assert sorted(candidates) == sorted(points)
    assert points[27] == (600, 161)  # Former site 75 fills the vacated ID.
    meta = json.loads((ROOT / "tests/gt.json").read_text())
    assert [list(p) for p in points] == meta["xy"] and meta["section"] == 12
    x, y = meta["seed_xy"]
    volume = labels[crop]
    identity = volume[0, y, x]
    assert identity == meta["instance"] != 0
    mask = volume == identity
    assert mask.sum() == (labels == identity).sum()
    seed = nd.label(mask[0])[0]
    assert np.array_equal(seed == seed[y, x], np.asarray(Image.open(ASSETS / "seed.png")) > 0)
    with np.load(ROOT / "tests/tissue.npz", allow_pickle=False) as packed:
        assert np.array_equal(np.packbits(mask, axis=2), packed["occupancy"])
        assert np.array_equal(volume[11], packed["survey"])
    assert np.array_equal(np.asarray(Image.open(ROOT / "solution/review.png")) > 0, mask[11])
    route = json.loads(Path(__file__).with_name("paths.json").read_text())
    assert sorted(map(int, route["paths"])) == route["full"]
    assert [i for i, (u, v) in enumerate(points, 1) if mask[11, v, u]] == route["full"]
    for erosion in range(7):
        use = mask if not erosion else np.stack([nd.distance_transform_edt(m) > erosion for m in mask])
        cc = nd.label(use)[0]
        origin = cc[0, y, x]
        assert origin > 0
        ids = [i for i, (u, v) in enumerate(points, 1) if cc[11, v, u] == origin]
        expected = route["full"] if erosion <= 5 else [13, 17, 74]
        assert ids == expected
        print("Interior radius >", erosion, "pixels:", ids)
    planar = [nd.label(m)[0] for m in mask]
    for key, record in route["paths"].items():
        regions = []
        witness = record["witness"]
        assert record["z"] == [p["z"] for p in witness]
        steps = np.diff(record["z"])
        assert len(steps) == len(record["adjacent_xy_area"])
        assert np.count_nonzero(np.diff(steps)) == record["direction_changes"]
        for point in witness:
            comp = planar[point["z"] - 1]
            idx = comp[point["y"], point["x"]]
            region = comp == idx
            assert idx and region.sum() == point["area"]
            regions.append(region)
        for j, overlap in enumerate(record["adjacent_xy_area"]):
            assert abs(record["z"][j] - record["z"][j + 1]) == 1
            assert (regions[j] & regions[j + 1]).sum() == overlap > 0
        for site, region in ((route["main"], regions[0]), (int(key), regions[-1])):
            u, v = points[site - 1]
            assert region[v, u]
    print("Verified 31 raw crops, seed, 74 survey sites, archived masks, paths and seven erosion settings.")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
