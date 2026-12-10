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

import asyncio
import base64
import logging
import random
import time
from typing import Any, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

from backend.engine.account.auth_token import get_current_user_id, verify_device_token
from backend.engine.talk.avatar import hub, merge_wavs, now_ms, publish, publish_performance, publish_state
from backend.engine.talk.conversation import TurnResult
from backend.engine.talk.live import live_turn
from backend.engine.talk.memory import personal_greeting, update_notes
from backend.repositories import get_repository
from backend.engine.talk.characters import list_characters, load_character
from backend.engine.talk.wake import find_wake
from backend.providers.base import ProviderError
from backend.providers.registry import get_ai_switchboard
from backend.routes.conversation import StartConversationRequest, _check_entitlements_and_caps, _record_turn_metrics, get_engine, start_conversation

logger = logging.getLogger("speakaboo.routes.avatar")
router = APIRouter(prefix="/api/avatar", tags=["avatar"])

DEFAULT_CHARACTER = "dr_theo"
WELCOME_VOICE_BUDGET_S = 8.0  # never keep the learner looking at an empty room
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


class PracticeClass(BaseModel):
    """A finished class the learner wants to practise out loud with the character."""
    title: str = Field(max_length=120)
    can_do: list[str] = Field(default_factory=list, max_length=6)
    words: list[str] = Field(default_factory=list, max_length=8)


PRACTICE_LEADS = {"dr_theo": "Howdy, partner! Let's put today's class to work!", "zappo": "Zap-zap! Practice quest time!"}


def practice_greeting(character_id: str, practice: PracticeClass) -> str:
    """One short spoken line (the voice takes at most 200 characters) that names the class and the words to try."""
    lead = PRACTICE_LEADS.get(character_id, "Let's practise what you just learned!")
    words = [w.strip() for w in practice.words if w.strip()][:3]
    tail = f" Try to use: {', '.join(words)}." if words else ""
    line = f"{lead} Today was {practice.title.strip().rstrip('.')}.{tail} Ready? Tell me about it in your own words."
    return line if len(line) <= 200 else f"{lead} Let's practise: {practice.title.strip()[:70]}.{tail}"[:200]


class WelcomeRequest(BaseModel):
    user_id: str = ""
    character_id: str = DEFAULT_CHARACTER
    conversation_id: Optional[str] = None
    practice: Optional[PracticeClass] = None  # start a new conversation about this finished class
    wake: bool = False  # the learner called the character by name: answer with a short "I'm here" line instead of a greeting
    in_place: bool = False  # the character is already on screen (no walk-in)


@router.post("/welcome")
async def welcome(req: WelcomeRequest, current_user_id: str = Depends(get_current_user_id)) -> dict[str, Any]:
    """The character greets the learner as the app opens: a fresh hello, or a pick-up from the last chat."""
    engine = get_engine()
    character = load_character(req.character_id)
    existing = engine.get_conversation(req.conversation_id) if (req.conversation_id and not req.practice) else None
    if existing is not None and existing.user_id == current_user_id and existing.character_id == character.id:
        conversation_id = existing.id
        greeting = BACK_LINES[existing.turn_count % len(BACK_LINES)]
        resumed = True
    elif req.practice:
        # Practising a class: a fresh conversation whose goal is that class, using its key words.
        can_do = "; ".join(x.strip() for x in req.practice.can_do if x.strip())
        goal = f"Practise today's class '{req.practice.title.strip()}' out loud." + (f" By the end the learner can: {can_do}." if can_do else "")
        started = await start_conversation(
            StartConversationRequest(user_id=current_user_id, character_id=character.id, session_goal=goal[:300], target_words=[w.strip() for w in req.practice.words if w.strip()][:8]),
            current_user_id,
        )
        conversation_id, greeting, resumed = started.conversation_id, practice_greeting(character.id, req.practice), False
    else:
        started = await start_conversation(StartConversationRequest(user_id=current_user_id, character_id=character.id), current_user_id)
        conversation_id, greeting, resumed = started.conversation_id, started.greeting, False
    if req.wake and character.wake_replies:
        greeting = random.choice(character.wake_replies)
    elif req.practice:
        pass  # the greeting names the class: no "welcome back, how did X go" line over the top of it
    else:
        remembered = await (await get_repository()).get_learner_notes(current_user_id)
        if remembered and (remembered["notes"] or remembered["follow_up"]):
            try:  # a friend remembers: "Hi Rafi! How did the physics exam go?"
                personal = await asyncio.wait_for(personal_greeting(engine._llm, character, remembered["notes"], remembered["follow_up"], remembered.get("mood") or "ok"), timeout=5)
                greeting = personal or greeting
            except asyncio.TimeoutError:
                logger.info("personal greeting took too long; using the standard one")
    tts_error: Optional[str] = None
    chunks: list[bytes] = []
    try:
        chunks = await asyncio.wait_for(engine._synthesize_chunks(greeting, character.voice_id), timeout=WELCOME_VOICE_BUDGET_S)
    except (ProviderError, asyncio.TimeoutError, Exception) as e:  # the character still appears and moves; the learner reads the words
        logger.error("welcome TTS failed: %s", e)
        tts_error = "The voice is unavailable right now."
    perf = await publish_performance(conversation_id, character.id, greeting, chunks, kind="reply" if req.in_place else "welcome", device_voice=character.device_voice)
    return {
        "conversation_id": conversation_id,
        "character": {"id": character.id, "name": character.name, "tagline": character.tagline},
        "resumed": resumed,
        "greeting": greeting,
        "performance": {**perf, "audio": [base64.b64encode(merge_wavs(chunks)).decode()] if chunks else []},
        "tts_error": tts_error,
        "server_time_ms": now_ms(),
    }


