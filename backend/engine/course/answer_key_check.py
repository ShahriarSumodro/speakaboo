"""
Blind answer-key check for course content (run before a class ships; never on learner requests).

A second AI pass answers every auto-graded variant using only its passage / recording script and stem.
Variants whose key it disagrees with are dropped and reported. `review_status` becomes "ai_checked" only when
nothing was dropped; only a human may set `teacher_checked`. Run it with `scripts/check_answer_keys.py`.
"""

import re
from typing import Any

from backend.engine.course.course_store import AUTO_GRADED, Topic
from backend.engine.ielts.rubric_scoring import _extract_json
from backend.providers.base import Message


VERIFY_SYSTEM = """\
You are checking an answer key. For each numbered question, answer it yourself using ONLY the passage/stem given.
Return ONLY JSON: {"answers": {"<number>": "<your answer, exactly one of the options if options are given>"}}"""


async def _ask(brain: Any, system: str, user: str, max_tokens: int, json_mode: bool = True) -> dict[str, Any]:
    result = await brain.chat(
        messages=[Message(role="system", content=system), Message(role="user", content=user)],
        max_tokens=max_tokens,
        temperature=0.3,
        json_mode=json_mode,
    )
    return _extract_json(result.content)


async def verify_answer_key(brain: Any, topic: Topic) -> tuple[Topic, list[str]]:
    """Answer every auto-graded variant blind; drop variants whose key the model disagrees with.

    Returns (topic, notes). `review_status` becomes "ai_checked" only if no variant had to be dropped
    and every group still has >= 1 variant.
    """
    items: list[tuple[int, str, str]] = []  # (number, group_id, variant_id)
    lines: list[str] = []
    for g in topic.question_groups:
        if g.type not in AUTO_GRADED:
            continue
        for v in g.variants:
            n = len(items) + 1
            items.append((n, g.id, v.id))
            opts = f"\nOptions: {v.options}" if v.options else (
                "\nOptions: ['TRUE','FALSE','NOT GIVEN']" if g.type == "tfng" else
                "\nOptions: ['YES','NO','NOT GIVEN']" if g.type == "ynng" else "")
            # A class may show notes or a map next to a recording: the checker needs both, as the learner has both.
            parts = [v.passage, f"(recording) {v.audio_script}" if v.audio_script else ""]
            source = " | ".join(x for x in parts if x) or "(none)"
            lines.append(f"{n}. Passage: {source}\nQuestion: {v.stem}{opts}")
    if not items:
        return topic, []

    data = await _ask(brain, VERIFY_SYSTEM, "\n\n".join(lines), max_tokens=1500)
    answers = {str(k): str(v) for k, v in data.get("answers", {}).items()}

    def norm(s: str) -> str:
        return re.sub(r"\s+", " ", s.strip().lower())

    notes: list[str] = []
    drop: set[tuple[str, str]] = set()
    for n, gid, vid in items:
        group = next(g for g in topic.question_groups if g.id == gid)
        variant = next(v for v in group.variants if v.id == vid)
        accepted = {norm(variant.answer), *(norm(a) for a in variant.accepted)}
        if norm(answers.get(str(n), "")) not in accepted:
            drop.add((gid, vid))
            notes.append(f"dropped {gid}/{vid}: key '{variant.answer}' but blind answer was '{answers.get(str(n), '(none)')}'")

    if not drop:
        return topic.model_copy(update={"review_status": "ai_checked"}), []

    data_out = topic.model_dump()
    kept_groups = []
    for g in data_out["question_groups"]:
        g["variants"] = [v for v in g["variants"] if (g["id"], v["id"]) not in drop]
        if g["variants"]:
            kept_groups.append(g)
        else:
            notes.append(f"dropped whole group {g['id']}: no variant passed the answer check")
    data_out["question_groups"] = kept_groups
    return Topic.model_validate(data_out), notes
