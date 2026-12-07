"""The daily lesson loop: Recall -> Learn -> Practise -> Produce -> Fix -> Reflect (~15 minutes).

Pure function over data the routes already load. Step completion is *inferred* from what the learner
actually did today (Asia/Dhaka), so there is nothing extra to sync or to fake.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Optional

DHAKA = timezone(timedelta(hours=6))
PRACTISE_MIN_ANSWERS = 3


def dhaka_date_of(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=DHAKA).strftime("%Y-%m-%d")


def weaker_skill(marked_attempts: list[dict[str, Any]]) -> str:
    """The productive skill with the lower recent average band (speaking when there is no data yet)."""
    sums: dict[str, list[float]] = {"speaking": [], "writing": []}
    for a in marked_attempts[:8]:
        if a["skill"] in sums:
            sums[a["skill"]].append(float(a["band"]))
    if not sums["speaking"] or not sums["writing"]:
        return "writing" if sums["speaking"] and not sums["writing"] else "speaking"
    avg = {k: sum(v) / len(v) for k, v in sums.items()}
    return min(avg, key=avg.get)


def build_daily_plan(
    *,
    today: str,
    due_vocab_count: int,
    pick: Optional[dict[str, Any]],
    topic_title: str,
    answers: list[dict[str, Any]],
    marked_attempts: list[dict[str, Any]],
) -> dict[str, Any]:
    topic_id = pick["topic_id"] if pick else ""
    today_answers = [a for a in answers if a.get("date") == today]
    topic_answers_today = [a for a in today_answers if a.get("topic_id") == topic_id]
    today_marks = [a for a in marked_attempts if dhaka_date_of(a["created_at"]) == today]
    produce_skill = weaker_skill(marked_attempts)

    keys = [a["task_key"] for a in today_marks]
    redo_done = any(keys.count(k) >= 2 for k in set(keys))

    learn_done = bool(topic_answers_today) if pick else True
    practise_done = len(topic_answers_today) >= PRACTISE_MIN_ANSWERS if pick else True
    produce_done = bool(today_marks)

    steps = [
        {
            "id": "recall", "title": "Recall",
            "detail": f"{due_vocab_count} saved word{'s' if due_vocab_count != 1 else ''} due for review"
            if due_vocab_count else "Nothing due. Your memory is up to date",
            "target": "vocabulary", "done": due_vocab_count == 0, "locked": False,
        },
        {
            "id": "learn", "title": "Learn",
            "detail": topic_title or "Open the Learn tab to choose a lesson",
            "target": f"topic:{topic_id}" if topic_id else "learn", "done": learn_done, "locked": False,
        },
        {
            "id": "practise", "title": "Practise",
            "detail": f"Answer {PRACTISE_MIN_ANSWERS} questions from the lesson",
            "target": f"topic:{topic_id}" if topic_id else "learn", "done": practise_done, "locked": False,
        },
        {
            "id": "produce", "title": "Speak" if produce_skill == "speaking" else "Write",
            "detail": "Answer one speaking question and get marked" if produce_skill == "speaking"
            else "Write one short answer and get marked",
            "target": produce_skill, "done": produce_done, "locked": False,
        },
        {
            "id": "fix", "title": "Fix it",
            "detail": "Redo your answer using the one upgrade we suggest",
            "target": produce_skill, "done": redo_done, "locked": not produce_done,
        },
        {
            "id": "reflect", "title": "Reflect",
            "detail": "See what improved and what is due tomorrow",
            "target": "reflect", "done": learn_done and practise_done and produce_done, "locked": not (learn_done and practise_done and produce_done),
        },
    ]
    done_count = sum(1 for s in steps if s["done"])
    return {
        "date": today,
        "steps": steps,
        "done_count": done_count,
        "total": len(steps),
        "all_done": done_count == len(steps),
        "reason": pick["reason"] if pick else "",
        "due_vocab_count": due_vocab_count,
        "topic_id": topic_id,
    }
