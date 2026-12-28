"""Rebuild the offline input hashes and rescore each logged answer. Uses only stdlib."""
import ast
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inputs(visual):
    files = {"instruction.md": (ROOT / "instruction.md").read_bytes()}
    if visual:
        assets = ROOT / "environment" / "assets"
        files.update({"assets/" + p.name: p.read_bytes() for p in assets.iterdir()})
        assert len(files) == 5
    else:
        files["assets/withheld.txt"] = b""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name in sorted(files):
            z.writestr(zipfile.ZipInfo(name, (2000, 1, 1, 0, 0, 0)), files[name])
    return {k: sha(data) for k, data in files.items()}, sha(buf.getvalue())


def score(answer):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "answer.json").write_text(json.dumps(answer))
        env = dict(os.environ, VLE_PYTHON=sys.executable, VLE_WORKSPACE_DIR=tmp, VLE_LOG_DIR=tmp)
        subprocess.run(["bash", str(ROOT / "tests/test.sh")], env=env, check=True)
        grade = json.loads((root / "report.json").read_text())
        assert grade["score"] == int((root / "reward.txt").read_text())
        return grade


def check_readings(name, run):
    """Extract the two literal board dictionaries without executing any recorded code."""
    event, = (e for e in run["events"] if "comparison_command" in e)
    cmd = event["comparison_command"]
    assert sha(cmd.encode()) == event["command_sha256"]
    source = cmd.split("<<'PY'\n", 1)[1].split("\nPY\n", 1)[0]
    tables = {}
    for node in ast.parse(source).body:
        if not isinstance(node, ast.Assign) or not isinstance(node.targets[0], ast.Name):
            continue
        label = node.targets[0].id
        if label in {"A", "B"}:
            literal = ast.literal_eval(node.value)
            if name == "first":
                tables[label] = {s: piece for piece, cells in literal.items() for s in cells.split()}
            else:
                tables[label] = {f + r: piece for f, cells in literal.items() for r, piece in cells.split()}
    join = json.loads(Path(__file__).with_name("join.json").read_text())
    diff = {(label, s): (row[i], tables[label].get(s, "."))
            for i, label in enumerate("AB") for s, row in join.items()
            if row[i] != tables[label].get(s, ".")}
    expected = {} if name == "first" else {("A", "e2"): ("N", "R"), ("A", "f1"): ("R", ".")}
    assert diff == expected
    print("Reference to observed:", diff)

    def shared(a):
        return sorted(1 + ord(s[0]) - ord("a") + 8 * (int(s[1]) - 1)
                      for s, piece in a.items() if tables["B"].get(s) == piece)

    assert shared(tables["A"]) == sorted(run["answer"]["keep"])
    if name == "second":
        crop, = (e for e in run["events"] if "crops_command" in e)
        code = crop["crops_command"]
        assert sha(code.encode()) == crop["command_sha256"]
        line, = (s for s in code.splitlines() if s.startswith("sets = "))
        boxes = ast.literal_eval(line.split("=", 1)[1])
        logs = {e["path"] for e in run["events"] if e["kind"] == "show" and e["success"]}
        notes = json.loads((ROOT / "solution/observations.json").read_text())
        for view in ("a1", "a2"):
            x, y = notes["calibration"][view]["turret"]
            assert "assets/" + view + ".png" in logs and view + "g.png" in logs
            for i, (l, t, r, b) in enumerate(boxes[view]):
                assert f"{view}_{i}.png" in logs
                assert not (l <= x < r and t <= y < b)
        for square in ("e2", "f1"):
            edited = dict(tables["A"])
            edited[square] = join[square][0]
            assert score({"keep": shared(edited)})["score"] == int(square == "f1")


def check():
    runs = json.loads(Path(__file__).with_name("blind.json").read_text())
    assert set(runs) == {"first", "second", "text_only"}
    for name, run in runs.items():
        visual = name != "text_only"
        files, packet = inputs(visual)
        assert run["input_sha256"] == files and run["packet_sha256"] == packet
        assert sha((ROOT / "tests/evaluate.py").read_bytes()) == run["evaluator_sha256"]
        assert sha((ROOT / "tests/gt.json").read_bytes()) == run["gt_sha256"]
        assert run["network"] == "none" and not run["mounts"] and run["web_search"] == 0
        images = sum(e["kind"] == "show" and e["success"] for e in run["events"])
        assert bool(images) == visual
        report = score(run["answer"])
        assert report == run["report"]
        if visual:
            check_readings(name, run)
        print(name, "displayed:", images, "score:", report["score"], report.get("details"))


if __name__ == "__main__":
    check()
