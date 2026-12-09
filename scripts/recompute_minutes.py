"""
Sets every class's `estimated_minutes` from what is in the class (backend/engine/course/timing.py), so the number the app shows is true.

    python scripts/recompute_minutes.py            # show what would change
    python scripts/recompute_minutes.py --write    # change the files (only the one number in each; formatting is kept)
"""

import argparse
import glob
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.engine.course.timing import estimate_minutes  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    changed = 0
    total_old = total_new = 0
    for f in sorted(glob.glob(str(ROOT / "backend" / "content" / "courses" / "*" / "topics" / "day-*.json"))):
        raw = Path(f).read_bytes().decode("utf-8")
        d = json.loads(raw)
        new = estimate_minutes(d)
        old = d["estimated_minutes"]
        total_old += old
        total_new += new
        if new != old:
            changed += 1
            if args.write:
                out, n = re.subn(r'("estimated_minutes"\s*:\s*)\d+', lambda m: f"{m.group(1)}{new}", raw, count=1)
                assert n == 1, f
                Path(f).write_bytes(out.encode("utf-8"))
    print(f"{changed} classes {'changed' if args.write else 'would change'}; total {total_old / 60:.1f} h advertised -> {total_new / 60:.1f} h")


if __name__ == "__main__":
    main()
