"""Regression tests against the distributed grader and actual entry point."""
import importlib.util
import json
import math
import os
import subprocess
import sys
import tempfile
from itertools import permutations
from pathlib import Path

root = Path(__file__).resolve().parent.parent
tests = root / "tests"
source = json.loads((Path(__file__).with_name("origin.json")).read_text())
goal = json.loads((tests / "gt.json").read_text())["fields"]["keep"]["value"]
spec = importlib.util.spec_from_file_location("board_qa", tests / "evaluate.py")
grader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(grader)


def cells(k):
    def parse(fen):
        rows = fen.split()[0].split("/")[::-1]
        return "".join("." * int(x) if x.isdigit() else x for x in "".join(rows))
    a = parse(source["records"][k+"1"]["fen"])
    assert len(a) == 64 and a == parse(source["records"][k+"2"]["fen"])
    return a


def run():
    a, b = cells("a"), cells("b")
    same_side = [i+1 for i, (x,y) in enumerate(zip(a,b))
                 if "." not in (x,y) and x.isupper() == y.isupper()]
    agreed = [j for j in same_side if a[j-1] == b[j-1]]
    assert agreed == goal
    wrong = [None, b"", b"\xff", b"{", b"[]", b"null", b"1", b"{}", b"x"*8193,
             b'{"keep":null}', b'{"keep":[]," keep":[]}', b'{"keep":[null]}',
             b'{"keep":[NaN]}', b'{"keep":[Infinity]}', b'{"keep":[-Infinity]}',
             b'{"keep":{}}', b'{"keep":[1.0]}', b'{"keep":[true]}', b'{"keep":"1"}']
    exact = json.dumps(goal)
    for k in ("keep", " keep", "keep ", "\\u006beep", "extra"):
        wrong.append(('{"keep":'+exact+',"'+k+'":'+exact+'}').encode())
    for value in [False, True, "1", 0, 65, -1, float(goal[0]), None, {}, goal[1]]:
        wrong.append(json.dumps({"keep":[value]+goal[1:]}).encode())
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        answer = d / "answer.json"
        logs = d / "logs"
        env = dict(os.environ, VLE_PYTHON=sys.executable, VLE_WORKSPACE_DIR=tmp, VLE_LOG_DIR=str(logs))

        def check_shell(content, score):
            if answer.exists():
                answer.unlink()
            if content is not None:
                answer.write_bytes(content)
            subprocess.run(["bash", str(tests/"test.sh")], env=env, check=True)
            assert (logs/"reward.txt").read_text().strip() == str(score)
            assert json.loads((logs/"report.json").read_text())["score"] == score

        for raw in wrong:
            check_shell(raw, 0)
        check_shell(json.dumps({"keep":list(reversed(goal))}).encode(), 1)

        def grade(seq):
            answer.write_text(json.dumps({"keep":seq}))
            return grader.grade(answer)["score"]

        subsets = 1 << len(same_side)
        wins = 0
        for mask in range(subsets):
            pick = [p for i,p in enumerate(same_side) if mask & (1 << i)]
            score = grade(pick)
            assert score == int(pick == goal)
            wins += score
        assert wins == 1
        for perm in permutations(goal):
            assert grade(perm) == 1
        for sq in range(1,65):
            assert grade(goal+[sq]) == 0
            for i in range(len(goal)):
                assert grade(goal[:i]+[sq]+goal[i+1:]) == (sq==goal[i])
        # Fabricate a nonvisual submission without any access to the media.
        priors = {"empty":[], "all":list(range(1,65)),
                  "both_starting_armies":list(range(1,17))+list(range(49,65)),
                  "home_pawn_ranks":list(range(9,17))+list(range(49,57)),
                  "four_corners":[1,8,57,64]}
        text_scores = {k:grade(g) for k,g in priors.items()}
        assert not any(text_scores.values())
        return dict(rejected_via_test_sh=len(wrong), accepted_reversed=True,
                    subset_tests=subsets, winners=wins, permutations=math.factorial(len(goal)),
                    appended=64, replacements=64*len(goal), nonvisual=text_scores,
                    answer_space_given_cardinality=math.comb(64,len(goal)),
                    answer_space_even_given_same_side_and_cardinality=math.comb(len(same_side),len(goal)))


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
