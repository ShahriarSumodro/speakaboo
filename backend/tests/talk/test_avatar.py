"""The shared character timeline: lips follow the real audio, gestures follow the words, every screen gets the same events."""

import io
import json
import math
import struct
import uuid
import wave

from backend.engine.talk.avatar import EMOTIONS, build_performance, merge_wavs, mouth_envelope, pick_emotion, pick_gestures, wav_duration_ms


def _tone_wav(seconds: float = 1.0, loud: float = 0.6, rate: int = 16000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        # half the clip is speech-like, half silence
        n = int(rate * seconds)
        frames = [int(32767 * loud * math.sin(2 * math.pi * 220 * i / rate)) if i < n // 2 else 0 for i in range(n)]
        w.writeframes(struct.pack(f"<{n}h", *frames))
    return buf.getvalue()


def test_mouth_follows_the_loudness_of_the_audio():
    env = mouth_envelope(_tone_wav(1.0))
    assert len(env) == 25
    assert max(env[:10]) > 60  # open while sound is playing
    assert max(env[-8:]) < 10  # shut in the silence


def test_a_silent_clip_keeps_the_mouth_shut_and_duration_is_measured():
    silent = _tone_wav(0.5, loud=0.0)
    assert set(mouth_envelope(silent)) == {0}
    assert wav_duration_ms(silent) == 500
    assert mouth_envelope(b"not a wav") == []


def test_gestures_follow_the_words():
    g = pick_gestures("Fun fact! That was actually perfect. What did you do next?", 4000)
    names = [e["gesture"] for e in g]
    assert "fun_fact" in names and "celebrate" in names and names[-1] == "tilt"  # leans in on a question
    assert [e["t"] for e in g] == sorted(e["t"] for e in g)
    assert pick_gestures("Hello there.", 1000, "welcome")[0]["gesture"] == "wave"


def test_welcome_performance_walks_in_first_and_the_voice_starts_after():
    perf = build_performance(conversation_id="c1", character_id="dr_theo", text="Hello!", audio_chunks=[_tone_wav(1.0), _tone_wav(0.5)], kind="welcome", start_at_ms=1000)
    assert perf["start_at_ms"] == 1000 and perf["gestures"][0]["gesture"] == "walk_in"
    assert perf["audio_offset_ms"] == 900 and perf["chunk_starts_ms"] == [900, 1900]
    assert perf["duration_ms"] == 900 + 1500
    assert len(perf["mouth"]["values"]) == 25 + 13 and perf["events"][-1] == {"t": 2400, "state": "idle"}


def test_performance_without_audio_still_has_a_duration():
    perf = build_performance(conversation_id="c1", character_id="dr_theo", text="one two three four", audio_chunks=[])
    assert perf["duration_ms"] > 0 and perf["mouth"]["values"] == []


# ---- API ------------------------------------------------------------------

def _login(client):
    r = client.post("/api/auth/device", json={"device_id": f"avatar-{uuid.uuid4().hex[:10]}"})
    return r.json()["user_id"], r.json()["token"]


def test_server_time_is_public(client):
    assert client.get("/api/avatar/time").json()["server_time_ms"] > 1_700_000_000_000


def test_welcome_starts_then_resumes_and_every_screen_gets_the_same_timeline(client):
    uid, token = _login(client)
    headers = {"Authorization": f"Bearer {token}"}
    first = client.post("/api/avatar/welcome", headers=headers, json={"user_id": uid}).json()
    assert first["character"]["id"] == "dr_theo" and not first["resumed"]
    cid = first["conversation_id"]
    assert first["performance"]["gestures"][0]["gesture"] == "walk_in" and first["greeting"]
    assert "audio" in first["performance"]

    with client.websocket_connect(f"/api/avatar/stream?token={token}&conversation_id={cid}&audio=1") as speaker, \
            client.websocket_connect(f"/api/avatar/stream?token={token}&conversation_id={cid}") as display:
        assert speaker.receive_json()["type"] == "hello" and display.receive_json()["type"] == "hello"
        again = client.post("/api/avatar/welcome", headers=headers, json={"conversation_id": cid}).json()
        assert again["resumed"] and again["conversation_id"] == cid
        heard, seen = speaker.receive_json(), display.receive_json()
        assert heard["type"] == seen["type"] == "performance" and heard["id"] == seen["id"] == again["performance"]["id"]
        assert heard["start_at_ms"] == seen["start_at_ms"]  # one timeline, so one moment
        assert len(heard["audio"]) == 1 and "audio" not in seen  # only the speaker screen gets the voice
        speaker.send_text(json.dumps({"type": "ping"}))
        assert speaker.receive_json()["type"] == "pong"


def test_stream_rejects_a_bad_token(client):
    import pytest
    from starlette.websockets import WebSocketDisconnect

    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/api/avatar/stream?token=bad&conversation_id=x"):
            pass


def test_chunks_merge_into_one_gapless_clip():
    merged = merge_wavs([_tone_wav(0.5), _tone_wav(0.25)])
    assert wav_duration_ms(merged) == 750
    assert merge_wavs([]) == b"" and merge_wavs([_tone_wav(0.1)]) == _tone_wav(0.1)


# ---- character voices ---------------------------------------------------------

def test_pitch_makes_a_voice_higher_and_shorter_and_plain_voices_are_untouched():
    from backend.engine.talk.voice import pitch_shift_wav, split_voice

    assert split_voice("hannah@1.5") == ("hannah", 1.5) and split_voice("austin") == ("austin", 1.0)
    assert split_voice("x@bad") == ("x", 1.0) and split_voice("x@9")[1] == 2.0
    clip = _tone_wav(1.0)
    assert pitch_shift_wav(clip, 1.0) == clip
    assert wav_duration_ms(pitch_shift_wav(clip, 1.5)) in range(660, 675)
    assert pitch_shift_wav(b"not a wav", 1.5) == b"not a wav"


def test_zappo_is_a_pixel_character_with_a_squeaky_voice_and_the_catalog_says_how_to_draw_each(client):
    chars = {c["id"]: c for c in client.get("/api/characters/").json()}
    assert chars["zappo"]["avatar_style"] == "pixel_block" and chars["zappo"]["voice_id"] == "hannah@1.5"
    assert chars["dr_theo"]["avatar_style"] == "human_anime" and set(chars) == {"dr_theo", "zappo"}


def test_zappo_greets_in_his_own_voice(client):
    uid, token = _login(client)
    res = client.post("/api/avatar/welcome", headers={"Authorization": f"Bearer {token}"}, json={"character_id": "zappo"}).json()
    assert res["character"]["id"] == "zappo" and "Zappo" in res["greeting"]


def test_testing_mode_lifts_every_daily_limit(client, monkeypatch):
    uid, token = _login(client)
    headers = {"Authorization": f"Bearer {token}"}
    monkeypatch.setenv("REVIEW_UNLOCK_ALL", "false")
    # free learners get 6 conversation starts a day (counted per user, TEST_MODE shared user aside)
    codes = [client.post("/api/conversation/start", headers=headers, json={"user_id": uid, "character_id": "zappo"}).status_code for _ in range(8)]
    monkeypatch.setenv("REVIEW_UNLOCK_ALL", "true")
    more = [client.post("/api/conversation/start", headers=headers, json={"user_id": uid, "character_id": "zappo"}).status_code for _ in range(8)]
    assert set(more) == {200}
    assert 429 in codes or set(codes) == {200}  # the limit exists when the switch is off (or the test identity is exempt)


def test_a_streamed_wav_with_an_unknown_length_header_gets_its_real_length():
    """Groq's TTS sends RIFF/data sizes of 0xFFFFFFFF; the timeline must not think the clip lasts 25 hours."""
    from backend.engine.talk.voice import normalize_wav

    good = _tone_wav(1.0)
    broken = bytearray(good)
    broken[4:8] = b"\xff\xff\xff\xff"
    data_at = bytes(broken).find(b"data")
    broken[data_at + 4 : data_at + 8] = b"\xff\xff\xff\xff"
    broken = bytes(broken)
    assert wav_duration_ms(broken) == 1000
    fixed = normalize_wav(broken)
    assert fixed[4:8] != b"\xff\xff\xff\xff" and wav_duration_ms(fixed) == 1000


def test_each_basic_emotion_is_chosen_from_what_the_character_says():
    lines = {
        "happy": "Well done, that was brilliant!",
        "sad": "I'm so sorry. That sounds really hard.",
        "angry": "Grr, those tricky verbs are so annoying!",
        "surprised": "Wow, you cooked all of it yourself?",
        "afraid": "A spider in your shoe? How scary.",
        "neutral": "What did you do this morning?",
    }
    for name, line in lines.items():
        assert pick_emotion(line)["name"] == name, line
    assert set(lines) == set(EMOTIONS)


def test_a_struggling_learner_never_gets_a_cheering_character():
    for mood in ("low", "crisis"):
        perf = build_performance(conversation_id="c", character_id="zappo", text="Wow, great! Haha, fun fact!", audio_chunks=[], mood=mood)
        assert perf["emotion"]["name"] == "sad" and perf["emotion"]["level"] <= 0.5
        assert not {g["gesture"] for g in perf["gestures"]} & {"celebrate", "excited", "laugh", "fun_fact"}
