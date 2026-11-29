"""
Exams, Question Bank, Bookmarks, Mistake Queue & Progress Analytics Routes.
"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from backend.engine.auth_token import get_current_user_id, verify_user_access
from backend.routes.studio import get_content_store
from backend.engine.exams_and_progress import (
    build_my_mistakes,
    build_progress_analytics,
    evaluate_full_mock_scores,
    list_full_mocks,
    list_question_bank,
    list_section_mocks,
)
from backend.repositories import get_repository

router = APIRouter(prefix="/api/exams", tags=["exams-progress"])


class BookmarkCreateRequest(BaseModel):
    user_id: str
    item_id: str
    skill: str
    exam_type: str = "ielts_academic"
    question_type: str = ""
    title: str
    notes: str = ""


class ResolveMistakeRequest(BaseModel):
    user_id: str
    skill: str
    question_id: str
    resolved: bool = True


class FullMockScoreRequest(BaseModel):
    user_id: str
    mock_id: str
    listening_band: Optional[float] = None
    reading_band: Optional[float] = None
    writing_band: Optional[float] = None
    speaking_band: Optional[float] = None


@router.get("/question-bank")
async def get_question_bank(
    skill: Optional[str] = Query(default=None),
    exam_type: Optional[str] = Query(default=None),
    question_type: Optional[str] = Query(default=None),
    query: Optional[str] = Query(default=None),
    limit: int = Query(default=120, ge=1, le=400),
):
    """Filterable Question Bank across Listening, Reading, Writing, Speaking & Content Studio."""
    items = list_question_bank(
        skill=skill,
        exam_type=exam_type,
        question_type=question_type,
        query=query,
        content_store=get_content_store(),
        limit=limit,
    )
    return {"count": len(items), "items": items}


@router.get("/mocks")
async def get_mocks_catalog(exam_type: Optional[str] = Query(default=None)):
    """List 4+ Academic & 4+ General Full Mocks plus all Section Mocks."""
    return {
        "full_mocks": list_full_mocks(exam_type=exam_type),
        "section_mocks": list_section_mocks(exam_type=exam_type),
    }


@router.post("/full-mock/score")
async def submit_full_mock_score(
    req: FullMockScoreRequest,
    current_user: str = Depends(get_current_user_id),
):
    """Calculate and save official IELTS Overall Band Score (half-band rounded) from 4 skill sections."""
    verify_user_access(current_user, req.user_id)
    try:
        result = evaluate_full_mock_scores(
            mock_id=req.mock_id,
            listening_band=req.listening_band,
            reading_band=req.reading_band,
            writing_band=req.writing_band,
            speaking_band=req.speaking_band,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    repo = await get_repository()
    attempt_id = await repo.save_full_mock_attempt(
        user_id=req.user_id,
        mock_id=req.mock_id,
        exam_type=result["exam_type"],
        listening_band=req.listening_band,
        reading_band=req.reading_band,
        writing_band=req.writing_band,
        speaking_band=req.speaking_band,
        overall_band=result["overall_band"],
        is_complete=result["is_complete"],
        result_data=result,
    )
    return {"attempt_id": attempt_id, **result}


@router.get("/bookmarks/{user_id}")
async def get_bookmarks(
    user_id: str,
    skill: Optional[str] = Query(default=None),
    current_user: str = Depends(get_current_user_id),
):
    verify_user_access(current_user, user_id)
    repo = await get_repository()
    items = await repo.list_bookmarks(user_id=user_id, skill=skill)
    return {"user_id": user_id, "bookmarks": items}


@router.post("/bookmarks")
async def create_bookmark(
    req: BookmarkCreateRequest,
    current_user: str = Depends(get_current_user_id),
):
    verify_user_access(current_user, req.user_id)
    repo = await get_repository()
    return await repo.save_bookmark(
        user_id=req.user_id,
        item_id=req.item_id,
        skill=req.skill,
        exam_type=req.exam_type,
        question_type=req.question_type,
        title=req.title,
        notes=req.notes,
    )


@router.delete("/bookmarks/{user_id}/{item_id}")
async def delete_bookmark(
    user_id: str,
    item_id: str,
    current_user: str = Depends(get_current_user_id),
):
    verify_user_access(current_user, user_id)
    repo = await get_repository()
    deleted = await repo.delete_bookmark(user_id=user_id, item_id=item_id)
    return {"deleted": deleted, "item_id": item_id}


@router.get("/mistakes/{user_id}")
async def get_my_mistakes(
    user_id: str,
    current_user: str = Depends(get_current_user_id),
):
    """Aggregate real wrong Listening/Reading questions + Speaking/Writing error patterns."""
    verify_user_access(current_user, user_id)
    repo = await get_repository()
    listening_attempts = await repo.list_listening_attempts(user_id, limit=30)
    reading_attempts = await repo.list_reading_attempts(user_id, limit=30)
    mistake_logs = await repo.get_mistakes(user_id, limit=50)
    resolved = await repo.list_resolved_mistake_keys(user_id)
    mistakes = build_my_mistakes(
        listening_attempts=listening_attempts,
        reading_attempts=reading_attempts,
        mistake_logs=mistake_logs,
        resolved_keys=resolved,
    )
    return {"user_id": user_id, "count": len(mistakes), "mistakes": mistakes}


@router.post("/mistakes/resolve")
async def resolve_mistake(
    req: ResolveMistakeRequest,
    current_user: str = Depends(get_current_user_id),
):
    verify_user_access(current_user, req.user_id)
    repo = await get_repository()
    return await repo.set_exam_mistake_resolution(
        user_id=req.user_id,
        skill=req.skill,
        question_id=req.question_id,
        resolved=req.resolved,
    )


@router.get("/progress/{user_id}")
async def get_exam_progress(
    user_id: str,
    current_user: str = Depends(get_current_user_id),
):
    """Progress by skill, question type, error type, time, old-vs-new answers & Dhaka exam countdown."""
    verify_user_access(current_user, user_id)
    repo = await get_repository()
    profile = await repo.get_profile(user_id)
    progress = await repo.get_progress(user_id)
    listening_attempts = await repo.list_listening_attempts(user_id, limit=30)
    reading_attempts = await repo.list_reading_attempts(user_id, limit=30)
    writing_attempts = await repo.list_writing_attempts(user_id, limit=30)
    speaking_attempts = await repo.list_speaking_attempts(user_id, limit=30)
    full_mocks = await repo.list_full_mock_attempts(user_id, limit=20)
    mistake_logs = await repo.get_mistakes(user_id, limit=50)

    return build_progress_analytics(
        exam_date=profile.exam_date if profile else "",
        xp_total=progress.xp if progress else 0,
        streak_days=progress.current_streak if progress else 0,
        listening_attempts=listening_attempts,
        reading_attempts=reading_attempts,
        writing_attempts=writing_attempts,
        speaking_attempts=speaking_attempts,
        full_mocks=full_mocks,
        mistake_logs=mistake_logs,
    )
