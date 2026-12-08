"""
Reliability, error reporting, and checkpoint resume routes for Speakaboo.
"""

from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.engine.account.auth_token import get_current_user_id, verify_user_access
from backend.engine.account.product_metrics import ALLOWED_EVENTS, clean_props, compute_metrics
from backend.engine.account.telemetry import telemetry
from backend.routes.owner import require_studio_owner
from backend.repositories import get_repository
from backend.repositories.sqlite_repo import BaseRepository

router = APIRouter(prefix="/api/reliability", tags=["reliability"])


class ClientErrorReportRequest(BaseModel):
    error_type: str = Field(..., min_length=1, max_length=120)
    message: str = Field(..., min_length=1, max_length=2000)
    stack_trace: str = ""
    context: str = ""


class ProductEvent(BaseModel):
    name: str = Field(..., min_length=1, max_length=40)
    props: Dict[str, Any] = {}


class EventBatchRequest(BaseModel):
    events: list[ProductEvent] = Field(..., max_length=50)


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


@router.post("/events")
async def record_product_events(
    request: EventBatchRequest,
    repo: BaseRepository = Depends(get_repository),
    current_user_id: str = Depends(get_current_user_id),
):
    """First-party product events (install/open/lesson/mark/paywall/purchase). Unknown names are dropped."""
    clean = [
        {"name": e.name, "props": clean_props(e.props)} for e in request.events if e.name in ALLOWED_EVENTS
    ]
    saved = await repo.record_events(current_user_id, clean) if clean else 0
    return {"status": "recorded", "saved": saved, "dropped": len(request.events) - len(clean)}


@router.get("/metrics")
async def product_metrics(
    days: int = 30,
    repo: BaseRepository = Depends(get_repository),
    _owner: str = Depends(require_studio_owner),
):
    """Owner dashboard numbers: D1/D7 retention, lessons, marks, paywall views, payments submitted."""
    from backend.repositories.sqlite_repo import dhaka_date_add, dhaka_today

    since = dhaka_date_add(-max(1, min(days, 120)))
    return compute_metrics(await repo.list_events(since), today=dhaka_today())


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
