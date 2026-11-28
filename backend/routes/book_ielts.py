"""
IELTS Book, Error-Linked Grammar Path, 5-Word Vocabulary Loop + Reuse, and Pronunciation Ladder Routes.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from backend.engine.auth_token import (
    get_current_user_id,
    get_optional_user_id,
    verify_user_access,
)
from backend.engine.ielts_book import (
    VOCAB_LOOPS,
    build_user_grammar_path,
    get_book_catalog,
    verify_vocab_reuse,
)
from backend.models.learning import VocabularyItem
from backend.repositories import get_repository
from backend.repositories.sqlite_repo import dhaka_date_add

router = APIRouter(prefix="/api/book", tags=["book"])


class VocabReuseRequest(BaseModel):
    user_id: Optional[str] = None
    loop_id: str
    response_text: str = Field(..., min_length=1, max_length=1200)


@router.get("/catalog")
async def get_ielts_book_catalog(
    skill: Optional[str] = Query(default=None),
    bangla_help_enabled: bool = Query(default=True),
):
    """Return skill/question-type book lessons, 5-word Vocabulary Loops, and 6-step Pronunciation Ladder."""
    return get_book_catalog(skill=skill, bangla_help_enabled=bangla_help_enabled)


@router.get("/grammar/{user_id}")
async def get_personalized_grammar_path(
    user_id: str,
    bangla_help_enabled: bool = Query(default=True),
    current_user: str = Depends(get_current_user_id),
):
    """Build grammar lessons directly from the learner's own logged mistake history."""
    verify_user_access(current_user, user_id)
    repo = await get_repository()
    mistakes = await repo.get_mistakes(user_id, limit=25)
    return build_user_grammar_path(mistakes, bangla_help_enabled=bangla_help_enabled)


@router.post("/vocab-loop/reuse")
async def submit_vocab_loop_reuse(
    req: VocabReuseRequest,
    auth_user: Optional[str] = Depends(get_optional_user_id),
):
    """Verify learner reused target words naturally in speaking/writing and enroll in Leitner SRS."""
    eval_res = verify_vocab_reuse(req.loop_id, req.response_text)
    saved_to_srs = 0

    target_user = auth_user or (req.user_id if req.user_id and auth_user == req.user_id else None)
    if target_user and eval_res["passed"]:
        repo = await get_repository()
        user = await repo.get_user(target_user)
        if user:
            loop = next((v for v in VOCAB_LOOPS if v["id"] == req.loop_id), VOCAB_LOOPS[0])
            word_lookup = {w["word"].lower(): w for w in loop["words"]}
            next_review = dhaka_date_add(1)
            for reused_word in eval_res["reused_words"]:
                meta = word_lookup.get(reused_word, {})
                item = VocabularyItem(
                    user_id=target_user,
                    word_or_phrase=reused_word,
                    context_sentence=req.response_text[:280],
                    correction_notes=f"{meta.get('meaning_en', '')} | {meta.get('meaning_bn', '')}",
                    box=1,
                    next_review_date=next_review,
                )
                await repo.add_vocabulary(item)
                saved_to_srs += 1

    return {**eval_res, "saved_to_srs_count": saved_to_srs}
