"""
Reliability, error reporting, and checkpoint resume routes for Speakaboo.
"""

from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.engine.auth_token import get_current_user_id, verify_user_access
from backend.engine.telemetry import telemetry
from backend.repositories import get_repository
from backend.repositories.sqlite_repo import BaseRepository

router = APIRouter(prefix="/api/reliability", tags=["reliability"])


class ClientErrorReportRequest(BaseModel):
    error_type: str = Field(..., min_length=1, max_length=120)
    message: str = Field(..., min_length=1, max_length=2000)
    stack_trace: str = ""
    context: str = ""


class CheckpointSaveRequest(BaseModel):
    session_kind: str = Field(..., min_length=1, max_length=64)  # e.g. writing_draft, reading_mock, speaking_part2
    session_key: str = Field(..., min_length=1, max_length=128)
    payload: Dict[str, Any] = {}


@router.post("/error-report")
async def report_client_error(
    request: ClientErrorReportRequest,
    current_user_id: str = Depends(get_current_user_id),
):
    """Record a non-fatal or fatal client error without storing personal audio/text."""
    report = telemetry.record_crash(
        error_type=request.error_type,
        message=request.message,
        stack_trace=request.stack_trace[:4000],
        user_id=current_user_id,
        endpoint=f"client:{request.context}" if request.context else "client",
    )
    return {"status": "recorded", "error_id": report.error_id}


@router.put("/checkpoint/{user_id}")
async def save_session_checkpoint(
    user_id: str,
    request: CheckpointSaveRequest,
    repo: BaseRepository = Depends(get_repository),
    current_user_id: str = Depends(get_current_user_id),
):
    """Persist draft/exam/session state so interrupted sessions can resume cleanly."""
    verify_user_access(current_user_id, user_id)
    saved = await repo.save_checkpoint(
        user_id=user_id,
        session_kind=request.session_kind,
        session_key=request.session_key,
        payload=request.payload,
    )
    return {"status": "saved", **saved}


@router.get("/checkpoint/{user_id}/{session_key}")
async def load_session_checkpoint(
    user_id: str,
    session_key: str,
    repo: BaseRepository = Depends(get_repository),
    current_user_id: str = Depends(get_current_user_id),
):
    """Load the latest saved checkpoint for a user and session key."""
    verify_user_access(current_user_id, user_id)
    data = await repo.get_checkpoint(user_id=user_id, session_key=session_key)
    if not data:
        raise HTTPException(status_code=404, detail="No checkpoint found")
    return data


@router.delete("/checkpoint/{user_id}/{session_key}")
async def clear_session_checkpoint(
    user_id: str,
    session_key: str,
    repo: BaseRepository = Depends(get_repository),
    current_user_id: str = Depends(get_current_user_id),
):
    """Delete a completed/discarded checkpoint."""
    verify_user_access(current_user_id, user_id)
    deleted = await repo.delete_checkpoint(user_id=user_id, session_key=session_key)
    return {"status": "cleared" if deleted else "not_found"}
