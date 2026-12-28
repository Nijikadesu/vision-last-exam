"""Reconcile the independent survey and test the verifier as distributed."""

import hashlib
import itertools
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from evaluate import grade

TASK = Path(__file__).resolve().parents[1]


def prompt_only(prompt):
    photos = [
        [int(q) for q in re.findall(r"\d+", v)]
        for v in re.findall(r"^\| [ABC][LR] \| ([0-9, ]+)\|", prompt, re.M)
    ]
    assert len(photos) == 6
    for mask in range(64):
        for rank in [0, 1, -1, 2, -2]:
            selected = [p for j, p in enumerate(photos) if mask >> j & 1]
            parts = [
                p if rank == 0 else p[:rank] if rank > 0 else p[rank:] for p in selected
            ]
            yield tuple(sorted(set(itertools.chain(*parts)) - {15}))
    for n in range(1, 17):
        for a in range(1, 17):
            yield tuple(sorted({(a - 1 + i) % 16 + 1 for i in range(n)} - {15}))


def audit(temp):
    src = TASK / "authoring"
    raw = json.loads((src / "survey.json").read_text())
    truth = raw["peers"]
    gt = json.loads((TASK / "tests" / "gt.json").read_text())["fields"]["peers"]
    assert truth == gt["value"]
    # Recover the component again from the rounded points, without scipy.
    points = {t["id"]: t["mm"] for t in raw["targets"]}
    reached = {15}
    for _ in points:
        reached |= {
            i
            for i, p in points.items()
            if any(
                sum((a - b) ** 2 for a, b in zip(p, points[j])) <= 210**2
                for j in reached
            )
        }
    assert sorted(reached - {15}) == truth
    prompt = (TASK / "instruction.md").read_text()
    guesses = set(prompt_only(prompt))
    ids = list(range(1, 15)) + [16]
    path = temp / "answer.json"
    accepted = []
    tested = 0
    blind_hits = 0
    for n in range(len(ids) + 1):
        for sub in itertools.combinations(ids, n):
            path.write_text(json.dumps({"peers": sub}))
            verdict = grade(path)
            assert verdict["valid"]
            tested += 1
            if verdict["score"]:
                accepted.append(list(sub))
                blind_hits += int(sub in guesses)
    assert accepted == [truth] and blind_hits == 0
    ok = json.dumps(truth)
    bad = [
        None,
        b"",
        b"{",
        b"[]",
        b"{}",
        b"null",
        b"3",
        b"NaN",
        b"\xff",
        ('{"peers":' + ok + ',"peers":' + ok + "}").encode(),
        ('{"peers":' + ok + '," peers ":[]}').encode(),
        ('{"peers":' + ok + ',"extra":1}').encode(),
        ('{"peers ": ' + ok + "}").encode(),
    ]
    for val in [
        "null",
        "false",
        '"1"',
        "{}",
        "1",
        "[NaN]",
        "[Infinity]",
        "[-Infinity]",
        "[true,3,8,9,10,13]",
        '["1",3,8,9,10,13]',
        "[1.0,3,8,9,10,13]",
        "[1,1,3,8,9,10,13]",
        "[15]",
        "[0]",
        "[17]",
        "[[]]",
    ]:
        bad.append(('{"peers":' + val + "}").encode())
    env = dict(
        os.environ,
        VLE_WORKSPACE_DIR=str(temp),
        VLE_LOG_DIR=str(temp),
        VLE_PYTHON=sys.executable,
    )

    def via_shell(value):
        if value is not None:
            path.write_bytes(value)
        else:
            path.unlink(missing_ok=True)
        subprocess.run(["bash", str(TASK / "tests" / "test.sh")], env=env, check=True)
        v = json.loads((temp / "report.json").read_text())
        assert int((temp / "reward.txt").read_text()) == v["score"]
        return v

    for val in bad:
        assert via_shell(val) == {"valid": False, "score": 0}
    assert via_shell(json.dumps({"peers": truth[::-1]}).encode())["score"] == 1
    assert via_shell(b'{"peers":[]}')["score"] == 0
    print(
        json.dumps(
            dict(
                valid_subsets=tested,
                accepted=len(accepted),
                malformed_or_missing=len(bad),
                order_reversed_pass=True,
                prompt_rules=len(guesses),
                prompt_exact=blind_hits,
                public_sha256={
                    str(p.relative_to(TASK / "environment"))
                    if p.name != "instruction.md"
                    else p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in [
                        TASK / "instruction.md",
                        *sorted((TASK / "environment" / "assets").iterdir()),
                    ]
                },
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as t:
        audit(Path(t))
