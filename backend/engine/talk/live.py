"""
Live turn: the low-latency conversation pipeline.

The old turn waited for everything (speech-to-text, the whole AI reply, the whole voice) before the character said a
word. Here the AI reply is streamed; as soon as the first sentence is complete it is sent to the voice, and each spoken
piece is published to every screen as its own timed segment while the rest is still being generated. The character
starts talking after roughly: speech-to-text + first sentence + its voice, instead of the full reply + all its voice.

The reply comes back "speech first": plain spoken text, then a line `###`, then a JSON line with the teaching notes
(correction, new words, mood). Works with any LLM provider; those that cannot stream simply produce one segment.
No routes and no storage here; the caller supplies `emit` (publish to watchers) and handles memory.
"""

import asyncio
import json
import logging
import re
import time
import uuid
from typing import Any, Awaitable, Callable, Optional

from backend.engine.talk.avatar import build_performance, now_ms
from backend.engine.talk.care import HELPLINE_LINE, care_instructions, detect_mood
from backend.engine.talk.characters import Character
from backend.engine.talk.correction import Correction, TurnResponse
from backend.engine.talk.level import estimate_level
from backend.engine.talk.memory import notes_prompt_block
from backend.engine.talk.safety import check_content_safety, get_redirect_message
from backend.engine.talk.voice import say as say_in_voice

logger = logging.getLogger("speakaboo.engine.live")

Emit = Callable[[dict[str, Any], Optional[list[bytes]]], Awaitable[Any]]

LEAD_MS = 350  # time for screens to receive a segment before it starts
FIRST_SEGMENT_MIN_CHARS = 18
SEPARATOR = "###"

SPEECH_FORMAT = """OUTPUT FORMAT (this is spoken aloud, so the words come first):
1. Write your spoken reply as plain text: 1-3 short sentences, natural speech, no emojis, no markdown, no lists.
2. Then a new line containing exactly: ###
3. Then ONE line of JSON: {"correction": {"original": "...", "better": "...", "reason_short": "..."} or null, "new_words": [], "mood": "ok" | "low" | "crisis"}
Set "mood" to how the learner seems right now. Never put the JSON before the spoken reply."""

_SENTENCE_END = re.compile(r"([.!?…])(\s+|$)")


def split_first_sentence(text: str) -> Optional[tuple[str, str]]:
    """(first sentence, rest) once a complete sentence of reasonable length is available, else None."""
    for m in _SENTENCE_END.finditer(text):
        if m.end() >= FIRST_SEGMENT_MIN_CHARS and m.group(2):
            return text[: m.end()].strip(), text[m.end():]
    return None


def split_rest(text: str, max_chars: int = 200) -> list[str]:
    """The rest of a reply in pieces of at most `max_chars` (the TTS limit), cut at sentence ends where possible."""
    text = text.strip()
    out: list[str] = []
    while len(text) > max_chars:
        cut = max(text.rfind(". ", 0, max_chars), text.rfind("! ", 0, max_chars), text.rfind("? ", 0, max_chars))
        cut = cut + 1 if cut > 0 else (text.rfind(" ", 0, max_chars) if text.rfind(" ", 0, max_chars) > 0 else max_chars)
        out.append(text[:cut].strip())
        text = text[cut:].strip()
    if text:
        out.append(text)
    return out


def parse_meta(raw: str) -> dict[str, Any]:
    try:
        start, end = raw.find("{"), raw.rfind("}")
        return json.loads(raw[start : end + 1]) if start >= 0 < end else {}
    except ValueError:
        logger.info("live turn: teaching notes were not valid JSON")
        return {}


def speech_messages(engine: Any, state: Any, character: Character, user_text: str, level: str, notes: list[str], follow_up: str, mood: str) -> list:
    msgs = engine._build_llm_messages(state, character, user_text, level)
    system = msgs[0].content
    cut = system.find("OUTPUT FORMAT:")
    if cut > 0:
        system = system[:cut]
    system += notes_prompt_block(notes, follow_up) + care_instructions(mood) + "\n" + SPEECH_FORMAT
    msgs[0].content = system
    return msgs


