"""
The animated character: one shared timeline for every screen.

  GET  /api/avatar/time                    server clock, so a screen can schedule events in server time
  POST /api/avatar/welcome                 open the app: start or resume the conversation; the character greets you
  WS   /api/avatar/stream?token&conversation_id[&audio=1]
        server -> screen  {"type": "performance", ...timeline..., "audio": [base64 WAV, ...]}   (audio only if audio=1)
        server -> screen  {"type": "state", "state": "listening" | "thinking" | ..., "at_ms": ...}

A phone, the website and a physical pixel display all subscribe to the same conversation, so they move and talk
together. The screen with `audio=1` is the one that plays the voice.
"""

import base64
import logging
import random
import time
from typing import Any, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

from backend.engine.account.auth_token import get_current_user_id, verify_device_token
from backend.engine.talk.avatar import hub, merge_wavs, now_ms, publish_performance
from backend.engine.talk.characters import list_characters, load_character
from backend.engine.talk.wake import find_wake
from backend.providers.base import ProviderError
from backend.providers.registry import get_ai_switchboard
from backend.routes.conversation import StartConversationRequest, get_engine, start_conversation

logger = logging.getLogger("speakaboo.routes.avatar")
router = APIRouter(prefix="/api/avatar", tags=["avatar"])

DEFAULT_CHARACTER = "dr_theo"
BACK_LINES = [
    "Oh, you're back! Okay, okay, tell me everything. What have you been up to?",
    "Hi again! Fun fact: talking every day is the fastest way to improve. So, how was your day?",
    "There you are! Hold on, let me guess. You have a story for me, don't you?",
]


class _Watcher:  # duck-typed by the hub: `.ws` and `.audio`
    def __init__(self, ws: WebSocket, audio: bool) -> None:
        self.ws = ws
        self.audio = audio


@router.get("/time")
async def server_time() -> dict[str, int]:
    return {"server_time_ms": now_ms()}


class WelcomeRequest(BaseModel):
    user_id: str = ""
    character_id: str = DEFAULT_CHARACTER
    conversation_id: Optional[str] = None
    wake: bool = False  # the learner called the character by name: answer with a short "I'm here" line instead of a greeting
    in_place: bool = False  # the character is already on screen (no walk-in)


@router.post("/welcome")
async def welcome(req: WelcomeRequest, current_user_id: str = Depends(get_current_user_id)) -> dict[str, Any]:
    """The character greets the learner as the app opens: a fresh hello, or a pick-up from the last chat."""
    engine = get_engine()
    character = load_character(req.character_id)
    existing = engine.get_conversation(req.conversation_id) if req.conversation_id else None
    if existing is not None and existing.user_id == current_user_id and existing.character_id == character.id:
        conversation_id = existing.id
        greeting = BACK_LINES[existing.turn_count % len(BACK_LINES)]
        resumed = True
    else:
        started = await start_conversation(StartConversationRequest(user_id=current_user_id, character_id=character.id), current_user_id)
        conversation_id, greeting, resumed = started.conversation_id, started.greeting, False
    if req.wake and character.wake_replies:
        greeting = random.choice(character.wake_replies)
    tts_error: Optional[str] = None
    chunks: list[bytes] = []
    try:
        chunks = await engine._synthesize_chunks(greeting, character.voice_id)
    except (ProviderError, Exception) as e:  # the character still appears and moves; the learner reads the words
        logger.error("welcome TTS failed: %s", e)
        tts_error = "The voice is unavailable right now."
    perf = await publish_performance(conversation_id, character.id, greeting, chunks, kind="reply" if req.in_place else "welcome")
    return {
        "conversation_id": conversation_id,
        "character": {"id": character.id, "name": character.name, "tagline": character.tagline},
        "resumed": resumed,
        "greeting": greeting,
        "performance": {**perf, "audio": [base64.b64encode(merge_wavs(chunks)).decode()] if chunks else []},
        "tts_error": tts_error,
        "server_time_ms": now_ms(),
    }


_wake_calls: dict[str, list[float]] = {}
WAKE_PER_MINUTE = 40
MAX_WAKE_BYTES = 600_000  # a few seconds of audio: this is for hearing a name, not for conversations


@router.post("/wake")
async def wake(
    audio: UploadFile = File(...),
    audio_format: str = Form("wav"),
    current_user_id: str = Depends(get_current_user_id),
) -> dict[str, Any]:
    """Was a character called by name? Transcribes a short clip and matches it against every character's wake words.

    Only the match is returned (the transcript is not stored). Used while "wake by name" is switched on in the app.
    """
    now = time.time()
    recent = [t for t in _wake_calls.get(current_user_id, []) if now - t < 60]
    if len(recent) >= WAKE_PER_MINUTE:
        raise HTTPException(status_code=429, detail="Too many wake checks. Please wait a moment.")
    _wake_calls[current_user_id] = recent + [now]
    data = await audio.read()
    if len(data) < 2000:
        return {"character_id": None, "transcript": ""}
    if len(data) > MAX_WAKE_BYTES:
        return {"character_id": None, "transcript": ""}  # too long to be a call
    try:
        result = await get_ai_switchboard().ears.transcribe(data, language="en", format=audio_format)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Speech recognition failed: {exc}") from exc
    text = result.text.strip()
    return {"character_id": find_wake(text, list_characters()), "transcript": text}


@router.websocket("/stream")
async def avatar_stream(ws: WebSocket, token: str = Query(default=""), conversation_id: str = Query(default=""), audio: int = Query(default=0)):
    try:
        user_id = verify_device_token(token)["sub"]
    except ValueError:
        await ws.close(code=4401, reason="invalid token")
        return
    state = get_engine().get_conversation(conversation_id)
    if state is None or state.user_id != user_id:
        await ws.close(code=4404, reason="unknown conversation")
        return
    await ws.accept()
    watcher = _Watcher(ws, bool(audio))
    hub.add(conversation_id, watcher)
    try:
        await ws.send_json({"type": "hello", "server_time_ms": now_ms(), "watchers": hub.watchers(conversation_id)})
        while True:
            message = await ws.receive()
            if message["type"] == "websocket.disconnect":
                return
            text = message.get("text")
            if text and '"ping"' in text:  # a screen measures the clock gap by pinging
                await ws.send_json({"type": "pong", "server_time_ms": now_ms()})
    except WebSocketDisconnect:
        pass
    finally:
        hub.remove(conversation_id, watcher)
