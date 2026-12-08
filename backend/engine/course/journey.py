"""
The IELTS journey: a course read like a book, one class per day (see docs/COURSE_90_DAY_PLAN.md).

Pure functions, no I/O: the route passes in the course, its written days and the learner's answers.

- A day is *done* when the learner has answered every auto-marked question group of that day at least once.
- The *next day* is the first written day that is not done (classes are read in order, like pages).
- Classes are taken in order: a day after the next one is *upcoming* and cannot be opened yet.
- Days past `free_days` need an IELTS Pass. Days not written yet appear in the outline as "coming soon".
"""

import os
from typing import Any, Optional

from backend.engine.course.course_store import AUTO_GRADED, Course, Topic

Answer = dict[str, Any]


def day_done(topic: Topic, answers: list[Answer]) -> bool:
    groups = {g.id for g in topic.question_groups if g.type in AUTO_GRADED}
    if not groups:
        return False
    answered = {a["group_id"] for a in answers if a["topic_id"] == topic.id}
    return groups <= answered


def first_open_day(days: list[Topic], answers: list[Answer]) -> Optional[int]:
    """The first written day that is not done yet (None when every written day is done)."""
    for t in sorted(days, key=lambda d: d.day or 0):
        if not day_done(t, answers):
            return t.day
    return None


def review_unlock() -> bool:
    """Owner/reviewer switch (REVIEW_UNLOCK_ALL=true): every day opens, in any order, without a Pass."""
    return os.environ.get("REVIEW_UNLOCK_ALL", "").strip().lower() in ("1", "true", "yes")


def day_upcoming(topic: Topic, open_day: Optional[int]) -> bool:
    """True when an earlier class must be finished first."""
    if review_unlock():
        return False
    return open_day is not None and topic.day is not None and topic.day > open_day


def day_locked(course: Course, topic: Topic, has_pass: bool) -> bool:
    meta = course.journey
    if meta is None or topic.day is None or review_unlock():
        return False
    return topic.day > meta.free_days and not has_pass


def build_journey_overview(course: Course, days: list[Topic], answers: list[Answer], has_pass: bool) -> dict:
    meta = course.journey
    if meta is None:
        raise ValueError(f"course '{course.id}' is not a journey course")
    chapter_titles = {c.id: c.title for c in course.chapters}
    rows = []
    open_day = first_open_day(days, answers)
    next_day: Optional[int] = None
    next_topic: Optional[str] = None
    done_count = 0
    for t in sorted(days, key=lambda d: d.day or 0):
        done = day_done(t, answers)
        done_count += done
        if not done and next_day is None:
            next_day, next_topic = t.day, t.id
        plan = t.class_plan
        rows.append({
            "day": t.day,
            "topic_id": t.id,
            "title": t.title,
            "title_bn": t.title_bn,
            "kind": t.kind,
            "skill": t.skill,
            "minutes": t.estimated_minutes,
            "chapter_id": t.chapter_id,
            "chapter_title": chapter_titles.get(t.chapter_id, ""),
            "done": done,
            "locked": day_locked(course, t, has_pass),
            "upcoming": day_upcoming(t, open_day),
            # The notebook grows one card per finished class: the learner's own summary of the book.
            "notebook": plan.notebook.model_dump() if (plan and done) else None,
        })
    if next_day is None and rows:
        last = rows[-1]["day"]
        next_day = last + 1 if last < meta.total_days else None  # the next class is not written yet
    return {
        "course_id": course.id,
        "title": course.title,
        "total_days": meta.total_days,
        "free_days": meta.free_days,
        "has_pass": has_pass,
        "parts": [p.model_dump() for p in meta.parts],
        "days": rows,
        "done_count": done_count,
        "next_day": next_day,
        "next_topic_id": next_topic,
    }
