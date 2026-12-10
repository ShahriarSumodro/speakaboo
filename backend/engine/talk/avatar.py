"""
The character "brain" shared by every screen (phone, website, pixel display).

The server decides what the character does and when. A *performance* is one thing the character says: the audio,
a mouth-openness track measured from that very audio (so lips match the voice exactly), state changes and gestures,
all on one timeline in milliseconds from `start_at_ms` (server clock). Each screen plays the same timeline against
the server clock, so a phone and a physical display move and talk together.

Pure logic: no routes, no providers, no I/O.
"""

import array
import base64
import io
import logging
import re
import time
import uuid
import wave
from typing import Any, Optional

logger = logging.getLogger("speakaboo.engine.avatar")

MOUTH_FPS = 25
LEAD_MS = 500  # screens get this long to receive a performance and get ready before it starts

STATES = ("idle", "listening", "thinking", "speaking", "celebrating", "encouraging")
GESTURES = ("wave", "walk_in", "hold_on", "fun_fact", "excited", "celebrate", "sigh", "adjust_glasses", "adjust_tie", "laugh", "tilt", "nod")


def now_ms() -> int:
    return int(time.time() * 1000)


def wav_duration_ms(wav: bytes) -> int:
    """Length from the audio actually present, not the header (some services write "unknown length" there)."""
    try:
        with wave.open(io.BytesIO(wav)) as w:
            frame_bytes = max(1, w.getsampwidth() * w.getnchannels())
            data = w.readframes(w.getnframes())
            return int(1000 * (len(data) // frame_bytes) / max(1, w.getframerate()))
    except (wave.Error, EOFError):
        return 0


def merge_wavs(chunks: list[bytes]) -> bytes:
    """Join WAV chunks (same format) into one file, so a screen plays a single clip with no gaps between sentences."""
    if len(chunks) <= 1:
        return chunks[0] if chunks else b""
    out = io.BytesIO()
    params = None
    frames = []
    for c in chunks:
        try:
            with wave.open(io.BytesIO(c)) as w:
                if params is None:
                    params = w.getparams()
                elif (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (params.nchannels, params.sampwidth, params.framerate):
                    logger.warning("avatar: audio chunks differ in format; playing the first only")
                    break
                frames.append(w.readframes(w.getnframes()))
        except (wave.Error, EOFError):
            logger.warning("avatar: skipped an unreadable audio chunk")
    if params is None:
        return chunks[0]
    with wave.open(out, "wb") as w:
        w.setnchannels(params.nchannels)
        w.setsampwidth(params.sampwidth)
        w.setframerate(params.framerate)
        w.writeframes(b"".join(frames))
    return out.getvalue()


def mouth_envelope(wav: bytes, fps: int = MOUTH_FPS) -> list[int]:
    """Mouth openness 0-100 for every 1/fps second, from the loudness of the actual speech."""
    try:
        with wave.open(io.BytesIO(wav)) as w:
            if w.getsampwidth() != 2:
                return []
            rate, channels = w.getframerate(), w.getnchannels()
            raw = w.readframes(w.getnframes())
    except (wave.Error, EOFError):
        return []
    samples = array.array("h")
    samples.frombytes(raw[: len(raw) // 2 * 2])
    if channels > 1:
        samples = samples[::channels]
    window = max(1, rate // fps)
    rms: list[float] = []
    for i in range(0, len(samples), window):
        chunk = samples[i : i + window]
        if not chunk:
            break
        rms.append((sum(s * s for s in chunk) / len(chunk)) ** 0.5)
    if not rms or max(rms) < 40:  # silence (or a mock clip): the mouth stays shut
        return [0] * len(rms)
    top = sorted(rms)[int(len(rms) * 0.95) - 1] if len(rms) > 20 else max(rms)
    out: list[int] = []
    prev = 0.0
    for r in rms:
        target = min(1.0, (r / max(top, 1.0)) ** 0.8)
        prev = prev * 0.45 + target * 0.55  # smooth, so lips do not flicker
        out.append(int(round(prev * 100)))
    return out


_GESTURE_RULES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bfun fact\b", re.I), "fun_fact"),
    (re.compile(r"\bhold on\b", re.I), "hold_on"),
    (re.compile(r"\b(here'?s the thing|okay,? okay)\b", re.I), "hold_on"),
    (re.compile(r"\b(perfect|amazing|brilliant|well done|great job|excellent|fantastic|nailed it)\b", re.I), "celebrate"),
    (re.compile(r"\b(oh no|sorry|unfortunately|that'?s a shame)\b", re.I), "sigh"),
    (re.compile(r"\b(haha|funny|joke|laugh)\b", re.I), "laugh"),
    (re.compile(r"\b(hello|hi,? hi|welcome back|good (morning|afternoon|evening)|nice to (see|meet))\b", re.I), "wave"),
    (re.compile(r"\b(actually|technically|erm|um)\b", re.I), "adjust_glasses"),
    (re.compile(r"\b(i'?m (sheriff )?dusty|let me|sheriff on duty)\b", re.I), "adjust_tie"),
    (re.compile(r"\b(zap|level up|let'?s go|power up)\b", re.I), "excited"),
]


EMOTIONS = ("neutral", "happy", "sad", "angry", "surprised", "afraid")

# First match wins, so the more specific feelings come before plain happiness ("Oh no, how wonderful" is rare; "Wow, great" is surprise).
_EMOTION_RULES: list[tuple[re.Pattern[str], str, float]] = [
    (re.compile(r"\b(i'?m (so |really )?sorry|so sorry|sorry to hear|that'?s (really |so )?(hard|sad|tough)|that sounds (really |so )?(hard|sad|tough|lonely|painful|stressful)|i miss|that'?s a shame|unfortunately)\b", re.I), "sad", 0.8),
    (re.compile(r"\b(scary|scared|afraid|spooky|terrifying|frightening|yikes|eek)\b", re.I), "afraid", 0.85),
    (re.compile(r"\b(gr+|not fair|so unfair|how rude|how annoying|so annoying|so frustrating|that makes me (cross|angry|mad))\b", re.I), "angry", 0.75),
    (re.compile(r"\b(wow|whoa|really\?|no way|what\?|seriously|i can'?t believe|oh my|incredible|unbelievable)", re.I), "surprised", 0.85),
    (re.compile(r"\b(great|good job|well done|brilliant|amazing|perfect|excellent|fantastic|awesome|nice|love (it|that)|proud|happy|glad|yay|hooray|haha|fun fact|exciting|level up|welcome back)\b", re.I), "happy", 0.85),
]
_CHEERY_GESTURES = {"celebrate", "excited", "laugh", "fun_fact"}


def pick_emotion(text: str, mood: str = "ok") -> dict[str, Any]:
    """How the character feels while saying this line. A learner who is struggling gets a soft, concerned face, whatever the words."""
    if mood == "crisis":
        return {"name": "sad", "level": 0.4}
    if mood == "low":
        return {"name": "sad", "level": 0.5}
    for pattern, name, level in _EMOTION_RULES:
        if pattern.search(text):
            return {"name": name, "level": level}
    return {"name": "happy", "level": 0.3} if "!" in text else {"name": "neutral", "level": 0.0}


def pick_gestures(text: str, duration_ms: int, kind: str = "reply") -> list[dict[str, Any]]:
    """Timed gestures for a line: keyword-driven, placed where the words are in the sentence, plus a nod/tilt."""
    events: list[dict[str, Any]] = []
    n = max(1, len(text))
    used: set[str] = set()
    for pattern, gesture in _GESTURE_RULES:
        m = pattern.search(text)
        if m and gesture not in used:
            used.add(gesture)
            events.append({"t": int(duration_ms * m.start() / n), "gesture": gesture})
    if kind == "welcome" and "wave" not in used:
        events.insert(0, {"t": 0, "gesture": "wave"})
    if "!" in text and not used & {"celebrate", "excited", "fun_fact"}:
        events.append({"t": int(duration_ms * text.index("!") / n), "gesture": "excited"})
    if text.rstrip().endswith("?"):
        events.append({"t": max(0, duration_ms - 900), "gesture": "tilt"})  # leaning in: it is your turn to talk
    elif not events:
        events.append({"t": min(400, duration_ms // 3), "gesture": "nod"})
    events.sort(key=lambda e: e["t"])
    return events


def build_performance(
    *,
    conversation_id: str,
    character_id: str,
    text: str,
    audio_chunks: list[bytes],
    kind: str = "reply",
    start_at_ms: Optional[int] = None,
    device_voice: Optional[dict[str, float]] = None,
    mood: str = "ok",
) -> dict[str, Any]:
    """One timeline for everything the character does for one line of speech (audio chunks play back to back)."""
    mouth: list[int] = []
    duration = 0
    chunk_starts: list[int] = []
    for chunk in audio_chunks:
        chunk_starts.append(duration)
        env = mouth_envelope(chunk)
        mouth.extend(env)
        duration += wav_duration_ms(chunk)
    if not audio_chunks:  # no voice available: still move, using a reading-speed estimate (slower voice, longer line)
        rate = max(0.3, float((device_voice or {}).get("rate", 1.0) or 1.0))
        duration = int(len(text.split()) * 380 / rate)
    start = start_at_ms if start_at_ms is not None else now_ms() + LEAD_MS
    lead_in = 900 if kind == "welcome" else 0  # the welcome starts with the character walking in
    events = [{"t": 0, "state": "speaking"}, {"t": duration + lead_in, "state": "idle"}]
    gestures = pick_gestures(text, duration, kind)
    if mood != "ok":  # no cheering or laughing at someone who is struggling
        gestures = [g for g in gestures if g["gesture"] not in _CHEERY_GESTURES]
    if lead_in:
        gestures = [{"t": 0, "gesture": "walk_in"}] + [{"t": g["t"] + lead_in, "gesture": g["gesture"]} for g in gestures]
    perf: dict[str, Any] = {
        "id": uuid.uuid4().hex[:12],
        "conversation_id": conversation_id,
        "character_id": character_id,
        "kind": kind,
        "text": text,
        "start_at_ms": start,
        "audio_offset_ms": lead_in,  # when the voice starts, relative to start_at_ms
        "duration_ms": duration + lead_in,
        "chunk_starts_ms": [lead_in + s for s in chunk_starts],
        "events": events,
        "gestures": gestures,
        "emotion": pick_emotion(text, mood),
        "mouth": {"fps": MOUTH_FPS, "offset_ms": lead_in, "values": mouth},
    }
    if not audio_chunks:  # no server voice: the screen that speaks reads the words with the device's own voice
        perf["voice_fallback"] = True
        perf["device_voice"] = device_voice or {"pitch": 1.0, "rate": 1.0}
    return perf


def state_message(conversation_id: str, state: str) -> dict[str, Any]:
    """A live state change that is not part of a performance (the learner is talking, the character is thinking)."""
    return {"type": "state", "conversation_id": conversation_id, "state": state, "at_ms": now_ms()}


class AvatarHub:
    """Everyone watching one conversation (phone, website, physical display) receives the same messages."""

    def __init__(self) -> None:
        self._watchers: dict[str, set[Any]] = {}

    def watchers(self, conversation_id: str) -> int:
        return len(self._watchers.get(conversation_id, ()))

    def add(self, conversation_id: str, watcher: Any) -> None:
        self._watchers.setdefault(conversation_id, set()).add(watcher)

    def remove(self, conversation_id: str, watcher: Any) -> None:
        self._watchers.get(conversation_id, set()).discard(watcher)
        if not self._watchers.get(conversation_id):
            self._watchers.pop(conversation_id, None)

    def snapshot(self, conversation_id: str) -> list[Any]:
        return list(self._watchers.get(conversation_id, ()))


hub = AvatarHub()


async def publish(conversation_id: str, message: dict[str, Any], audio_chunks: Optional[list[bytes]] = None, with_audio: bool = True) -> int:
    """Send a message to everyone watching this conversation. Audio goes only to watchers that asked for it."""
    sent = 0
    audio_b64 = [base64.b64encode(merge_wavs(audio_chunks)).decode()] if audio_chunks and with_audio else []
    for w in hub.snapshot(conversation_id):
        payload = {**message, "audio": audio_b64} if (w.audio and audio_b64) else message
        try:
            await w.ws.send_json(payload)
            sent += 1
        except Exception as e:  # a closed screen must not break the others
            logger.info("dropping avatar watcher: %s", e)
            hub.remove(conversation_id, w)
    return sent


async def publish_state(conversation_id: str, state: str) -> None:
    await publish(conversation_id, state_message(conversation_id, state))


async def publish_performance(conversation_id: str, character_id: str, text: str, audio_chunks: list[bytes], kind: str = "reply", with_audio: bool = True, device_voice: Optional[dict[str, float]] = None) -> dict[str, Any]:
    """Build the shared timeline for one spoken line and send it to every screen watching the conversation."""
    perf = build_performance(conversation_id=conversation_id, character_id=character_id, text=text, audio_chunks=audio_chunks, kind=kind, device_voice=device_voice)
    await publish(conversation_id, {"type": "performance", **perf}, audio_chunks, with_audio)
    return perf
