"""Progress routes: per-skill band trend built from real marked attempts (no invented numbers)."""

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends

from backend.engine.account.auth_token import get_current_user_id
from backend.repositories.sqlite_repo import dhaka_date_of
from backend.repositories import get_repository

router = APIRouter(prefix="/api/progress", tags=["progress"])


def summarize_trend(attempts: list[dict[str, Any]]) -> dict[str, Any]:
    """Group marked attempts by skill, oldest first, with first -> latest change."""
    skills: dict[str, dict[str, Any]] = {}
    for skill in ("speaking", "writing"):
        pts = sorted((a for a in attempts if a["skill"] == skill), key=lambda a: a["created_at"])
        points = [{"date": dhaka_date_of(a["created_at"]), "band": a["band"]} for a in pts]
        change = round(points[-1]["band"] - points[0]["band"], 1) if len(points) >= 2 else None
        skills[skill] = {
            "points": points,
            "latest": points[-1]["band"] if points else None,
            "change": change,
            "count": len(points),
        }
    return {"skills": skills, "note": "Estimates from AI marking against IELTS descriptors, not an official score."}


@router.get("/band-trend")
async def band_trend(user_id: str = Depends(get_current_user_id)):
    repo = await get_repository()
    return summarize_trend(await repo.list_marked_attempts(user_id, limit=200))
