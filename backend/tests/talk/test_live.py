"""Live (low-latency) turns: speech starts after the first sentence; care mode; memory."""

import asyncio
import io
import json
import math
import struct
import uuid
import wave

from backend.engine.talk.care import HELPLINE_LINE, care_instructions, detect_mood
from backend.engine.talk.live import parse_meta, split_first_sentence, split_rest
from backend.engine.talk.memory import notes_prompt_block


def _wav(seconds=1.0, rate=16000):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        n = int(rate * seconds)
        w.writeframes(struct.pack(f"<{n}h", *[int(8000 * math.sin(2 * math.pi * 200 * i / rate)) for i in range(n)]))
    return buf.getvalue()


def test_first_sentence_is_cut_as_soon_as_it_is_complete():
    assert split_first_sentence("Oh wow") is None
    assert split_first_sentence("Hi.") is None  # too short to be worth a voice call on its own
    first, rest = split_first_sentence("That sounds amazing! What did you ")
    assert first == "That sounds amazing!" and rest == "What did you "
    assert split_first_sentence("That sounds amazing!") is None  # not finished until a space follows


def test_rest_is_cut_under_the_voice_limit_at_sentence_ends():
    long = "One two three four five. " * 20
    parts = split_rest(long)
    assert all(len(p) <= 200 for p in parts) and all(p.endswith(".") for p in parts)
    assert " ".join(parts).replace("  ", " ").strip() == long.strip()


def test_teaching_notes_after_the_separator_are_parsed_and_bad_json_is_ignored():
    assert parse_meta(' {"correction": null, "new_words": ["keen"], "mood": "ok"}')["new_words"] == ["keen"]
    assert parse_meta("not json") == {}


def test_mood_detection_and_care_rules():
    assert detect_mood("I want to kill myself") == "crisis"
    assert detect_mood("I feel so lonely these days") == "low"
    assert detect_mood("I played cricket today") == "ok"
    assert "No corrections" in care_instructions("low") and "helpline" in care_instructions("crisis")
    assert care_instructions("ok") == ""
    assert "Kaan Pete Roi" in HELPLINE_LINE and "999" in HELPLINE_LINE


def test_memory_block_is_empty_without_notes():
    assert notes_prompt_block([], "") == ""
    block = notes_prompt_block(["Studies physics at Dhaka College"], "the physics exam on Friday")
    assert "physics" in block and "Friday" in block


# ---- the full path over the shared stream -------------------------------------------

def _login(client):
    r = client.post("/api/auth/device", json={"device_id": f"live-{uuid.uuid4().hex[:10]}"})
    return r.json()["token"]


def _collect(ws, until="turn_done", limit=40):
    seen = []
    for _ in range(limit):
        m = ws.receive_json()
        seen.append(m)
        if m.get("type") in (until, "turn_error"):
            break
    return seen


def test_live_turn_streams_segments_to_every_screen_then_finishes(client):
    token = _login(client)
    h = {"Authorization": f"Bearer {token}"}
    cid = client.post("/api/avatar/welcome", headers=h, json={"character_id": "dr_theo"}).json()["conversation_id"]
    with client.websocket_connect(f"/api/avatar/stream?token={token}&conversation_id={cid}&audio=1") as ws:
        assert ws.receive_json()["type"] == "hello"
        res = client.post("/api/avatar/turn", headers=h, data={"conversation_id": cid, "audio_format": "wav"}, files={"audio": ("a.wav", _wav(), "audio/wav")})
        assert res.status_code == 202, res.text
        seen = _collect(ws)
    kinds = [m["type"] for m in seen]
    assert "transcript" in kinds and kinds[-1] == "turn_done", kinds
    segments = [m for m in seen if m["type"] == "performance"]
    assert segments, "the reply is spoken"
    starts = [s["start_at_ms"] for s in segments]
    assert starts == sorted(starts)  # segments play one after another
    done = seen[-1]
    assert done["reply"] and done["ends_at_ms"] >= starts[-1]


def test_live_turn_rejects_an_unknown_conversation(client):
    token = _login(client)
    res = client.post("/api/avatar/turn", headers={"Authorization": f"Bearer {token}"}, data={"conversation_id": "nope"}, files={"audio": ("a.wav", _wav(), "audio/wav")})
    assert res.status_code == 404


def test_voice_out_of_quota_fails_fast_and_lines_fall_back_to_the_device_voice(monkeypatch):
    from backend.engine.talk import voice
    from backend.engine.talk.avatar import build_performance
    from backend.providers.base import RateLimitError

    class Quota:
        calls = 0

        async def synthesize(self, text, voice_id):
            Quota.calls += 1
            raise RateLimitError("out of quota", provider="groq", retry_after=1560)

    monkeypatch.setattr(voice, "_voice_down_until", 0.0)
    import pytest
    with pytest.raises(voice.VoiceUnavailable):
        asyncio.run(voice.say(Quota(), "Hello there.", "daniel"))
    assert not voice.voice_available()
    with pytest.raises(voice.VoiceUnavailable):  # paused: does not even ask again
        asyncio.run(voice.say(Quota(), "Hello again.", "daniel"))
    assert Quota.calls == 1
    perf = build_performance(conversation_id="c", character_id="zappo", text="Zap!", audio_chunks=[], device_voice={"pitch": 1.8, "rate": 1.08})
    assert perf["voice_fallback"] is True and perf["device_voice"]["pitch"] == 1.8
    monkeypatch.setattr(voice, "_voice_down_until", 0.0)
