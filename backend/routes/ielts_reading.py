"""
IELTS Reading Routes (Academic & General, 40 Qs, 60 Min, Highlighting/Notes & Proving-Sentence Grading).
"""

from typing import Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from backend.engine.account.auth_token import (
    get_current_user_id,
    get_optional_user_id,
    verify_user_access,
)
from backend.engine.ielts.reading import (
    grade_reading_submission,
    list_reading_tests,
    load_reading_test,
)
from backend.repositories import get_repository

router = APIRouter(prefix="/api/ielts-reading", tags=["ielts-reading"])


class GradeReadingRequest(BaseModel):
    user_id: Optional[str] = None
    test_id: str
    mode: str = "learn"
    answers: Dict[str, str] = Field(default_factory=dict)


class CreateAnnotationRequest(BaseModel):
    user_id: str
    test_id: str
    passage_id: str
    quote_text: str = Field(..., min_length=1, max_length=600)
    note_text: str = ""
    color: str = "yellow"


@router.get("/tests")
async def get_reading_tests(exam_type: Optional[str] = Query(default=None)):
    """List Academic & General 40-question IELTS Reading tests."""
    return {"tests": list_reading_tests(exam_type=exam_type)}


@router.get("/tests/{test_id}")
async def get_reading_test(test_id: str):
    """Fetch full 3-passage 40-question Reading paper with 60m timer."""
    paper = load_reading_test(test_id=test_id, include_answers=False)
    if not paper:
        raise HTTPException(status_code=404, detail=f"Reading test '{test_id}' not found")
    return paper


@router.post("/grade")
async def grade_reading_test(
    req: GradeReadingRequest,
    auth_user: Optional[str] = Depends(get_optional_user_id),
):
    """Grade Reading answers and return approximate Academic/General band + proving sentences."""
    try:
        report = grade_reading_submission(test_id=req.test_id, answers=req.answers)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    target_user = auth_user or (req.user_id if req.user_id and auth_user == req.user_id else None)
    attempt_id = None
    if target_user:
        repo = await get_repository()
        user = await repo.get_user(target_user)
        if user:
            attempt_id = await repo.save_reading_attempt(
                user_id=target_user,
                test_id=req.test_id,
                exam_type=report["exam_type"],
                mode=req.mode,
                answers=req.answers,
                report=report,
            )

    return {"attempt_id": attempt_id, "report": report}


@router.get("/attempts/{user_id}")
async def get_reading_attempts(
    user_id: str,
    test_id: Optional[str] = Query(default=None),
    current_user: str = Depends(get_current_user_id),
):
    """List past IELTS Reading attempts."""
    verify_user_access(current_user, user_id)
    repo = await get_repository()
    attempts = await repo.list_reading_attempts(user_id=user_id, test_id=test_id)
    return {"user_id": user_id, "attempts": attempts}


@router.post("/annotations")
async def save_reading_annotation(
    req: CreateAnnotationRequest,
    current_user: str = Depends(get_current_user_id),
):
    """Save a passage highlight or learner note for a Reading paper."""
    verify_user_access(current_user, req.user_id)
    repo = await get_repository()
    ann = await repo.save_reading_annotation(
        user_id=req.user_id,
        test_id=req.test_id,
        passage_id=req.passage_id,
        quote_text=req.quote_text,
        note_text=req.note_text,
        color=req.color,
    )
    return ann


@router.get("/annotations/{user_id}/{test_id}")
async def get_reading_annotations(
    user_id: str,
    test_id: str,
    current_user: str = Depends(get_current_user_id),
):
    """Fetch learner highlights and notes for a Reading paper."""
    verify_user_access(current_user, user_id)
    repo = await get_repository()
    items = await repo.list_reading_annotations(user_id=user_id, test_id=test_id)
    return {"annotations": items}


@router.delete("/annotations/{annotation_id}")
async def delete_reading_annotation(
    annotation_id: str,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user_id),
):
    """Remove a passage highlight/note."""
    verify_user_access(current_user, user_id)
    repo = await get_repository()
    deleted = await repo.delete_reading_annotation(user_id=user_id, annotation_id=annotation_id)
    return {"deleted": deleted}
