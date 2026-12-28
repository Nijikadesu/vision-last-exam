"""Exercise the submitted oracle and verifier in temporary workspaces."""
import itertools
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
N = 74
GOOD = [13, 17, 68, 74]
FAIL = {"valid": False, "score": 0}
ENV = dict(os.environ, VLE_PYTHON=sys.executable, OPENBLAS_NUM_THREADS="1")


def encode(ids):
    return json.dumps({"join": ids}).encode()


def valid(ids, raw=None):
    missed = sorted(set(GOOD) - set(ids))
    spurious = sorted(set(ids) - set(GOOD))
    report = dict(valid=True, score=int(not missed and not spurious),
                  correct=len(GOOD) - len(missed), missed=missed, spurious=spurious)
    return (encode(ids) if raw is None else raw), report


def cases():
    def duplicate(key):
        return ('{"' + key + '":[],"join":' + json.dumps(GOOD) + '}').encode()

    answer = encode(GOOD)
    bad = {
        "missing": None, "empty": b"", "malformed": b"{", "null": b"null",
        "extra": json.dumps({"join": GOOD, "t": 0}).encode(), "object": b"{}",
        "string": b'""', "array": b"[]", "duplicate": duplicate("join"),
        "collision": duplicate(" join "), "nested": b"[" * 2000 + b"]" * 2000,
        "float": encode(list(map(float, GOOD))), "bool": encode([True, *GOOD]),
        "nan": encode([float("nan")]), "infinity": encode([float("inf")]),
        "wrong_type": encode(1), "strings": encode(list(map(str, GOOD))),
        "low": encode([0, *GOOD]), "high": encode([N + 1, *GOOD]),
        "repeat_id": encode([*GOOD, GOOD[0]]),
    }
    controls = {name: (raw, FAIL) for name, raw in bad.items()}
    controls.update(
        all=valid(list(range(1, N + 1))), none=valid([]),
        too_long=(answer.ljust(8193), FAIL), utf8=(b"\xff", FAIL),
        one_missing=valid(GOOD[1:]), one_extra=valid([*GOOD, 1]),
        first_k=valid(list(range(1, len(GOOD) + 1))),
        last_k=valid(list(range(N - len(GOOD) + 1, N + 1))),
        oracle=valid(GOOD), reversed=valid(GOOD[::-1]), limit=valid(GOOD, answer.ljust(8192)),
    )
    controls.update(
        id_75=(encode([75]), FAIL), new_28_only=valid([28]),
        old_answer=valid([13, 17, 28, 68, 74]), missing_68=valid([13, 17, 74]),
        swap_68_for_28=valid([13, 17, 28, 74]), below_limit=valid(GOOD, answer.ljust(8191)),
    )
    orders = {f"order_{i:02}": valid(ids)
              for i, ids in enumerate(itertools.permutations(GOOD), 1)}
    flips = {f"flip_{i:02}": valid(sorted(set(GOOD) ^ {i})) for i in range(1, N + 1)}
    return controls, orders, flips


def run(script, workspace, log):
    env = dict(ENV, VLE_WORKSPACE_DIR=str(workspace), VLE_LOG_DIR=str(log))
    subprocess.run(["bash", TASK / script], cwd=workspace, env=env, check=True, timeout=120)


def main():
    if not __debug__:
        raise SystemExit("Assertions must be enabled.")
    controls, orders, flips = cases()
    suite = {**controls, **orders, **flips}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        oracle = root / "solve"
        shutil.copytree(TASK / "environment/assets", oracle / "assets")
        run("solution/solve.sh", oracle, root / "solve-log")
        replay = (oracle / "answer.json").read_bytes()
        assert json.loads(replay) == {"join": GOOD}
        suite["solve_sh"] = valid(GOOD, replay)

        def grade(name):
            raw, expected = suite[name]
            workspace, log = root / name, root / name / "logs"
            workspace.mkdir()
            if raw is not None:
                (workspace / "answer.json").write_bytes(raw)
            run("tests/test.sh", workspace, log)
            reward = (log / "reward.txt").read_text().strip()
            report = json.loads((log / "report.json").read_text())
            assert not (log / "reward.json").exists(), name
            assert reward == str(expected["score"]), (name, reward, expected)
            assert json.dumps(report, sort_keys=True) == json.dumps(expected, sort_keys=True), (
                name, report, expected)
            return name, int(reward)

        with ThreadPoolExecutor(max_workers=4) as pool:
            scores = dict(pool.map(grade, suite))
        expected = json.loads((HERE / "controls.json").read_text())
        assert {k: scores[k] for k in controls} == expected
        print(f"Passed {len(scores)} cases including {len(controls)} named controls, "
              f"{len(orders)} orderings, {len(flips)} single flips and the oracle output.")


if __name__ == "__main__":
    main()
