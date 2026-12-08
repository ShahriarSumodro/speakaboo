"""Validate every course JSON file. Run after the pipeline or after hand edits.

Usage: python scripts/validate_content.py [path/to/courses_root]
Exit code 1 if any file is invalid. Prints soft quality warnings (thin lessons, <2 variants).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.engine.course.course_store import CourseStore, lint_topic  # noqa: E402


def main() -> int:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    store = CourseStore(root)
    for err in store.errors:
        print(f"INVALID  {err}")
    total_topics = total_q = 0
    for course in store.list_courses():
        topics = store.topics_of(course.id)
        print(f"{course.id}: {len(course.chapters)} chapters, {len(topics)} topics")
        for t in topics:
            total_topics += 1
            nvar = sum(len(g.variants) for g in t.question_groups)
            total_q += nvar
            for w in lint_topic(t):
                print(f"  warn  {t.id}: {w}")
            print(f"  ok    {t.id} [{t.review_status}] {len(t.question_groups)} groups / {nvar} variants")
    print(f"TOTAL {total_topics} topics, {total_q} question variants, {len(store.errors)} invalid files")
    return 1 if store.errors else 0


if __name__ == "__main__":
    sys.exit(main())
