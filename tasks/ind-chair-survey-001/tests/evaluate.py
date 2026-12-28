"""Offline exact-set scoring. Diagnostics are independent of ID order."""

import json
import os
import stat
import sys
from pathlib import Path

SPEC = json.loads(Path(__file__).with_name("gt.json").read_text())["fields"]["peers"]
TARGET = frozenset(SPEC["value"])


def single_field(pairs):
    if len(pairs) != 1 or pairs[0][0] != "peers":
        raise ValueError("Expected one peers field")
    return dict(pairs)


def grade(path):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        with os.fdopen(fd, "rb") as f:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise ValueError("Expected a file")
            obj = json.loads(f.read().decode("utf-8"), object_pairs_hook=single_field)
        values = obj["peers"]
        if type(values) is not list or any(
            type(x) is not int
            or not SPEC["lo"] <= x <= SPEC["hi"]
            or x in SPEC["exclude"]
            for x in values
        ):
            raise ValueError("Invalid ID list")
        got = set(values)
        if len(got) != len(values):
            raise ValueError("Duplicate ID")
    except (ValueError, TypeError, KeyError, OSError, RecursionError, OverflowError):
        return {"valid": False, "score": 0}
    return {
        "valid": True,
        "score": int(got == TARGET),
        "missing": sorted(TARGET - got),
        "extra": sorted(got - TARGET),
        "correct": len(TARGET & got),
    }


if __name__ == "__main__":
    answer, reward, report = map(Path, sys.argv[1:])
    result = grade(answer)
    reward.write_text(str(result["score"]) + "\n")
    report.write_text(json.dumps(result, indent=2) + "\n")