_live_tasks: set = set()
MEMORY_EVERY_TURNS = 3
MOOD_RANK = ["ok", "low", "crisis"]
_worst_mood: dict[str, str] = {}  # conversation id -> worst mood seen in it (small: one short string per conversation)


async def _conversation_or_pick_up(conversation_id: str, user_id: str, character_id: str):
    """The conversation, or (after the server lost it) the same conversation picked up again.

    A restart (a deploy, a crash, a dev reload) loses the conversations held in memory; seen in a real test conversation:
    the next turn failed with "Conversation not found". When the app says which character it is talking to, carry on
    under the same id instead. Who the learner is survives in their notes; only the last few lines of this chat are lost.
    Conversation ids are random UUIDs, so one cannot be claimed by guessing; a conversation still in memory keeps its owner.
    """
    engine = get_engine()
    state = engine.get_conversation(conversation_id)
    if state is not None or not (conversation_id and character_id and user_id):
        return state
    try:
        load_character(character_id)
    except FileNotFoundError:
        return None
    await start_conversation(StartConversationRequest(user_id=user_id, character_id=character_id, conversation_id=conversation_id), user_id)
    logger.warning("conversation %s was not in memory (server restart?); picked it up again", conversation_id)
    return engine.get_conversation(conversation_id)


async def _run_live(conversation_id: str, user_id: str, character, audio: bytes, audio_format: str) -> None:
    engine = get_engine()
    state = engine.get_conversation(conversation_id)
    repo = await get_repository()
    remembered = await repo.get_learner_notes(user_id) or {"notes": [], "follow_up": "", "mood": ""}

    async def emit(message: dict, audio_chunks):
        await publish(conversation_id, message, audio_chunks)

    try:
        out = await live_turn(engine, state, character, audio, audio_format, emit, remembered["notes"], remembered["follow_up"],
                              session_mood=_worst_mood.get(conversation_id, "ok"))
    except Exception as e:  # noqa: BLE001 - tell every screen, never leave the character frozen
        logger.exception("live turn crashed: %s", e)
        await publish(conversation_id, {"type": "turn_error", "message": "Something went wrong. Please say that again."})
        return
    if out.get("error") or out.get("empty"):
        return
    if out.get("response") is not None:
        await _record_turn_metrics(state, TurnResult(
            conversation_id=conversation_id, turn_id=out["turn_id"], user_transcript=out["user_text"], response=out["response"],
            audio_chunks=out.get("audio", []), level=out.get("level", "intermediate"), stt_seconds=out.get("stt_seconds", 0.0),
            latency_ms=out.get("latency_ms", 0.0), cost_usd=out.get("cost_usd", 0.0),
        ))
    mood = out.get("mood", "ok")
    # Remember the worst mood of this conversation, not the last one: seen, a crisis at turn 2 was overwritten by "ok"
    # at turn 6, and the next day's greeting asked about studying instead of how they feel.
    worst = max(_worst_mood.get(conversation_id, "ok"), mood, key=MOOD_RANK.index)
    _worst_mood[conversation_id] = worst
    if state.turn_count % MEMORY_EVERY_TURNS == 0 or mood != "ok":
        recent = [("Learner" if m.role == "user" else character.name, m.content) for m in state.history[-12:]]
        updated = await update_notes(engine._llm, remembered["notes"], recent)
        if updated:
            await repo.save_learner_notes(user_id, updated["notes"], updated["follow_up"], worst)
            if updated["name"]:
                await repo.save_character_memory(user_id, character.id, learner_name=updated["name"])


@router.post("/turn", status_code=202)
async def live_turn_route(
    conversation_id: str = Form(...),
    audio: UploadFile = File(...),
    audio_format: str = Form("wav"),
    character_id: str = Form(""),
    current_user_id: str = Depends(get_current_user_id),
) -> dict[str, Any]:
    """Low-latency turn. Returns at once; the reply arrives over `WS /api/avatar/stream` as timed speech segments
    (`performance` messages), then `turn_done` (or `turn_error`). Every screen watching the conversation gets them."""
    engine = get_engine()
    state = await _conversation_or_pick_up(conversation_id, current_user_id, character_id)
    if state is None or state.user_id != current_user_id:
        raise HTTPException(status_code=404, detail="Conversation not found. Reopen the Talk screen.")
    character = load_character(state.character_id)
    await _check_entitlements_and_caps(state, character)
    data = await audio.read()
    if len(data) < 1000:
        raise HTTPException(status_code=400, detail="I did not hear anything. Try again.")
    await publish_state(conversation_id, "thinking")
    task = asyncio.create_task(_run_live(conversation_id, current_user_id, character, data, audio_format))
    _live_tasks.add(task)
    task.add_done_callback(_live_tasks.discard)
    return {"accepted": True}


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
async def avatar_stream(ws: WebSocket, token: str = Query(default=""), conversation_id: str = Query(default=""), audio: int = Query(default=0),
                        character_id: str = Query(default="")):
    try:
        user_id = verify_device_token(token)["sub"]
    except ValueError:
        await ws.close(code=4401, reason="invalid token")
        return
    try:
        state = await _conversation_or_pick_up(conversation_id, user_id, character_id)
    except HTTPException as e:  # e.g. a daily limit when the conversation has to be started again
        logger.info("stream: could not pick up conversation %s: %s", conversation_id, e.detail)
        state = None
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
