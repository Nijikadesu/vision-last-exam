"""Verify packet identities and replay recorded answer bytes through the task grader."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def packet(instruction, image):
    files = {"instruction.md": instruction}
    if image is not None:
        files["image.png"] = image
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        for name, data in sorted(files.items()):
            archive.writestr(zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0)), data)
    return digest(buf.getvalue())


def replay(row):
    raw = json.dumps(row["answer"], ensure_ascii=False).encode("utf-8")
    if row["final_lf"]:
        raw += b"\n"
    assert digest(raw) == row["answer_sha256"]
    with tempfile.TemporaryDirectory() as tmp:
        workspace = Path(tmp)
        (workspace / "answer.json").write_bytes(raw)
        log = workspace / "logs"
        env = dict(os.environ, VLE_WORKSPACE_DIR=tmp, VLE_LOG_DIR=str(log), VLE_PYTHON=sys.executable)
        subprocess.run(["bash", str(ROOT / "tests/test.sh")], env=env, capture_output=True, check=True)
        score = int((log / "reward.txt").read_text())
        assert json.loads((log / "report.json").read_bytes())["reward"] == row["score"] == score
    return score


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    data = json.loads((ROOT / "authoring/trials.json").read_bytes())
    a = (ROOT / "instruction.md").read_bytes()
    image = (ROOT / "environment/assets/image.png").read_bytes()
    cue = data["ablation"]["added_sentence"].encode("utf-8")
    b = a.replace(b"?\n\n", b"? " + cue + b"\n\n", 1)
    assert digest(a) == data["prompt_sha256"]
    assert digest(b) == data["ablation"]["prompt_sha256"]
    assert digest(image) == data["image_sha256"]
    for label, group, prompt, media, attempts in (
        ("A", data, a, image, 3),
        ("B", data["ablation"], b, image, 1),
        ("instruction_only", data["instruction_only"], a, None, 1),
    ):
        assert packet(prompt, media) == group["tested_packet"]
        assert len(group["trials"]) == 2 * attempts
        for model in ("astra", "sol"):
            rows = [r for r in group["trials"] if r["tag"] == model]
            assert len(rows) == attempts
            scores = [replay(r) for r in rows]
            if "summary" in group:
                summary = group["summary"][model]
                assert [r["round"] for r in rows] == list(range(1, attempts + 1))
                assert [r["answer"] for r in rows] == summary["answers"]
                assert scores == summary["scores"] and sum(scores) == summary["correct"]
                assert summary["answers"].count("高") == summary["raw_gao"]
            print(f"{label} {model} {sum(scores)}/{attempts}")


if __name__ == "__main__":
    main()
