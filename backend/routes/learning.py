"""
Learning & Retention API routes.

Provides endpoints for progress (XP, streak), shadowing evaluation, the spaced-repetition
vocabulary notebook and referrals.
"""

from typing import List, Optional
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from pydantic import BaseModel

from backend.repositories import get_repository
from backend.repositories.sqlite_repo import BaseRepository
from backend.engine.account.auth_token import get_current_user_id, get_optional_user_id, verify_user_access
from backend.engine.progress.gamification import GamificationEngine
from backend.engine.talk.shadowing import ShadowingEngine
from backend.engine.progress.vocabulary import VocabularyEngine

router = APIRouter(prefix="/api/learning", tags=["learning"])

shadowing_engine = ShadowingEngine()


class ProgressResponse(BaseModel):
    user_id: str
    xp: int
    level: int
    current_streak: int
    longest_streak: int
    last_active_date: str
    streak_freeze_count: int


class ShadowingScriptResponse(BaseModel):
    id: str
    title: str
    target_text: str
    target_wpm: int
    difficulty: str


class ShadowingEvaluateRequest(BaseModel):
    user_id: Optional[str] = "anonymous"
    script_id: Optional[str] = None
    item_id: Optional[str] = None
    transcript: str
    duration_seconds: Optional[float] = None
    duration_sec: Optional[float] = None


class ShadowingEvaluateResponse(BaseModel):
    script_id: str
    transcript: str
    accuracy_score: float
    pace_wpm: float
    pace_score: float
    overall_score: float
    missed_words: List[str]
    added_words: List[str]
    xp_earned: int
    feedback: str = ""


class VocabularyItemResponse(BaseModel):
    id: str
    word_or_phrase: str
    context_sentence: str
    correction_notes: str
    box: int
    next_review_date: str
    times_reviewed: int


class AddWordRequest(BaseModel):
    word_or_phrase: str
    context_sentence: str = ""
    correction_notes: str = ""


class ReviewWordRequest(BaseModel):
    remembered: bool


# --- Progress & Gamification ---

@router.get("/progress/{user_id}", response_model=ProgressResponse)
async def get_progress(
    user_id: str,
    repo: BaseRepository = Depends(get_repository),
    current_user_id: str = Depends(get_current_user_id),
):
    """Get learner XP, level, and streak info."""
    verify_user_access(current_user_id, user_id)
    engine = GamificationEngine(repo)
    p = await engine.get_progress(user_id)
    return ProgressResponse(
        user_id=p.user_id,
        xp=p.xp,
        level=p.level,
        current_streak=p.current_streak,
        longest_streak=p.longest_streak,
        last_active_date=p.last_active_date,
        streak_freeze_count=p.streak_freeze_count,
    )


# --- Shadowing Mode ---

@router.get("/shadowing", response_model=List[ShadowingScriptResponse])
@router.get("/shadowing/scripts", response_model=List[ShadowingScriptResponse])
async def list_shadowing_scripts():
    """List original practice scripts for shadowing."""
    return [
        ShadowingScriptResponse(
            id=s.id,
            title=s.title,
            target_text=s.target_text,
            target_wpm=s.target_wpm,
            difficulty=s.difficulty,
        )
        for s in shadowing_engine.list_scripts()
    ]


SHADOWING_XP_ATTEMPTS_PER_SCRIPT_PER_DAY = 2  # a keen learner may repeat a script, but repeating one text all day is not a way to level up


async def _award_shadowing_xp(repo: BaseRepository, user_id: str, script_id: str, result) -> int:
    """XP for the first two attempts per script per day, and only for a real attempt (accuracy 30%+). Anonymous calls earn nothing."""
    if user_id == "anonymous":
        return 0
    attempts_today = await repo.log_shadowing_attempt(user_id, script_id, result.overall_score)
    if result.accuracy_score < 30.0 or attempts_today > SHADOWING_XP_ATTEMPTS_PER_SCRIPT_PER_DAY:
        return 0
    _, xp = await GamificationEngine(repo).on_shadowing_completed(user_id=user_id, accuracy_score=result.accuracy_score)
    return xp


