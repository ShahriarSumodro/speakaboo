"""Per-user daily quota for costly AI features (marking, transcription).

Counts are kept in `ai_cost_logs` (one row per allowed call, Asia/Dhaka day) so they
survive restarts and need no extra table. Free learners get a small number of marks a
day; learners with an active pass get more. A 429 tells the app to show the upgrade sheet.
"""

from __future__ import annotations

import os
import time
from fastapi import HTTPException

from backend.engine.account.testing_mode import unlimited
from backend.repositories import get_repository

# feature -> (free per day, paid per day)
QUOTAS: dict[str, tuple[int, int]] = {
    "quota_writing_mark": (1, 6),
    "quota_speaking_mark": (1, 10),
    "quota_speaking_stt": (6, 40),
    "quota_conversation_start": (6, 30),
    "quota_group_turn": (4, 40),  # one unit per speaker reply: a group turn costs 2 LLM calls
}

_LABELS = {
    "quota_writing_mark": "Writing marks",
    "quota_speaking_mark": "Speaking marks",
    "quota_speaking_stt": "Speaking recordings",
    "quota_conversation_start": "conversations",
    "quota_group_turn": "group chat replies",
}


async def has_active_pass(user_id: str) -> bool:
    """True when the learner has a non-expired plan entitlement or a paid plan."""
    repo = await get_repository()
    now = time.time()
    ents = await repo.get_entitlements(user_id)
    if any(e.type == "plan" and (e.expires_at is None or e.expires_at > now) for e in ents):
        return True
    user = await repo.get_user(user_id)
    return bool(user and str(getattr(user.plan, "value", user.plan)).lower() in ("basic", "premium"))


async def consume_ai_quota(user_id: str, feature: str) -> int:
    """Reserve one use of `feature` for today or raise HTTP 429. Returns uses left after this one."""
    if feature not in QUOTAS:
        raise ValueError(f"Unknown quota feature: {feature}")
    free_limit, paid_limit = QUOTAS[feature]
    if unlimited():
        return paid_limit
    # TEST_MODE's shared anonymous identity is not a real learner; its counts would leak across test runs.
    if user_id == "test-user" and os.environ.get("TEST_MODE", "").lower() in ("true", "1", "yes"):
        return paid_limit
    paid = await has_active_pass(user_id)
    limit = paid_limit if paid else free_limit
    repo = await get_repository()
    used = await repo.count_ai_feature_uses(user_id, feature)
    if used >= limit:
        hint = "" if paid else " Get an IELTS Pass for more."
        raise HTTPException(
            status_code=429,
            detail={
                "code": "quota_exceeded",
                "feature": feature,
                "limit": limit,
                "paid": paid,
                "message": f"You've used today's {limit} {_LABELS[feature]}. They reset at midnight (Dhaka).{hint}",
            },
        )
    await repo.log_ai_cost(user_id, feature, "quota", "quota", "-", units=1, cost_usd=0.0)
    return limit - used - 1


MAX_FREE_REDOS = 2


def is_free_redo(prior_attempt_timestamps: list[float]) -> bool:
    """A rewrite/redo of a task already marked today is free (up to MAX_FREE_REDOS times).

    Revising is where learners improve most, so the daily mark limit must not block it.
    """
    from backend.repositories.sqlite_repo import dhaka_date_of
    from backend.repositories.sqlite_repo import dhaka_today

    today = dhaka_today()
    done_today = sum(1 for ts in prior_attempt_timestamps if dhaka_date_of(ts) == today)
    return 1 <= done_today <= MAX_FREE_REDOS


async def consume_ai_quota_unless_redo(user_id: str, feature: str, prior_attempt_timestamps: list[float]) -> None:
    if is_free_redo(prior_attempt_timestamps):
        return
    await consume_ai_quota(user_id, feature)
