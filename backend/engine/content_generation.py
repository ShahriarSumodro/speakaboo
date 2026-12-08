"""
Book chunk -> validated Topic JSON (the AI half of the content pipeline).

Pipeline per chunk of source text:
  1. generate  - the brain writes a Topic as JSON: paraphrased lesson blocks + question groups, each with
                 up to 3 variants (variant 1 paraphrases the book's question, 2-3 test the same idea with new wording).
  2. validate  - strict pydantic schema (course_store.Topic). Invalid -> retry with the error message.
  3. copy-guard - reject any lesson/question text sharing a run of >= MAX_SHARED_WORDS words with the source.
  4. answer-key check - a second pass answers every auto-graded variant blind; disagreements are dropped.
Result is always `review_status="draft"` or `"ai_checked"`; only a human may set `teacher_checked`.
"""

import json
import logging
import re
from typing import Any, Optional

from pydantic import ValidationError

from backend.engine.course_store import AUTO_GRADED, Explanation, Topic
from backend.engine.rubric_scoring import _extract_json
from backend.providers.base import Message, ProviderError

logger = logging.getLogger("speakaboo.engine.content_generation")

MAX_SHARED_WORDS = 8  # longest verbatim run allowed from the source text


class GenerationFailed(Exception):
    """The chunk could not be turned into valid content. The message says why."""


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", text.lower())


def longest_shared_run(candidate: str, source: str) -> int:
    """Length (in words) of the longest word sequence in `candidate` that appears verbatim in `source`."""
    cand, src = _words(candidate), _words(source)
    if not cand or not src:
        return 0
    # index source n-grams lazily by first word for speed
    positions: dict[str, list[int]] = {}
    for i, w in enumerate(src):
        positions.setdefault(w, []).append(i)
    best = 0
    for i, w in enumerate(cand):
        for j in positions.get(w, []):
            k = 0
            while i + k < len(cand) and j + k < len(src) and cand[i + k] == src[j + k]:
                k += 1
            best = max(best, k)
    return best


def topic_text_fields(topic: Topic) -> list[tuple[str, str]]:
    fields: list[tuple[str, str]] = []
    for b in topic.blocks:
        fields.append((f"block {b.id}", b.body_md))
    for g in topic.question_groups:
        for v in g.variants:
            fields.append((f"{g.id}/{v.id} stem", v.stem))
            fields.append((f"{g.id}/{v.id} passage", v.passage))
    return fields


def find_copied_text(topic: Topic, source: str, max_run: int = MAX_SHARED_WORDS) -> list[str]:
    problems = []
    for label, text in topic_text_fields(topic):
        run = longest_shared_run(text, source)
        if run > max_run:
            problems.append(f"{label}: copies {run} consecutive words from the source")
    return problems


GENERATION_SYSTEM = """\
You are an expert IELTS content author. Rewrite the SOURCE TEXT into ONE teaching topic as JSON.

Hard rules:
- PARAPHRASE everything in your own words. Never reuse more than 6 consecutive words from the source.
- Lesson `blocks` (kinds: rule, example, mistake, tip): short, concrete, written for Bangladeshi learners at band 4-6. \
Add a one-line Bangla translation in `body_bn` for the `rule` block (leave "" if unsure).
- `question_groups`: one group per idea the source tests. If the source has practice questions, create one group per \
question. Every group needs 3 variants: variant `a` paraphrases the source question; `b` and `c` test the SAME idea \
with a different passage/stem and different details. Answers must be unambiguous and provable from the passage.
- Group `type`: mcq (>=3 options, `answer` must be exactly one option), tfng (answer TRUE/FALSE/NOT GIVEN), \
ynng (YES/NO/NOT GIVEN), fill (`answer` plus `accepted` alternatives), speak or write (needs `task_prompt`).
- Each auto-graded variant needs a one-sentence `explanation` that cites the proving words.
- ids: lowercase letters, digits, '-' or '_' only. Variant ids: a, b, c.
- Return ONLY JSON matching this shape (no markdown):
{"title": str, "title_bn": str, "estimated_minutes": int,
 "blocks": [{"id": str, "kind": "rule|example|mistake|tip", "title": str, "body_md": str, "body_bn": str}],
 "question_groups": [{"id": str, "type": str, "skill_tag": str,
   "variants": [{"id": "a", "stem": str, "passage": str, "options": [str], "answer": str, "accepted": [str],
                 "explanation": str, "task_prompt": str}]}]}"""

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


