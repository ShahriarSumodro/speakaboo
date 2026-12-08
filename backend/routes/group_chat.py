"""Group chat routes (feature flag MULTI_CHARACTER_GROUP_CHAT; off by default)."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.config import load_settings
from backend.engine.talk import group_chat
from backend.engine.account.ai_quota import consume_ai_quota
from backend.engine.account.auth_token import get_current_user_id, verify_user_access
from backend.providers.base import ProviderError
from backend.providers.registry import get_ai_switchboard

router = APIRouter(prefix="/api/group", tags=["group-chat"])


def _require_enabled() -> None:
    if not load_settings().features.multi_character_group_chat:
        raise HTTPException(status_code=404, detail="Group chat is not available yet.")


class StartGroupRequest(BaseModel):
    character_ids: List[str] = Field(..., min_length=2, max_length=3)


class GroupTurnRequest(BaseModel):
    group_id: str
    text: str = Field(..., min_length=1, max_length=500)


@router.post("/start")
async def start_group_chat(req: StartGroupRequest, user_id: str = Depends(get_current_user_id)):
    _require_enabled()
    try:
        session = group_chat.start_group(user_id, req.character_ids)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="One of those characters does not exist.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "group_id": session.id,
        "characters": [
            {"id": c.id, "name": c.name, "voice_id": c.voice_id, "greeting": c.greeting} for c in session.characters
        ],
    }


@router.post("/turn")
async def group_turn(req: GroupTurnRequest, user_id: str = Depends(get_current_user_id)):
    _require_enabled()
    session = group_chat.get_group(req.group_id)
    if session is None:
        raise HTTPException(status_code=404, detail="This group chat has ended. Start a new one.")
    verify_user_access(user_id, session.user_id)
    # one LLM call per speaker, so charge one unit per speaker that will reply
    for _ in group_chat.choose_speakers(session, req.text):
        await consume_ai_quota(user_id, "quota_group_turn")
    try:
        replies = await group_chat.run_turn(get_ai_switchboard().brain, session, req.text)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail="The group is busy right now. Please try again shortly.") from exc
    return {"group_id": session.id, "replies": replies, "turns": session.turns}
