"""Blind-check the answer keys of a course with the configured AI brain (prints disagreements; writes nothing).

Usage:  python scripts/check_answer_keys.py ielts_journey_v1 [topic_id ...]
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.engine.course.answer_key_check import verify_answer_key  # noqa: E402
from backend.engine.course.course_store import CourseStore  # noqa: E402
from backend.providers.registry import get_ai_switchboard  # noqa: E402


async def main(course_id: str, only: list[str]) -> int:
    store = CourseStore()
    topics = [t for t in store.topics_of(course_id) if not only or t.id in only]
    if not topics:
        print(f"No topics found for '{course_id}'.")
        return 1
    brain = get_ai_switchboard().brain
    disputed = 0
    for topic in topics:
        checked, notes = await verify_answer_key(brain, topic)
        print(f"{'ok   ' if not notes else 'CHECK'} {topic.id} -> {checked.review_status}")
        for note in notes:
            print(f"      {note}")
        disputed += len(notes)
    print(f"{len(topics)} topics checked, {disputed} disagreements. A person decides who is right.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(asyncio.run(main(sys.argv[1], sys.argv[2:])))
