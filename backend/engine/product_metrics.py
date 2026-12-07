"""First-party product metrics from `analytics_events`: no third-party SDKs, no personal content.

Retention definition (the pilot gate in docs/LAUNCH_CHECKLIST.md):
  cohort day = the Dhaka date of a learner's FIRST `app_open`.
  D1 = share of that cohort that opened the app again exactly 1 day later; D7 likewise 7 days later.
Only cohorts old enough to have been measured are counted (a learner who joined today has no D1 yet).
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from typing import Any

ALLOWED_EVENTS = frozenset({
    "app_open",
    "onboarding_complete",
    "lesson_answer",
    "plan_step_done",
    "mark_requested",
    "paywall_view",
    "payment_submitted",
    "reminders_enabled",
})

_MAX_PROPS = 8


def clean_props(props: dict[str, Any]) -> dict[str, Any]:
    """Keep a handful of short scalar values. Free text is cut so nobody's answer can ride along."""
    out: dict[str, Any] = {}
    for key, value in list(props.items())[:_MAX_PROPS]:
        k = str(key)[:30]
        if isinstance(value, bool) or isinstance(value, (int, float)):
            out[k] = value
        elif isinstance(value, str):
            out[k] = value[:30]
    return out


def _d(s: str) -> date:
    return date.fromisoformat(s)


def compute_metrics(events: list[dict[str, Any]], today: str) -> dict[str, Any]:
    opens: dict[str, set[str]] = defaultdict(set)  # user -> dates opened
    counts: dict[str, int] = defaultdict(int)
    for e in events:
        counts[e["name"]] += 1
        if e["name"] == "app_open":
            opens[e["user_id"]].add(e["date"])

    def retention(offset: int) -> dict[str, Any]:
        cutoff = _d(today) - timedelta(days=offset)
        cohort = back = 0
        for dates in opens.values():
            first = min(dates)
            if _d(first) > cutoff:
                continue  # too new to measure yet
            cohort += 1
            if (_d(first) + timedelta(days=offset)).isoformat() in dates:
                back += 1
        return {"cohort": cohort, "returned": back, "rate": round(back / cohort, 3) if cohort else None}

    weekly = defaultdict(int)
    for e in events:
        if e["name"] == "lesson_answer":
            weekly[e["user_id"]] += 1
    return {
        "learners_seen": len(opens),
        "d1": retention(1),
        "d7": retention(7),
        "events": dict(counts),
        "learners_with_lesson_answers": len(weekly),
    }
