"""Step 2: decide which pages become which topic, then cut the text into chunk files.

  python pipeline/plan_topics.py init  work/book1     # writes work/book1/toc.json (from PDF bookmarks if any)
  (you open toc.json and fix titles / page ranges / skills: this is the ONE manual step)
  python pipeline/plan_topics.py chunk work/book1     # writes work/book1/chunks/<topic_id>.txt

toc.json entries:
  {"chapter_id": "ch1-reading", "chapter_title": "Reading Skills", "topic_id": "tfng",
   "title": "True / False / Not Given", "skill": "reading", "start_page": 34, "end_page": 41}
"""

import json
import re
import sys
from pathlib import Path

SKILLS = ("listening", "reading", "writing", "speaking", "vocabulary", "grammar", "strategy")


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48] or "topic"


def guess_skill(title: str) -> str:
    t = title.lower()
    for skill in SKILLS:
        if skill in t:
            return skill
    return "strategy"


def init(work: Path) -> None:
    outline = json.loads((work / "outline.json").read_text(encoding="utf-8"))
    pages = sum(1 for _ in (work / "pages.jsonl").open(encoding="utf-8"))
    if not outline:
        print("No PDF bookmarks found. Writing a 1-entry template: edit it by hand from the printed contents page.")
        outline = [{"level": 1, "title": "Chapter 1", "page": 1}, {"level": 2, "title": "Topic 1", "page": 1}]
    entries, chapter_id, chapter_title = [], "ch1", "Chapter 1"
    top = min(o["level"] for o in outline)
    for idx, item in enumerate(outline):
        if item["level"] == top:
            chapter_title, chapter_id = item["title"], f"ch{len(set(e['chapter_id'] for e in entries)) + 1}-{slug(item['title'])}"
            continue
        nxt = next((o["page"] for o in outline[idx + 1:] if o["level"] <= item["level"]), pages + 1)
        entries.append({
            "chapter_id": chapter_id, "chapter_title": chapter_title,
            "topic_id": slug(item["title"]), "title": item["title"],
            "skill": guess_skill(item["title"] + " " + chapter_title),
            "start_page": item["page"], "end_page": max(item["page"], nxt - 1),
        })
    (work / "toc.json").write_text(json.dumps(entries, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {len(entries)} topics to {work / 'toc.json'}. Review it before running `chunk`.")


def chunk(work: Path) -> None:
    pages = {}
    for line in (work / "pages.jsonl").open(encoding="utf-8"):
        row = json.loads(line)
        pages[row["page"]] = row["text"]
    toc = json.loads((work / "toc.json").read_text(encoding="utf-8"))
    (work / "chunks").mkdir(exist_ok=True)
    seen = set()
    for e in toc:
        if e["skill"] not in SKILLS:
            sys.exit(f"{e['topic_id']}: skill '{e['skill']}' must be one of {SKILLS}")
        if e["topic_id"] in seen:
            sys.exit(f"duplicate topic_id {e['topic_id']}")
        seen.add(e["topic_id"])
        text = "\n\n".join(pages.get(p, "") for p in range(e["start_page"], e["end_page"] + 1)).strip()
        words = len(text.split())
        (work / "chunks" / f"{e['topic_id']}.txt").write_text(text, encoding="utf-8")
        flag = "  <-- LONG: split this topic" if words > 3500 else ("  <-- very short, check pages" if words < 80 else "")
        print(f"{e['topic_id']:40s} pages {e['start_page']}-{e['end_page']}  {words} words{flag}")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("init", "chunk"):
        sys.exit(__doc__)
    (init if sys.argv[1] == "init" else chunk)(Path(sys.argv[2]))
