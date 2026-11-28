"""
Four-Skill Diagnostic & Adaptive Study Plan Routes (v4 Phase 3).

Supports "try before sign-up" guest preview + persistent authenticated user
progress, honest band ranges, and Asia/Dhaka exam-countdown study plans.
"""

from typing import Dict, Optional
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from backend.engine.auth_token import (
    get_current_user_id,
    get_optional_user_id,
    verify_user_access,
)
from backend.engine.diagnostic import (
    evaluate_four_skill_diagnostic,
    get_diagnostic_package,
    list_exam_tracks,
)
from backend.engine.study_plan import generate_study_plan
from backend.repositories import get_repository

router = APIRouter(tags=["diagnostic"])


class DiagnosticEvaluateRequest(BaseModel):
    user_id: Optional[str] = None
    exam_type: str = "ielts_academic"
    target_band: float = Field(default=8.0, ge=1.0, le=9.0)
    exam_date: str = ""
    daily_minutes: int = Field(default=30, ge=10, le=180)
    bangla_help_enabled: bool = True
    reading_answers: Dict[str, str] = Field(default_factory=dict)
    listening_answers: Dict[str, str] = Field(default_factory=dict)
    writing_text: str = ""
    speaking_transcript: str = ""
    speaking_duration_seconds: float = Field(default=25.0, ge=1.0, le=300.0)


class StudyTaskCompleteRequest(BaseModel):
    task_id: str = Field(..., min_length=1, max_length=100)


@router.get("/api/diagnostic/tracks")
async def get_exam_tracks():
    """Return data-driven exam tracks and daily time presets (public for onboarding & try-before-signup)."""
    return {
        "tracks": list_exam_tracks(),
        "daily_minute_presets": [15, 30, 45, 60],
        "target_band_options": [6.5, 7.0, 7.5, 8.0, 8.5],
    }


@router.get("/api/diagnostic/items")
async def get_diagnostic_items(exam_type: str = Query(default="ielts_academic")):
    """Return original 4-skill diagnostic prompts & questions (public for try-before-signup)."""
    return get_diagnostic_package(exam_type=exam_type, include_answers=False)


@router.post("/api/diagnostic/evaluate")
async def evaluate_diagnostic(
    req: DiagnosticEvaluateRequest,
    auth_user: Optional[str] = Depends(get_optional_user_id),
):
    """Evaluate 4-skill diagnostic submission and return band ranges + adaptive Today plan.

    Works both anonymously (try-before-signup guest preview) and for signed-in users
    (persisted in SQLite and reflected in their ongoing Study Plan).
    """
    diag_result = evaluate_four_skill_diagnostic(
        exam_type=req.exam_type,
        reading_answers=req.reading_answers,
        listening_answers=req.listening_answers,
        writing_text=req.writing_text,
        speaking_transcript=req.speaking_transcript,
        speaking_duration_seconds=req.speaking_duration_seconds,
    )

    persisted = False
    completed_ids: set[str] = set()
    mistakes_cats: list[str] = []

    target_user = auth_user or (req.user_id if req.user_id and auth_user == req.user_id else None)
    if target_user:
        repo = await get_repository()
        user = await repo.get_user(target_user)
        if user:
            await repo.save_diagnostic_result(target_user, diag_result["exam_type"], diag_result)
            persisted = True
            completed_ids = await repo.get_completed_study_tasks(target_user)
            top_mistakes = await repo.get_mistakes(target_user, limit=3)
            mistakes_cats = [m.category for m in top_mistakes if m.category]

    study_plan = generate_study_plan(
        user_id=target_user or "guest_preview",
        exam_type=diag_result["exam_type"],
        target_band=req.target_band,
        exam_date=req.exam_date,
        daily_minutes=req.daily_minutes,
        bangla_help_enabled=req.bangla_help_enabled,
        diagnostic_result=diag_result,
        completed_task_ids=completed_ids,
        mistake_categories=mistakes_cats,
    )

    return {
        "persisted": persisted,
        "diagnostic": diag_result,
        "study_plan": study_plan,
    }


@router.get("/api/study-plan/preview")
async def preview_study_plan(
    exam_type: str = Query(default="ielts_academic"),
    target_band: float = Query(default=8.0, ge=1.0, le=9.0),
    exam_date: str = Query(default=""),
    daily_minutes: int = Query(default=30, ge=10, le=180),
    bangla_help_enabled: bool = Query(default=True),
):
    """Preview Today's Study Plan before account creation (try-before-signup)."""
    return generate_study_plan(
        user_id="guest_preview",
        exam_type=exam_type,
        target_band=target_band,
        exam_date=exam_date,
        daily_minutes=daily_minutes,
        bangla_help_enabled=bangla_help_enabled,
    )


@router.get("/api/study-plan/today/{user_id}")
async def get_today_study_plan(
    user_id: str,
    current_user: str = Depends(get_current_user_id),
):
    """Return personalized adaptive 'Today' study plan for an authenticated learner."""
    verify_user_access(current_user, user_id)
    repo = await get_repository()
    profile = await repo.get_profile(user_id)
    latest_diag = await repo.get_latest_diagnostic(user_id)
    completed = await repo.get_completed_study_tasks(user_id)
    top_mistakes = await repo.get_mistakes(user_id, limit=3)
    mistakes_cats = [m.category for m in top_mistakes if m.category]

    return generate_study_plan(
        user_id=user_id,
        exam_type=profile.exam_type if profile else "ielts_academic",
        target_band=profile.target_band if profile else 8.0,
        exam_date=profile.exam_date if profile else "",
        daily_minutes=profile.daily_goal_minutes if profile else 30,
        bangla_help_enabled=profile.bangla_help_enabled if profile else True,
        diagnostic_result=latest_diag,
        completed_task_ids=completed,
        mistake_categories=mistakes_cats,
    )


@router.post("/api/study-plan/today/{user_id}/complete")
async def complete_today_study_task(
    user_id: str,
    req: StudyTaskCompleteRequest,
    current_user: str = Depends(get_current_user_id),
):
    """Mark one Today study-plan task complete and return the refreshed plan."""
    verify_user_access(current_user, user_id)
    repo = await get_repository()
    await repo.mark_study_task_completed(user_id, req.task_id)
    return await get_today_study_plan(user_id, current_user)
