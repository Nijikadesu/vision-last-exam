"""Measure minimum depth reversals and one-sided reachability on the archived partition."""
from collections import defaultdict, deque
import json
from pathlib import Path

import numpy as np
from scipy import ndimage as nd

HERE = Path(__file__).resolve().parent
TESTS = HERE.parent / "tests"


def minimum_turns(graph, start, lo, hi):
    # A vertex is one 4-connected profile. Only depth edges can change direction.
    pending = deque([(start, 0)])
    cost = {(start, 0): 0}
    while pending:
        v, before = pending.popleft()
        for w in graph[v]:
            if not lo <= w[0] <= hi:
                continue
            step = w[0] - v[0]
            turn = int(before != 0 and before != step)
            new = cost[v, before] + turn
            if new < cost.get((w, step), float("inf")):
                cost[w, step] = new
                if turn:
                    pending.append((w, step))
                else:
                    pending.appendleft((w, step))
    best = {}
    for (v, _), n in cost.items():
        best[v] = min(n, best.get(v, n))
    return best


def main():
    meta = json.loads((TESTS / "gt.json").read_text())
    reference = json.loads((HERE / "paths.json").read_text())
    with np.load(TESTS / "tissue.npz", allow_pickle=False) as packed:
        mask = np.unpackbits(packed["occupancy"], axis=2, count=meta["shape"][2])
    planes = [nd.label(m)[0] for m in mask]
    graph = defaultdict(set)
    for z, (a, b) in enumerate(zip(planes, planes[1:])):
        both = (a != 0) & (b != 0)
        for i, j in set(zip(a[both], b[both])):
            graph[z, i].add((z + 1, j))
            graph[z + 1, j].add((z, i))
    z = meta["section"] - 1
    sites = {k: (z, planes[z][y, x]) for k, (x, y) in enumerate(meta["xy"], 1)}
    x, y = meta["seed_xy"]
    seed = (0, planes[0][y, x])
    pivot = sites[reference["main"]]
    assert seed[1] and pivot[1]
    for name, start, lo, hi in [
        ("from_earlier", pivot, 0, z), ("from_later", pivot, z, len(planes) - 1),
        ("full", seed, 0, len(planes) - 1),
    ]:
        best = minimum_turns(graph, start, lo, hi)
        turns = {k: best[v] for k, v in sites.items() if v in best}
        assert sorted(turns) == reference[name]
        print(name, turns)
    assert turns == {13: 1, 17: 1, 68: 2, 74: 0}
    # Each restriction starts at the main profile on the survey section.
    for field, bounds in [
        ("deleting_first", [(n, n, len(planes) - 1) for n in range(1, z + 1)]),
        ("limiting_last", [(n, 0, n - 1) for n in range(z + 1, len(planes) + 1)]),
    ]:
        reachable = {}
        for n, lo, hi in bounds:
            best = minimum_turns(graph, pivot, lo, hi)
            reachable[str(n)] = sorted(k for k, v in sites.items() if v in best)
        assert reachable == reference[field], field
        print(field, len(reachable), "depth limits verified")


if __name__ == "__main__":
    main()
