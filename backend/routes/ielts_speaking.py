"""
IELTS Speaking Routes (Parts 1, 2, 3, Learn vs. Mock, Mic Check, Read-Aloud, Real Situation).
"""

import base64
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

from backend.engine.account.auth_token import (
    get_current_user_id,
    get_optional_user_id,
    verify_user_access,
)
from backend.engine.ielts.speaking import (
    READ_ALOUD_SCRIPTS,
    analyze_mic_level,
    build_real_situation_practice,
    compare_speaking_attempts,
    evaluate_speaking_attempt,
    get_speaking_sets,
    get_stuck_hint,
)
from backend.engine.account.ai_quota import consume_ai_quota, consume_ai_quota_unless_redo
from backend.providers.registry import get_ai_switchboard
from backend.repositories import get_repository

router = APIRouter(prefix="/api/ielts-speaking", tags=["ielts-speaking"])


class HintRequest(BaseModel):
    set_id: str = "spk_work_study_habits"
    part: str = "part2"
    mode: str = "learn"
    bangla_help_enabled: bool = True


class EvaluateSpeakingRequest(BaseModel):
    user_id: Optional[str] = None
    set_id: str = "spk_work_study_habits"
    part: str = "part2"
    mode: str = "learn"
    prompt: str = ""
    transcript: str = ""
    duration_seconds: float = Field(default=60.0, ge=1.0, le=300.0)


class RealSituationRequest(BaseModel):
    situation: str = Field(..., min_length=3, max_length=240)
    goal: str = ""
    bangla_help_enabled: bool = True


class MicCheckRequest(BaseModel):
    pcm16_base64: str = ""
    client_rms_db: Optional[float] = None


@router.get("/sets")
async def list_speaking_practice_sets():
    """Return all 3-part IELTS Speaking sets (Part 1, Part 2 cue card timers, Part 3) + read-aloud scripts."""
    return {
        "sets": get_speaking_sets(),
        "read_aloud_scripts": READ_ALOUD_SCRIPTS,
    }


@router.post("/hint")
async def fetch_speaking_hint(req: HintRequest):
    """Fetch 'Stuck?' scaffolding in Learn mode; rejects Mock mode cleanly."""
    res = get_stuck_hint(
        set_id=req.set_id,
        part=req.part,
        mode=req.mode,
        bangla_help_enabled=req.bangla_help_enabled,
    )
    if not res["allowed"]:
        raise HTTPException(status_code=400, detail=res["reason"])
    return res


@router.post("/transcribe")
async def transcribe_speaking_audio(
    audio: UploadFile = File(...),
    audio_format: str = Form("wav"),
    current_user: str = Depends(get_current_user_id),
):
    """Speech-to-text for an IELTS Speaking answer recorded on the phone (real STT, no mocks)."""
    await consume_ai_quota(current_user, "quota_speaking_stt")
    audio_bytes = await audio.read()
    if len(audio_bytes) < 2000:
        raise HTTPException(status_code=400, detail="Recording is empty or too short. Hold the mic and speak.")
    board = get_ai_switchboard()
    try:
        result = await board.ears.transcribe(audio_bytes, language="en", format=audio_format)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Speech recognition failed: {exc}") from exc
    return {"transcript": result.text.strip(), "duration_seconds": result.duration_seconds}


@router.post("/evaluate")
async def evaluate_speaking(
    req: EvaluateSpeakingRequest,
    auth_user: str = Depends(get_current_user_id),
):
    """Evaluate Speaking response, return 4-criteria report + Band 8 rewrite + attempt comparison."""
    prior_marks = await (await get_repository()).list_speaking_attempts(
        user_id=auth_user, set_id=req.set_id, part=req.part, limit=5
    )
    await consume_ai_quota_unless_redo(auth_user, "quota_speaking_mark", [a["created_at"] for a in prior_marks])
    switchboard = get_ai_switchboard()
    report = await evaluate_speaking_attempt(
        transcript=req.transcript,
        part=req.part,
        prompt=req.prompt,
        duration_seconds=req.duration_seconds,
        brain_provider=switchboard.brain,
    )

    previous_attempt = None
    attempt_id = None
    target_user = auth_user or (req.user_id if req.user_id and auth_user == req.user_id else None)
    if target_user and report["sufficient_evidence"]:
        repo = await get_repository()
        user = await repo.get_user(target_user)
        if user:
            prior_list = await repo.list_speaking_attempts(
                user_id=target_user,
                set_id=req.set_id,
                part=req.part,
                limit=1,
            )
            if prior_list:
                previous_attempt = prior_list[0]
            attempt_id = await repo.save_speaking_attempt(
                user_id=target_user,
                set_id=req.set_id,
                part=req.part,
                mode=req.mode,
                prompt=req.prompt,
                transcript=req.transcript,
                duration_seconds=req.duration_seconds,
                report=report,
            )

    comparison = compare_speaking_attempts(report, previous_attempt)
    return {
        "attempt_id": attempt_id,
        "report": report,
        "comparison": comparison,
    }


@router.get("/attempts/{user_id}")
async def get_speaking_attempts(
    user_id: str,
    set_id: Optional[str] = Query(default=None),
    part: Optional[str] = Query(default=None),
    current_user: str = Depends(get_current_user_id),
):
    """Return past IELTS Speaking attempts for history & 'compare attempts' view."""
    verify_user_access(current_user, user_id)
    repo = await get_repository()
    attempts = await repo.list_speaking_attempts(user_id=user_id, set_id=set_id, part=part)
    return {"user_id": user_id, "attempts": attempts}


@router.post("/real-situation")
async def create_real_situation_practice(req: RealSituationRequest):
    """Generate tailored speaking prompts & phrases for the user's real-life situation."""
    return build_real_situation_practice(
        situation=req.situation,
        goal=req.goal,
        bangla_help_enabled=req.bangla_help_enabled,
    )


@router.post("/mic-check")
async def check_microphone_level(req: MicCheckRequest):
    """Check mic PCM16 snippet or dBFS measurement for quietness, clipping, or noise."""
    pcm = b""
    if req.pcm16_base64:
        try:
            pcm = base64.b64decode(req.pcm16_base64)
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid base64 audio payload")
    return analyze_mic_level(pcm16_bytes=pcm, client_rms_db=req.client_rms_db)
