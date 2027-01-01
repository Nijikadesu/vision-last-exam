"""Private scorer for one pre-existing shared-stroke glyph. Stdlib only."""
from collections import Counter
import json
from pathlib import Path
import stat
import sys
import unicodedata as ud

GT = json.loads(Path(__file__).with_name("gt.json").read_text(encoding="utf-8"))
KEY = Counter(GT["reading"])
ENCODED, IDS = GT["scalar"], GT["ids"]


def normalized(obj):
    text = ud.normalize("NFC", obj)
    return "".join(c for c in text if not c.isspace() and ud.category(c)[0] != "P")


def correct(obj):
    if type(obj) is not str:
        return False
    s = normalized(obj)
    return s in (ENCODED, IDS, IDS[0]+IDS[2]+IDS[1]) or Counter(s) == KEY


def score(filename):
    try:
        p = Path(filename)
        info = p.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_size > 8192:
            return 0
        return int(correct(json.loads(p.read_text(encoding="utf-8"))))
    except (OSError, ValueError, RecursionError, TypeError):
        return 0


if __name__ == "__main__":
    reward = score(sys.argv[1])
    report = {"reward": reward}
    if len(sys.argv) > 2:
        logs = Path(sys.argv[2])
        logs.mkdir(parents=True, exist_ok=True)
        (logs / "report.json").write_text(json.dumps(report) + "\n")
        (logs / "reward.txt").write_text(str(reward) + "\n")
    print(json.dumps(report))
