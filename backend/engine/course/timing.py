"""
How long a class really takes, counted from what is in it.

Seen in 20 simulated learners: classes advertised at 35-75 minutes took about 15 minutes. A learner who sees "40 min" and finishes in 12
feels the course is thin (or that they are doing something wrong). The advertised number is now computed from the class itself, for a
typical B1 learner, so it stays true when a class is lengthened or shortened.
"""

import re
from typing import Any

READING_WPM = 140  # a B1 learner reading a lesson, not skimming
SECONDS_PER_QUESTION = 25  # on top of reading the question
GUIDED_SECONDS = 60  # a short guided task, answered in the learner's own words
WARMUP_SECONDS = 60
FLASHCARD_SECONDS = 12
RECAP_SECONDS = 60
WRITING_WPM = 12  # words written per minute including thinking time
SPEAKING_EXTRA_SECONDS = 60  # recording, listening back, comparing with the model


def _words(x: Any) -> int:
    if isinstance(x, str):
        return len(re.findall(r"[A-Za-z0-9']+", x))
    if isinstance(x, dict):
        return sum(_words(v) for k, v in x.items() if k not in ("bn", "body_bn", "title_bn", "rule_bn", "id", "style", "kind", "type", "mode"))
    if isinstance(x, list):
        return sum(_words(v) for v in x)
    return 0


def estimate_minutes(day: dict[str, Any]) -> int:
    """Minutes for a typical B1 learner, rounded to 5 (never below 10)."""
    plan = day.get("class_plan") or {}
    seconds = 0.0
    # the lesson: the first explanation the learner meets is the one counted (the other styles are alternatives, not extra reading)
    lesson = _words(day.get("blocks", []))
    seconds += lesson / READING_WPM * 60
    seconds += _words({k: plan[k] for k in ("can_do", "worked_example", "hook") if k in plan}) / READING_WPM * 60
    if plan.get("warmup"):
        seconds += WARMUP_SECONDS
    seconds += len(plan.get("guided") or []) * GUIDED_SECONDS
    seconds += len(plan.get("flashcards") or []) * FLASHCARD_SECONDS
    for g in day.get("question_groups", []):
        v = g["variants"][0]
        seconds += SECONDS_PER_QUESTION + _words([v.get("stem", ""), v.get("passage", ""), v.get("options", [])]) / READING_WPM * 60
    produce = plan.get("produce") or {}
    if produce.get("mode") == "write":
        seconds += (produce.get("min_words") or 30) / WRITING_WPM * 60
    elif produce.get("mode") == "speak":
        seconds += (produce.get("prep_seconds") or 20) + (produce.get("target_seconds") or 60) + SPEAKING_EXTRA_SECONDS
    seconds += RECAP_SECONDS
    return max(10, int(round(seconds / 60 / 5.0)) * 5)
