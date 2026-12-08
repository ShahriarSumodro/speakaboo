"""Step 3: chunks -> validated topic JSON files (paraphrase + 3 question variants + answer-key check).

Usage:
  python pipeline/generate.py work/book1 --course-id ielts_book1 --course-title "IELTS Book 1" --limit 3
  python pipeline/generate.py work/book1 --course-id ielts_book1 --course-title "IELTS Book 1"      # everything
Options: --only TOPIC_ID  --no-verify  --pause SECONDS (default 20, protects free-tier rate limits) --force

Resumable: topics that already have a JSON file are skipped. Failures go to work/<book>/failures.jsonl.
Uses the same AI "brain" as the app (backend/providers), so it follows your .env (Groq today, swappable).
Always start with --limit 3 and READ the output before running the whole book.
"""

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("TEST_MODE", "false")

from backend.engine.content_generation import GenerationFailed, generate_explanation, generate_topic, verify_answer_key  # noqa: E402
from backend.engine.course_store import COURSES_ROOT, Explanation, lint_topic  # noqa: E402
from backend.providers.registry import get_ai_switchboard  # noqa: E402


async def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("work")
    ap.add_argument("--course-id", required=True)
    ap.add_argument("--course-title", required=True)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--only")
    ap.add_argument("--no-verify", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--pause", type=float, default=20.0)
    ap.add_argument("--styles", default="scenario,contrast",
                    help="extra teaching styles to write besides the default rule (\"\" for none)")
    args = ap.parse_args()

    work = Path(args.work)
    toc = json.loads((work / "toc.json").read_text(encoding="utf-8"))
    brain = get_ai_switchboard().brain
    course_dir = COURSES_ROOT / args.course_id
    (course_dir / "topics").mkdir(parents=True, exist_ok=True)

    chapters, order_in_chapter = {}, {}
    for e in toc:
        chapters.setdefault(e["chapter_id"], {"id": e["chapter_id"], "title": e["chapter_title"], "title_bn": "", "order": len(chapters) + 1})
    course_file = course_dir / "course.json"
    if not course_file.exists():
        course_file.write_text(json.dumps({
            "id": args.course_id, "title": args.course_title, "exam_type": "ielts", "level": "all",
            "description": "", "license_note": "Paraphrased from a licensed source book.",
            "chapters": list(chapters.values()),
        }, indent=2, ensure_ascii=False), encoding="utf-8")

    done = failed = 0
    for e in toc:
        order_in_chapter[e["chapter_id"]] = order_in_chapter.get(e["chapter_id"], 0) + 1
        if args.only and e["topic_id"] != args.only:
            continue
        target = course_dir / "topics" / f"{e['topic_id']}.json"
        if target.exists() and not args.force:
            print(f"skip   {e['topic_id']} (exists)")
            continue
        if args.limit and done + failed >= args.limit:
            break
        source = (work / "chunks" / f"{e['topic_id']}.txt").read_text(encoding="utf-8")
        try:
            topic, _ = await generate_topic(
                brain, source, course_id=args.course_id, chapter_id=e["chapter_id"], topic_id=e["topic_id"],
                order=order_in_chapter[e["chapter_id"]], skill=e["skill"],
                source_ref=f"pages {e['start_page']}-{e['end_page']}",
            )
            topic = topic.model_copy(update={"title": topic.title or e["title"]})
            notes = []
            if not args.no_verify:
                topic, notes = await verify_answer_key(brain, topic)
            extra_styles = [st for st in args.styles.split(",") if st.strip()]
            explanations = [Explanation(style="rule", title=topic.title, blocks=topic.blocks)]
            for style in extra_styles:
                try:
                    explanations.append(await generate_explanation(
                        brain, (work / "chunks" / f"{e['topic_id']}.txt").read_text(encoding="utf-8"),
                        style=style, topic_id=e["topic_id"]))
                except GenerationFailed as exc:
                    notes.append(f"style {style} skipped: {exc}")
                await asyncio.sleep(args.pause)
            if len(explanations) > 1:
                topic = topic.model_copy(update={"explanations": explanations[1:]})
            target.write_text(topic.model_dump_json(indent=2), encoding="utf-8")
            warn = lint_topic(topic)
            print(f"wrote  {e['topic_id']} [{topic.review_status}] {len(topic.question_groups)} groups"
                  + (f" | notes: {notes}" if notes else "") + (f" | lint: {warn}" if warn else ""))
            done += 1
        except GenerationFailed as exc:
            failed += 1
            print(f"FAILED {exc}")
            with (work / "failures.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({"topic_id": e["topic_id"], "error": str(exc)}) + "\n")
        await asyncio.sleep(args.pause)
    print(f"done: {done} written, {failed} failed. Next: python scripts/validate_content.py")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