async def live_turn(
    engine: Any,
    state: Any,
    character: Character,
    audio: bytes,
    audio_format: str,
    emit: Emit,
    notes: Optional[list[str]] = None,
    follow_up: str = "",
) -> dict[str, Any]:
    """Run one turn and emit timed speech segments as they become ready. Returns a summary for the caller."""
    t0 = time.time()
    turn_id = uuid.uuid4().hex[:12]
    cursor = {"ms": 0}  # when the previous segment finishes (server clock)
    first_audio_ms: Optional[int] = None
    all_audio: list[bytes] = []
    tts_error: Optional[str] = None

    async def speak_segment(index: int, text: str, wav: Optional[bytes]) -> None:
        nonlocal first_audio_ms
        start = max(now_ms() + LEAD_MS, cursor["ms"])
        perf = build_performance(conversation_id=state.id, character_id=character.id, text=text, audio_chunks=[wav] if wav else [], kind="reply", start_at_ms=start, device_voice=character.device_voice)
        perf.update({"id": f"{turn_id}-{index}", "turn_id": turn_id, "segment": index})
        cursor["ms"] = start + perf["duration_ms"]
        if first_audio_ms is None:
            first_audio_ms = int((start - t0 * 1000))
        await emit({"type": "performance", **perf}, [wav] if wav else None)

    async def tts(text: str) -> Optional[bytes]:
        nonlocal tts_error
        try:
            return await say_in_voice(engine._tts, text, character.voice_id)
        except Exception as e:  # noqa: BLE001 - the words still show; the voice is a bonus
            tts_error = str(e)
            logger.error("live turn TTS failed: %s", e)
            return None

    async def say_lines(lines: list[str]) -> None:
        tasks = [asyncio.create_task(tts(x)) for x in lines]
        for i, (line, task) in enumerate(zip(lines, tasks)):
            wav = await task
            if wav:
                all_audio.append(wav)
            await speak_segment(i, line, wav)

    # 1. Hear
    try:
        heard = await engine._stt.transcribe(audio, format=audio_format)
    except Exception as e:  # noqa: BLE001
        logger.error("live turn STT failed: %s", e)
        await emit({"type": "turn_error", "turn_id": turn_id, "message": "I could not hear that. Please try again."}, None)
        return {"turn_id": turn_id, "error": "stt"}
    user_text = heard.text.strip()
    await emit({"type": "transcript", "turn_id": turn_id, "text": user_text}, None)

    if not user_text:
        line = "Sorry, I didn't catch that. Could you say it again?"
        await say_lines([line])
        await emit({"type": "turn_done", "turn_id": turn_id, "reply": line, "transcript": "", "ends_at_ms": cursor["ms"], "mood": "ok"}, None)
        return {"turn_id": turn_id, "reply": line, "user_text": "", "empty": True}

    # 2. Safety and care (a learner in crisis is answered with care, never with a canned redirect)
    mood = detect_mood(user_text)
    blocked = check_content_safety(user_text, is_user_message=True, age_band=state.age_band)
    if blocked and blocked != "self_harm":
        line = get_redirect_message(blocked, character_id=character.id)
        await say_lines([line])
        await emit({"type": "turn_done", "turn_id": turn_id, "reply": line, "transcript": user_text, "ends_at_ms": cursor["ms"], "mood": mood, "safety_blocked": True}, None)
        return {"turn_id": turn_id, "reply": line, "user_text": user_text, "safety_blocked": True, "mood": mood}
    if blocked == "self_harm":
        mood = "crisis"

    # 3. Think and speak at the same time
    state.user_transcripts.append(user_text)
    level = estimate_level(state.user_transcripts)
    messages = speech_messages(engine, state, character, user_text, level, notes or [], follow_up, mood)

    spoken = ""
    meta_raw = ""
    first_sent = False
    tts_tasks: list[asyncio.Task] = []
    pieces: list[str] = []

    async def producer() -> None:
        nonlocal spoken, meta_raw, first_sent
        buf = ""
        in_meta = False
        async for delta in engine._llm.chat_stream(messages=messages, max_tokens=320, temperature=0.75):
            if in_meta:
                meta_raw += delta
                continue
            buf += delta
            if SEPARATOR in buf:
                before, after = buf.split(SEPARATOR, 1)
                spoken += before
                meta_raw += after
                in_meta = True
                buf = ""
                continue
            if not first_sent:
                split = split_first_sentence(spoken + buf)
                if split:
                    first, rest = split
                    pieces.append(first)
                    tts_tasks.append(asyncio.create_task(tts(first)))
                    first_sent = True
                    spoken = first + " "
                    buf = rest
        spoken += buf
        rest_text = spoken[len(pieces[0]):] if pieces else spoken
        for chunk in split_rest(rest_text):
            pieces.append(chunk)
            tts_tasks.append(asyncio.create_task(tts(chunk)))

    try:
        await producer()
    except Exception as e:  # noqa: BLE001
        logger.error("live turn LLM failed: %s", e)
        for task in tts_tasks:
            task.cancel()
        await emit({"type": "turn_error", "turn_id": turn_id, "message": "Our AI is busy right now. Please say that again in a moment."}, None)
        return {"turn_id": turn_id, "error": "llm"}

    if mood == "crisis":  # always point to real people who can help
        pieces.append(HELPLINE_LINE)
        tts_tasks.append(asyncio.create_task(tts(HELPLINE_LINE)))

    for i, (text, task) in enumerate(zip(pieces, tts_tasks)):
        wav = await task
        if wav:
            all_audio.append(wav)
        await speak_segment(i, text, wav)

    meta = parse_meta(meta_raw)
    meta_mood = meta.get("mood") if meta.get("mood") in ("ok", "low", "crisis") else "ok"
    if mood == "ok":
        mood = meta_mood
    corr = meta.get("correction") if mood == "ok" else None  # never correct grammar while someone is upset
    correction = None
    if isinstance(corr, dict) and corr.get("original") and corr.get("better"):
        correction = Correction(original=str(corr["original"]), better=str(corr["better"]), reason_short=str(corr.get("reason_short", "")))
    reply = " ".join(p.strip() for p in pieces).strip() or "Tell me more!"
    response = TurnResponse(reply=reply, correction=correction, new_words=[str(w) for w in meta.get("new_words", []) if isinstance(w, str)][:5])
    cost = engine._finalize_turn_state(state=state, user_text=user_text, response=response, stt_seconds=heard.duration_seconds, llm_tokens_in=0, llm_tokens_out=len(spoken) // 4)

    await emit({
        "type": "turn_done", "turn_id": turn_id, "transcript": user_text, "reply": reply,
        "correction": correction.__dict__ if correction else None, "new_words": response.new_words, "mood": mood,
        "ends_at_ms": cursor["ms"], "first_audio_ms": first_audio_ms, "tts_error": tts_error,
    }, None)
    return {
        "turn_id": turn_id, "reply": reply, "user_text": user_text, "response": response, "mood": mood, "level": level,
        "stt_seconds": heard.duration_seconds, "audio": all_audio, "cost_usd": cost, "first_audio_ms": first_audio_ms,
        "latency_ms": (time.time() - t0) * 1000,
    }
