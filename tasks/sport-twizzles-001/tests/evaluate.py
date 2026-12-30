"""Offline exact matching for sport-twizzles-001."""
import argparse
import json
import stat
from pathlib import Path


def invalid(*_):
    raise ValueError("invalid JSON")


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        invalid()
    return obj


def grade(path, gold):
    bad = {"reward": 0, "valid_format": False, "correct": 0, "total": len(gold)}
    try:
        meta = path.lstat()
        if not stat.S_ISREG(meta.st_mode) or meta.st_size > 8192:
            return bad
        answer = json.loads(path.read_bytes().decode("utf-8"),
                            object_pairs_hook=unique, parse_constant=invalid)
    except (ValueError, OSError, RecursionError):
        return bad
    if not isinstance(answer, dict) or answer.keys() != gold.keys():
        return bad
    if any(not isinstance(v, str) for v in answer.values()):
        return bad
    if sorted(answer.values()) != sorted(gold.values()):
        return bad
    count = sum(answer[k] == v for k, v in gold.items())
    return {"reward": int(count == len(gold)), "valid_format": True,
            "correct": count, "total": len(gold)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    result = grade(args.pred, json.loads(args.gt.read_text(encoding="utf-8")))
    args.reward.write_text(str(result["reward"]) + "\n", encoding="ascii")
    args.report.write_text(json.dumps(result) + "\n", encoding="utf-8")
