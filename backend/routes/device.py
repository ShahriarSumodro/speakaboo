"""Physical device audio stream (ESP32-style speaker/mic): `WS /api/device/stream`.

The device is just another microphone and speaker. The phone (or app) starts a normal conversation
(`POST /api/conversation/start`) and gives the device its `conversation_id` and a bearer token.

Protocol (JSON text frames and binary frames):
  device -> server   {"type": "start"}                      push-to-talk pressed
  device -> server   <binary>  16 kHz mono signed-16-bit PCM chunks (little endian)
  device -> server   {"type": "end"}                        push-to-talk released: run the turn
  server -> device   {"type": "state", "state": "listening" | "thinking" | "speaking" | "idle"}
  server -> device   {"type": "transcript", "text": "..."}
  server -> device   {"type": "reply", "text": "...", "correction": {...} | null}
  server -> device   <binary>  one WAV chunk per frame (TTS, <= 200 chars of speech each), then {"type": "done"}
  server -> device   {"type": "error", "message": "..."}   the socket stays open for the next turn

Auth: `?token=<bearer>&conversation_id=<id>` (devices cannot always set headers). The same entitlement,
daily cap and safety rules as the phone apply because the turn goes through the same engine.
"""

import io
import json
import logging
import wave

from fastapi import APIRouter, HTTPException, Query, WebSocket, WebSocketDisconnect

from backend.engine.account.auth_token import verify_device_token
from backend.engine.talk.avatar import publish_performance, publish_state
from backend.engine.talk.characters import load_character
from backend.providers.base import ProviderError, RateLimitError
from backend.routes.conversation import _check_entitlements_and_caps, _record_turn_metrics, get_engine

logger = logging.getLogger("speakaboo.routes.device")
router = APIRouter(prefix="/api/device", tags=["device"])

SAMPLE_RATE = 16000
MAX_UTTERANCE_BYTES = 16000 * 2 * 60  # one minute of PCM16 mono
MIN_UTTERANCE_BYTES = 16000 * 2 // 4  # a quarter second


def pcm16_to_wav(pcm: bytes, sample_rate: int = SAMPLE_RATE) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        w.writeframes(pcm)
    return buf.getvalue()


async def _send_state(ws: WebSocket, state: str, conversation_id: str = "") -> None:
    if conversation_id and state != "speaking":
        await publish_state(conversation_id, state)  # other screens follow along
    await ws.send_json({"type": "state", "state": state})


@router.websocket("/stream")
async def device_stream(
    ws: WebSocket,
    token: str = Query(default=""),
    conversation_id: str = Query(default=""),
):
    try:
        user_id = verify_device_token(token)["sub"]
    except ValueError:
        await ws.close(code=4401, reason="invalid token")
        return
    engine = get_engine()
    state = engine.get_conversation(conversation_id)
    if state is None or state.user_id != user_id:
        await ws.close(code=4404, reason="unknown conversation")
        return
    try:
        character = load_character(state.character_id)
    except FileNotFoundError:
        await ws.close(code=4500, reason="character data missing")
        return

    await ws.accept()
    await _send_state(ws, "idle")
    pcm = bytearray()
    recording = False
    try:
        while True:
            message = await ws.receive()
            if message["type"] == "websocket.disconnect":
                return
            if message.get("bytes") is not None:
                if recording:
                    pcm.extend(message["bytes"])
                    if len(pcm) > MAX_UTTERANCE_BYTES:
                        recording = False
                        pcm.clear()
                        await ws.send_json({"type": "error", "message": "Utterance too long. Hold the button for under a minute."})
                        await _send_state(ws, "idle")
                continue
            text = message.get("text")
            if text is None:
                continue
            try:
                kind = json.loads(text).get("type")
            except ValueError:
                await ws.send_json({"type": "error", "message": "Frames must be JSON or binary PCM."})
                continue
            if kind == "start":
                pcm.clear()
                recording = True
                await _send_state(ws, "listening", state.id)
            elif kind == "end":
                recording = False
                audio = bytes(pcm)
                pcm.clear()
                if len(audio) < MIN_UTTERANCE_BYTES:
                    await ws.send_json({"type": "error", "message": "I did not hear anything. Try again."})
                    await _send_state(ws, "idle")
                    continue
                await _run_turn(ws, engine, state, character, audio)
    except WebSocketDisconnect:
        logger.info("device socket closed for user %s", user_id)


async def _run_turn(ws: WebSocket, engine, state, character, pcm: bytes) -> None:
    await _send_state(ws, "thinking", state.id)
    try:
        await _check_entitlements_and_caps(state, character)
        result = await engine.process_turn(
            conversation_id=state.id,
            audio=pcm16_to_wav(pcm),
            character=character,
            audio_format="wav",
        )
    except HTTPException as exc:  # trial over / daily cap reached
        await ws.send_json({"type": "error", "message": str(exc.detail)})
        await _send_state(ws, "idle", state.id)
        return
    except RateLimitError:
        await ws.send_json({"type": "error", "message": "Our AI is busy right now. Try again in a moment."})
        await _send_state(ws, "idle", state.id)
        return
    except ProviderError as exc:
        logger.error("device turn failed: %s", exc)
        await ws.send_json({"type": "error", "message": "Service temporarily unavailable. Try again."})
        await _send_state(ws, "idle", state.id)
        return

    await _record_turn_metrics(state, result)
    await ws.send_json({"type": "transcript", "text": result.user_transcript})
    await ws.send_json({
        "type": "reply",
        "text": result.response.reply,
        "correction": result.response.correction.__dict__ if result.response.correction else None,
    })
    # The device speaks; the phone and website animate the same timeline silently.
    await publish_performance(state.id, character.id, result.response.reply, result.audio_chunks, with_audio=False)
    await _send_state(ws, "speaking")
    for chunk in result.audio_chunks:
        await ws.send_bytes(chunk)
    await ws.send_json({"type": "done"})
    await _send_state(ws, "idle", state.id)