@router.post("/shadowing/evaluate", response_model=ShadowingEvaluateResponse)
async def evaluate_shadowing(
    request: ShadowingEvaluateRequest,
    repo: BaseRepository = Depends(get_repository),
    current_user: Optional[str] = Depends(get_optional_user_id),
):
    """Evaluate shadowing attempt, score accuracy and pace, award XP."""
    target_script_id = request.script_id or request.item_id
    if not target_script_id:
        raise HTTPException(status_code=400, detail="script_id or item_id is required")

    duration = (
        request.duration_seconds
        if request.duration_seconds is not None
        else (request.duration_sec if request.duration_sec is not None else 1.0)
    )
    # Whose attempt this is comes from the sign-in, never from the request body (anyone could name any learner there).
    user_id = current_user or "anonymous"

    try:
        eval_result = shadowing_engine.evaluate(
            script_id=target_script_id,
            transcript=request.transcript,
            duration_seconds=duration,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    xp_earned = await _award_shadowing_xp(repo, user_id, target_script_id, eval_result)

    return ShadowingEvaluateResponse(
        script_id=eval_result.script_id,
        transcript=eval_result.transcript,
        accuracy_score=eval_result.accuracy_score,
        pace_wpm=eval_result.pace_wpm,
        pace_score=eval_result.pace_score,
        overall_score=eval_result.overall_score,
        missed_words=eval_result.missed_words,
        added_words=eval_result.added_words,
        xp_earned=xp_earned,
        feedback=eval_result.feedback,
    )


@router.post("/shadowing/evaluate-audio", response_model=ShadowingEvaluateResponse)
async def evaluate_shadowing_audio(
    audio: UploadFile = File(...),
    script_id: str = Form(...),
    duration_seconds: float = Form(1.0),
    audio_format: str = Form("wav"),
    repo: BaseRepository = Depends(get_repository),
    user_id: str = Depends(get_current_user_id),  # this spends real speech-recognition quota: signed-in learners only
):
    """Transcribe learner audio with real STT and evaluate against the shadowing script."""
    from backend.providers.registry import get_ai_switchboard
    from backend.engine.talk.safety import check_content_safety

    script = shadowing_engine.get_script(script_id)
    if not script:
        raise HTTPException(status_code=404, detail=f"Script not found: {script_id}")

    audio_bytes = await audio.read()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Empty audio file")

    board = get_ai_switchboard()
    try:
        stt_res = await board.ears.transcribe(audio_bytes, language="en", format=audio_format)
        transcript = stt_res.text.strip()
        real_duration = stt_res.duration_seconds if stt_res.duration_seconds > 0 else duration_seconds
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Speech recognition failed: {e}")

    # Safety check: reject unsafe speech with 0 score and gentle prompt
    blocked = check_content_safety(transcript, is_user_message=True, age_band="adult")
    if blocked:
        return ShadowingEvaluateResponse(
            script_id=script_id,
            transcript="",
            accuracy_score=0.0,
            pace_wpm=0.0,
            pace_score=0.0,
            overall_score=0.0,
            missed_words=[],
            added_words=[],
            xp_earned=0,
            feedback="Let's keep our practice kind and friendly! Please read the passage aloud.",
        )

    eval_result = shadowing_engine.evaluate(
        script_id=script_id,
        transcript=transcript,
        duration_seconds=max(1.0, real_duration),
    )

    xp_earned = await _award_shadowing_xp(repo, user_id, script_id, eval_result)

    return ShadowingEvaluateResponse(
        script_id=eval_result.script_id,
        transcript=eval_result.transcript,
        accuracy_score=eval_result.accuracy_score,
        pace_wpm=eval_result.pace_wpm,
        pace_score=eval_result.pace_score,
        overall_score=eval_result.overall_score,
        missed_words=eval_result.missed_words,
        added_words=eval_result.added_words,
        xp_earned=xp_earned,
        feedback=eval_result.feedback,
    )


# --- Vocabulary Notebook ---

@router.get("/vocabulary/{user_id}", response_model=List[VocabularyItemResponse])
async def get_vocabulary(
    user_id: str,
    repo: BaseRepository = Depends(get_repository),
    current_user_id: str = Depends(get_current_user_id),
):
    """Get user's vocabulary notebook items."""
    verify_user_access(current_user_id, user_id)
    engine = VocabularyEngine(repo)
    items = await engine.get_notebook(user_id)
    return [
        VocabularyItemResponse(
            id=i.id,
            word_or_phrase=i.word_or_phrase,
            context_sentence=i.context_sentence,
            correction_notes=i.correction_notes,
            box=i.box,
            next_review_date=i.next_review_date,
            times_reviewed=i.times_reviewed,
        )
        for i in items
    ]


@router.get("/vocabulary/{user_id}/due", response_model=List[VocabularyItemResponse])
async def get_due_vocabulary(
    user_id: str,
    repo: BaseRepository = Depends(get_repository),
    current_user_id: str = Depends(get_current_user_id),
):
    """Get vocabulary items due for review today."""
    verify_user_access(current_user_id, user_id)
    engine = VocabularyEngine(repo)
    items = await engine.get_due_words(user_id)
    return [
        VocabularyItemResponse(
            id=i.id,
            word_or_phrase=i.word_or_phrase,
            context_sentence=i.context_sentence,
            correction_notes=i.correction_notes,
            box=i.box,
            next_review_date=i.next_review_date,
            times_reviewed=i.times_reviewed,
        )
        for i in items
    ]


@router.post("/vocabulary/{user_id}", response_model=VocabularyItemResponse)
async def add_vocabulary_word(
    user_id: str,
    request: AddWordRequest,
    repo: BaseRepository = Depends(get_repository),
    current_user_id: str = Depends(get_current_user_id),
):
    """Manually add a word or phrase to the vocabulary notebook."""
    verify_user_access(current_user_id, user_id)
    engine = VocabularyEngine(repo)
    item = await engine.add_word(
        user_id=user_id,
        word_or_phrase=request.word_or_phrase,
        context_sentence=request.context_sentence,
        correction_notes=request.correction_notes,
    )
    return VocabularyItemResponse(
        id=item.id,
        word_or_phrase=item.word_or_phrase,
        context_sentence=item.context_sentence,
        correction_notes=item.correction_notes,
        box=item.box,
        next_review_date=item.next_review_date,
        times_reviewed=item.times_reviewed,
    )


@router.post("/vocabulary/{user_id}/review/{item_id}", response_model=VocabularyItemResponse)
async def review_vocabulary_word(
    user_id: str,
    item_id: str,
    request: ReviewWordRequest,
    repo: BaseRepository = Depends(get_repository),
    current_user_id: str = Depends(get_current_user_id),
):
    """Submit review result for a vocabulary item."""
    verify_user_access(current_user_id, user_id)
    engine = VocabularyEngine(repo)
    item = await engine.review_word(item_id, request.remembered)
    if not item:
        raise HTTPException(status_code=404, detail="Vocabulary item not found")

    return VocabularyItemResponse(
        id=item.id,
        word_or_phrase=item.word_or_phrase,
        context_sentence=item.context_sentence,
        correction_notes=item.correction_notes,
        box=item.box,
        next_review_date=item.next_review_date,
        times_reviewed=item.times_reviewed,
    )


# --- Referrals ---

class ClaimReferralRequest(BaseModel):
    referee_user_id: str
    referral_code: str


@router.get("/referral/{user_id}")
async def get_referral_info(
    user_id: str,
    repo: BaseRepository = Depends(get_repository),
    current_user_id: str = Depends(get_current_user_id),
):
    """Get shareable referral code and reward statistics."""
    verify_user_access(current_user_id, user_id)
    return await repo.get_referral_info(user_id)


@router.post("/referral/claim")
async def claim_referral_reward(
    request: ClaimReferralRequest,
    repo: BaseRepository = Depends(get_repository),
    current_user_id: str = Depends(get_current_user_id),
):
    """Claim a friend's referral code and award both users XP and streak freeze."""
    verify_user_access(current_user_id, request.referee_user_id)
    referrer = await repo.find_referrer_by_code(request.referral_code)
    if not referrer:
        raise HTTPException(status_code=404, detail="That referral code was not found.")
    if referrer == request.referee_user_id:
        raise HTTPException(status_code=400, detail="You cannot use your own referral code.")
    if not await repo.create_referral(referrer, request.referee_user_id):
        raise HTTPException(status_code=409, detail="You have already used a referral code.")
    return {
        "success": True,
        "message": "Code accepted! You and your friend both get a reward once you finish practice in 3 lessons.",
    }
