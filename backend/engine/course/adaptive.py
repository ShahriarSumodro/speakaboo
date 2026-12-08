"""
Adaptive learning rules (pure functions, no AI calls, no database access).

What "personalised" means here:
1. VARIANT ROTATION: a learner never sees the same variant twice in a row; unseen variants come first,
   then the ones answered wrong, then the longest-ago seen.
2. MASTERY: a topic is "mastered" when >= 4 recent answers and >= 80% of the latest 6 are correct.
3. TEACHING STYLE: three ways to present a topic (rule first / example first / quiz first). We try each,
   measure first-attempt accuracy, and mostly use the style that works best for this learner (epsilon-greedy).
Every rule has a plain-language `reason` so the app can explain itself to the learner.
"""

import hashlib
import random
from dataclasses import dataclass
from typing import Any, Optional

from backend.engine.course.course_store import STYLES, Topic

MASTERY_MIN_ANSWERS = 4
MASTERY_ACCURACY = 0.8
WEAK_ACCURACY = 0.6
EXPLORE_RATE = 0.2
RECENT_WINDOW = 6

Answer = dict[str, Any]  # row from course_answers: group_id, variant_id, correct, style, date, created_at


def _stable_rng(*parts: str) -> random.Random:
    digest = hashlib.sha256("|".join(parts).encode()).hexdigest()
    return random.Random(int(digest[:12], 16))


def choose_variant(group_id: str, variant_ids: list[str], history: list[Answer], seed: str = "") -> str:
    """Pick the variant to show next for one concept."""
    mine = [a for a in history if a["group_id"] == group_id]
    last = mine[-1]["variant_id"] if mine else None
    pool = [v for v in variant_ids if v != last] or list(variant_ids)

    def key(vid: str) -> tuple[int, int, float]:
        rows = [a for a in mine if a["variant_id"] == vid]
        seen = len(rows)
        wrong_last = 0 if (rows and not rows[-1]["correct"]) else 1  # missed ones come back before fresh repeats
        last_ts = rows[-1]["created_at"] if rows else 0.0
        return (0 if seen == 0 else 1, wrong_last if seen else 0, last_ts)

    best = min(key(v) for v in pool)
    ties = sorted(v for v in pool if key(v) == best)
    return _stable_rng(seed, group_id, str(len(mine))).choice(ties)


@dataclass
class TopicStatus:
    topic_id: str
    answered: int
    recent_accuracy: Optional[float]
    status: str  # "new" | "learning" | "weak" | "mastered"
    last_date: Optional[str]
    review_count: int


def topic_status(topic_id: str, answers: list[Answer]) -> TopicStatus:
    mine = [a for a in answers if a["topic_id"] == topic_id]
    if not mine:
        return TopicStatus(topic_id, 0, None, "new", None, 0)
    recent = mine[-RECENT_WINDOW:]
    acc = sum(1 for a in recent if a["correct"]) / len(recent)
    if len(mine) >= MASTERY_MIN_ANSWERS and acc >= MASTERY_ACCURACY:
        status = "mastered"
    elif len(mine) >= 3 and acc < WEAK_ACCURACY:
        status = "weak"
    else:
        status = "learning"
    days = sorted({a["date"] for a in mine})
    return TopicStatus(topic_id, len(mine), round(acc, 2), status, days[-1], max(0, len(days) - 1))


def choose_style(user_id: str, topic_id: str, answers: list[Answer]) -> tuple[str, str]:
    """Pick how to present a topic. Returns (style, why)."""
    stats: dict[str, list[int]] = {s: [] for s in STYLES}
    for a in answers:
        if a.get("style") in stats and a.get("attempt_no", 1) == 1:
            stats[a["style"]].append(1 if a["correct"] else 0)
    untried = [s for s in STYLES if len(stats[s]) < 3]
    rng = _stable_rng(user_id, topic_id, str(len(answers)))
    if untried:
        pick = rng.choice(untried)
        return pick, "Trying a new way of teaching to see what suits you."
    rates = {s: sum(v) / len(v) for s, v in stats.items()}
    if rng.random() < EXPLORE_RATE:
        pick = rng.choice(list(STYLES))
        return pick, "Mixing it up to keep learning fresh."
    best = max(STYLES, key=lambda s: (rates[s], -STYLES.index(s)))
    return best, f"This style works best for you ({round(rates[best] * 100)}% correct first try)."


def order_blocks(topic: Topic, style: str) -> list[str]:
    """Return block ids in the order for this style. `quiz_first` returns an empty lesson list: questions come first."""
    kinds_rule = ["rule", "example", "mistake", "tip", "practice_note"]
    kinds_example = ["example", "rule", "mistake", "tip", "practice_note"]
    order = kinds_example if style == "example_first" else kinds_rule
    ranked = sorted(topic.blocks, key=lambda b: order.index(b.kind))
    return [b.id for b in ranked]
