"""
IELTS Listening Routes (4 Parts, 40 Questions, Plays Once in Mock Mode, Multi-Voice Audio, Grading & Transcripts).
"""

from typing import Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field

from backend.engine.auth_token import (
    get_current_user_id,
    get_optional_user_id,
    verify_user_access,
)
from backend.engine.ielts_listening import (
    grade_listening_submission,
    list_listening_tests,
    load_listening_test,
    build_listening_part_audio,
)
from backend.providers.registry import get_ai_switchboard
from backend.repositories import get_repository

router = APIRouter(prefix="/api/ielts-listening", tags=["ielts-listening"])


class PartAudioRequest(BaseModel):
    user_id: Optional[str] = None
    test_id: str
    part_number: int = Field(..., ge=1, le=4)
    mode: str = "learn"


class GradeListeningRequest(BaseModel):
    user_id: Optional[str] = None
    test_id: str
    mode: str = "learn"
    answers: Dict[str, str] = Field(default_factory=dict)


@router.get("/tests")
async def get_listening_tests():
    """List all 4-part, 40-question IELTS Listening tests."""
    return {"tests": list_listening_tests()}


@router.get("/tests/{test_id}")
async def get_listening_test(
    test_id: str,
    mode: str = Query(default="learn"),
):
    """Fetch a 4-part 40-question Listening test (transcripts hidden in Mock mode until submission)."""
    test_obj = load_listening_test(test_id=test_id, mode=mode, include_transcript_and_answers=False)
    if not test_obj:
        raise HTTPException(status_code=404, detail=f"Listening test '{test_id}' not found")
    return test_obj


@router.post("/part-audio")
async def get_listening_part_audio(
    req: PartAudioRequest,
    auth_user: Optional[str] = Depends(get_optional_user_id),
):
    """Synthesize multi-voice dialogue audio for one part; enforces plays-once lock in Mock mode."""
    target_user = auth_user or req.user_id
    is_mock = req.mode.strip().lower() == "mock"

    if is_mock and target_user:
        repo = await get_repository()
        user = await repo.get_user(target_user)
        if user:
            plays = await repo.get_listening_play_count(target_user, req.test_id, req.part_number)
            if plays >= 1:
                raise HTTPException(
                    status_code=409,
                    detail="Part audio plays once only in Mock mode.",
                )
            await repo.increment_listening_play_count(target_user, req.test_id, req.part_number)

    switchboard = get_ai_switchboard()
    try:
        wav_path = await build_listening_part_audio(
            test_id=req.test_id,
            part_number=req.part_number,
            voice_provider=switchboard.voice,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Listening audio is not ready yet ({exc}). Run scripts/build_listening_audio.py or try again later.",
        ) from exc
    return Response(content=wav_path.read_bytes(), media_type="audio/wav")


@router.post("/grade")
async def grade_listening_test(
    req: GradeListeningRequest,
    auth_user: Optional[str] = Depends(get_optional_user_id),
):
    """Grade 40-question Listening submission and reveal full transcripts & proving-line explanations."""
    try:
        report = grade_listening_submission(test_id=req.test_id, answers=req.answers)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    target_user = auth_user or (req.user_id if req.user_id and auth_user == req.user_id else None)
    attempt_id = None
    if target_user:
        repo = await get_repository()
        user = await repo.get_user(target_user)
        if user:
            attempt_id = await repo.save_listening_attempt(
                user_id=target_user,
                test_id=req.test_id,
                mode=req.mode,
                answers=req.answers,
                report=report,
            )

    return {"attempt_id": attempt_id, "report": report}


@router.get("/attempts/{user_id}")
async def get_listening_attempts(
    user_id: str,
    test_id: Optional[str] = Query(default=None),
    current_user: str = Depends(get_current_user_id),
):
    """Return past IELTS Listening attempts."""
    verify_user_access(current_user, user_id)
    repo = await get_repository()
    attempts = await repo.list_listening_attempts(user_id=user_id, test_id=test_id)
    return {"user_id": user_id, "attempts": attempts}
