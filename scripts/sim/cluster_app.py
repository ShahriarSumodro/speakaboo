"""Groups the findings of all learners by code: which problems are shared (fix once, many learners are helped) and which are one person's."""
import json
from collections import defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parent / "out" / "app"
by: dict[str, dict] = defaultdict(lambda: {"who": [], "sev": "low", "text": "", "n": 0})
rank = {"high": 0, "medium": 1, "low": 2}
for f in sorted(OUT.glob("a*.json")):
    d = json.loads(f.read_text(encoding="utf-8"))
    for fi in d["findings"]:
        c = by[fi["code"]]
        if d["persona"]["id"] not in c["who"]:
            c["who"].append(d["persona"]["id"])
        c["n"] += 1
        if rank[fi["severity"]] < rank[c["sev"]] or not c["text"]:
            c["sev"] = fi["severity"]
        c["text"] = c["text"] or fi["text"]
rows = sorted(by.items(), key=lambda kv: (rank[kv[1]["sev"]], -len(kv[1]["who"])))
lines = []
for code, c in rows:
    lines.append(f"[{c['sev']:6}] {len(c['who']):2} learners  {code}: {c['text'][:230]}")
print("\n".join(lines))
(OUT / "clusters.txt").write_text("\n".join(lines), encoding="utf-8")
