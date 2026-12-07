"""What should this learner work on next? Turns mistakes and marks into plain focus tags.

Pure functions: no database or AI calls. Tags are shared with course topics (`Topic.focus`) so a
weak area in Writing/Speaking/conversation steers the Learn tab to a lesson that fixes it.
"""

from __future__ import annotations

from collections import Counter
from typing import Any, Iterable

FOCUS_TAGS = ("grammar", "vocabulary", "coherence", "task")

_MISTAKE_TAG = {
    "tenses_and_verbs": "grammar",
    "subject_verb_agreement": "grammar",
    "articles": "grammar",
    "prepositions": "grammar",
    "word_choice": "vocabulary",
}


def criterion_tag(criterion_key: str) -> str | None:
    """Map a rubric criterion key (any spelling) to a focus tag."""
    k = criterion_key.lower()
    if "grammat" in k:
        return "grammar"
    if "lexical" in k or "vocab" in k:
        return "vocabulary"
    if "coheren" in k or "fluency" in k or "cohesion" in k:
        return "coherence"
    if "task" in k:
        return "task"
    return None


def focus_tags(mistake_categories: Iterable[str], marked_attempts: list[dict[str, Any]], limit: int = 2) -> list[str]:
    """Most useful tags to practise, strongest first.

    Evidence: (1) the weakest rubric criterion in each of the last 3 marks (weighted 2),
    (2) the most common conversation mistake categories (weighted 1 each occurrence, max 5 counted).
    """
    score: Counter[str] = Counter()
    for attempt in marked_attempts[:3]:
        crit = attempt.get("criteria") or {}
        banded = [(float(b), key) for key, b in crit.items() if isinstance(b, (int, float))]
        if len(banded) < 2:
            continue
        low = min(b for b, _ in banded)
        # only a criterion that is clearly the weakest (strictly below the best) counts
        if low >= max(b for b, _ in banded):
            continue
        for band, key in banded:
            tag = criterion_tag(key)
            if tag and band == low:
                score[tag] += 2
    for category, n in Counter(mistake_categories).most_common(5):
        tag = _MISTAKE_TAG.get(category)
        if tag:
            score[tag] += min(n, 5)
    return [tag for tag, _ in score.most_common(limit)]