async def generate_topic(
    brain: Any,
    source_text: str,
    *,
    course_id: str,
    chapter_id: str,
    topic_id: str,
    order: int,
    skill: str,
    source_ref: str = "",
    max_attempts: int = 3,
) -> tuple[Topic, list[str]]:
    """Return (topic, notes). Raises GenerationFailed with the last error after `max_attempts`."""
    feedback = ""
    last_error = "no attempt made"
    for attempt in range(1, max_attempts + 1):
        user = f"SOURCE TEXT:\n{source_text}\n{feedback}"
        try:
            raw = await _ask(brain, GENERATION_SYSTEM, user, max_tokens=4000, json_mode=(attempt == 1))
            raw.update({
                "id": topic_id, "course_id": course_id, "chapter_id": chapter_id, "order": order,
                "skill": skill, "source_ref": source_ref, "review_status": "draft",
            })
            topic = Topic.model_validate(raw)
            copied = find_copied_text(topic, source_text)
            if copied:
                raise ValueError("; ".join(copied[:3]))
            return topic, []
        except ProviderError as exc:
            last_error = f"provider error: {exc}"
        except (ValidationError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
            last_error = f"{type(exc).__name__}: {str(exc)[:500]}"
            feedback = f"\nYour previous answer was rejected: {last_error}\nFix exactly that and return the full JSON again."
        logger.warning("generate_topic %s attempt %d failed: %s", topic_id, attempt, last_error)
    raise GenerationFailed(f"{topic_id}: {last_error}")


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
            source = v.passage or (f"(recording) {v.audio_script}" if v.audio_script else "(none)")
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


# ---- Multi-style explanations (rule is generated with the topic; scenario and contrast are added here) ----

STYLE_BRIEFS = {
    "rule": "Explain the rule step by step: what it is, when to use it, the steps, then one worked example.",
    "scenario": (
        "Teach the SAME rule through one real-life situation a Bangladeshi learner knows well "
        "(a bazaar, a bus stop, a university office, a family dinner, a bank queue). "
        "The situation must be what shows the rule working, not an extra example added on top."
    ),
    "contrast": (
        "Teach the SAME rule by contrast: show one wrong version and one right version side by side, "
        "explain exactly what changed, and say why learners make the wrong version."
    ),
}

EXPLAIN_SYSTEM = """\
You rewrite a lesson in ONE teaching style. The SOURCE TEXT teaches a rule. Your job is to teach that same rule
in the requested style, in your own words.

Hard rules:
- PARAPHRASE everything. Never reuse more than 6 consecutive words from the source.
- Teach the same rule and the same facts as the source. Do not add new rules or new facts.
- Write for Bangladeshi learners at band 4-6: short sentences, concrete words.
- 2 to 4 blocks. Block kinds: rule, example, mistake, tip. Add a one-line Bangla translation in body_bn of the rule block (\"\" if unsure).
- Return ONLY JSON (no markdown): {"title": str, "blocks": [{"id": str, "kind": str, "title": str, "body_md": str, "body_bn": str}]}
- Block ids: lowercase letters, digits, '-' or '_' only.

STYLE: """


async def generate_explanation(
    brain: Any, source_text: str, *, style: str, topic_id: str, max_attempts: int = 3
) -> Explanation:
    """Write one extra teaching style for a topic. Raises GenerationFailed if it cannot be done safely."""
    if style not in STYLE_BRIEFS or style == "rule":
        raise GenerationFailed(f"{topic_id}: style '{style}' is not an extra style")
    feedback, last_error = "", "no attempt made"
    for attempt in range(1, max_attempts + 1):
        user = f"SOURCE TEXT:\n{source_text}\n{feedback}"
        try:
            raw = await _ask(brain, EXPLAIN_SYSTEM + STYLE_BRIEFS[style], user, max_tokens=2500, json_mode=(attempt == 1))
            raw.update({"style": style})
            raw["blocks"] = [{**b, "id": str(b.get("id", ""))} for b in raw.get("blocks", [])]
            explanation = Explanation.model_validate(raw)
            copied = [
                f"{b.id}: copies {run} consecutive words from the source"
                for b in explanation.blocks
                if (run := longest_shared_run(b.body_md, source_text)) > MAX_SHARED_WORDS
            ]
            if copied:
                raise ValueError("; ".join(copied[:3]))
            return explanation
        except ProviderError as exc:
            last_error = f"provider error: {exc}"
        except (ValidationError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
            last_error = f"{type(exc).__name__}: {str(exc)[:500]}"
            feedback = f"\nYour previous answer was rejected: {last_error}\nFix exactly that and return the full JSON again."
        logger.warning("generate_explanation %s/%s attempt %d failed: %s", topic_id, style, attempt, last_error)
    raise GenerationFailed(f"{topic_id} [{style}]: {last_error}")
