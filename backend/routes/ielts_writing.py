"""
IELTS Writing Routes (Academic T1, General T1, Task 2, Line-by-line Fixes, Rewrite & Compare, 2x T2 Weighting).
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from backend.engine.account.auth_token import (
    get_current_user_id,
    get_optional_user_id,
    verify_user_access,
)
from backend.engine.ielts.writing import (
    compare_writing_attempts,
    evaluate_writing_combined,
    evaluate_writing_submission,
    list_writing_tasks,
)
from backend.engine.account.ai_quota import consume_ai_quota, consume_ai_quota_unless_redo
from backend.providers.registry import get_ai_switchboard
from backend.repositories import get_repository

router = APIRouter(prefix="/api/ielts-writing", tags=["ielts-writing"])


class EvaluateWritingRequest(BaseModel):
    user_id: Optional[str] = None
    task_id: str
    essay_text: str


class EvaluateCombinedWritingRequest(BaseModel):
    task1_id: str = "wt1_acad_chart"
    task1_text: str
    task2_id: str = "wt2_urban_housing_parks"
    task2_text: str


@router.get("/tasks")
async def get_writing_tasks(exam_type: Optional[str] = Query(default=None)):
    """Return Academic Task 1 (chart/process/map), General Task 1 (letters), and Task 2 tasks."""
    return {"tasks": list_writing_tasks(exam_type=exam_type)}


@router.post("/evaluate")
async def evaluate_writing(
    req: EvaluateWritingRequest,
    auth_user: str = Depends(get_current_user_id),
):
    """Evaluate Task 1 or Task 2 essay with 4 criteria, line fixes, Band 8 sample, and rewrite diff."""
    prior_marks = await (await get_repository()).list_writing_attempts(auth_user, task_id=req.task_id, limit=5)
    await consume_ai_quota_unless_redo(auth_user, "quota_writing_mark", [a["created_at"] for a in prior_marks])
    switchboard = get_ai_switchboard()
    report = await evaluate_writing_submission(
        task_id=req.task_id,
        essay_text=req.essay_text,
        brain_provider=switchboard.brain,
    )

    previous_attempt = None
    attempt_id = None
    target_user = auth_user or (req.user_id if req.user_id and auth_user == req.user_id else None)
    if target_user and report["sufficient_evidence"]:
        repo = await get_repository()
        user = await repo.get_user(target_user)
        if user:
            prior = await repo.list_writing_attempts(target_user, task_id=req.task_id, limit=1)
            if prior:
                previous_attempt = prior[0]
            attempt_id = await repo.save_writing_attempt(
                user_id=target_user,
                task_id=report["task_id"],
                task_number=report["task_number"],
                essay_text=req.essay_text,
                report=report,
            )

    comparison = compare_writing_attempts(report, previous_attempt)
    return {
        "attempt_id": attempt_id,
        "report": report,
        "comparison": comparison,
    }


@router.post("/evaluate-combined")
async def evaluate_combined_writing(
    req: EvaluateCombinedWritingRequest,
    auth_user: str = Depends(get_current_user_id),
):
    """Evaluate paired Task 1 + Task 2 submission with strict 2x Task 2 weighting."""
    await consume_ai_quota(auth_user, "quota_writing_mark")
    await consume_ai_quota(auth_user, "quota_writing_mark")
    switchboard = get_ai_switchboard()
    return await evaluate_writing_combined(
        task1_id=req.task1_id,
        task1_text=req.task1_text,
        task2_id=req.task2_id,
        task2_text=req.task2_text,
        brain_provider=switchboard.brain,
    )


@router.get("/attempts/{user_id}")
async def get_writing_attempts(
    user_id: str,
    task_id: Optional[str] = Query(default=None),
    current_user: str = Depends(get_current_user_id),
):
    """List previous Writing attempts for rewrite comparison."""
    verify_user_access(current_user, user_id)
    repo = await get_repository()
    attempts = await repo.list_writing_attempts(user_id=user_id, task_id=task_id)
    return {"user_id": user_id, "attempts": attempts}
