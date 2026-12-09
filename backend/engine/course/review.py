"""
Daily review: a few questions from classes the learner has already finished.

Seen in simulated learners: a class ends and is never met again, so by day 30 most of day 3 is forgotten. Reviewing old material at
growing gaps is what makes a course stick, and it costs no new content: the classes already hold 3 variants of every question.

Pure function, no I/O. The route passes in the finished days and the learner's answers.
"""

from collections import defaultdict
from typing import Any

from backend.engine.course.course_store import AUTO_GRADED, QuestionGroup, Topic
from backend.engine.course.journey import day_done

Answer = dict[str, Any]
MAX_PER_CLASS = 2


def pick_review(days: list[Topic], answers: list[Answer], count: int, now: float) -> list[tuple[Topic, QuestionGroup]]:
    """The `count` questions most worth seeing again: missed recently first, then the ones not seen for longest."""
    by_topic: dict[str, list[Answer]] = defaultdict(list)
    for a in answers:
        by_topic[a["topic_id"]].append(a)
    scored: list[tuple[float, int, Topic, QuestionGroup]] = []
    for topic in days:
        mine = by_topic.get(topic.id, [])
        if not day_done(topic, mine):
            continue  # only classes the learner has finished
        for group in topic.question_groups:
            if group.type not in AUTO_GRADED:
                continue
            rows = sorted((a for a in mine if a["group_id"] == group.id), key=lambda a: a["created_at"])
            if not rows:
                continue
            missed_last = not rows[-1]["correct"]
            wrong = sum(1 for r in rows if not r["correct"])
            right = len(rows) - wrong
            idle_days = max(0.0, (now - rows[-1]["created_at"]) / 86400.0)
            score = (3.0 if missed_last else 0.0) + 0.5 * min(wrong, 3) + 0.3 * min(idle_days, 14) - 0.4 * min(right, 5)
            scored.append((score, topic.day or 0, topic, group))
    scored.sort(key=lambda s: (-s[0], s[1]))
    chosen: list[tuple[Topic, QuestionGroup]] = []
    per_class: dict[str, int] = defaultdict(int)
    for _, _, topic, group in scored:
        if per_class[topic.id] >= MAX_PER_CLASS:
            continue
        per_class[topic.id] += 1
        chosen.append((topic, group))
        if len(chosen) >= count:
            break
    return chosen
