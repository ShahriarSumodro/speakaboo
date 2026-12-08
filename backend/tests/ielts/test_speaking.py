"""Tests for P3-02: IELTS Speaking Parts 1-3, Learn vs Mock, 4-Criteria Honest Report, Compare Attempts & Mic Check."""

import base64
import struct
import uuid
from fastapi.testclient import TestClient

from backend.engine.ielts.speaking import analyze_mic_level
from backend.main import app


def test_mic_check_detects_silent_good_and_loud_clipping():
    quiet_pcm = struct.pack("<20h", *([10] * 20))
    quiet = analyze_mic_level(quiet_pcm)
    assert quiet["status"] == "too_quiet"
    assert quiet["ready"] is False

    good_pcm = struct.pack("<20h", *([2200, -2200] * 10))
    good = analyze_mic_level(good_pcm)
    assert good["status"] == "good"
    assert good["ready"] is True

    clip_pcm = struct.pack("<20h", *([32767, -32767] * 10))
    loud = analyze_mic_level(clip_pcm)
    assert loud["status"] == "clipping_or_loud"
    assert loud["ready"] is False


def test_speaking_learn_vs_mock_and_attempt_comparison(monkeypatch):
    monkeypatch.setenv("TEST_MODE", "true")
    client = TestClient(app)

    # 1. Speaking sets & read-aloud scripts exist with Part 2 60s/120s timing
    sets_res = client.get("/api/ielts-speaking/sets")
    assert sets_res.status_code == 200
    data = sets_res.json()
    assert len(data["sets"]) >= 4
    first_set = data["sets"][0]
    assert len(first_set["part1"]) >= 3
    assert first_set["part2"]["prep_seconds"] == 60
    assert first_set["part2"]["talk_max_seconds"] == 120
    assert len(first_set["part3"]) >= 3
    assert len(data["read_aloud_scripts"]) >= 2

    # 2. Learn mode allows "Stuck?" hints; Mock mode strictly forbids hints
    learn_hint = client.post("/api/ielts-speaking/hint", json={
        "set_id": first_set["id"],
        "part": "part2",
        "mode": "learn",
        "bangla_help_enabled": True,
    })
    assert learn_hint.status_code == 200
    assert learn_hint.json()["allowed"] is True
    assert len(learn_hint.json()["sentence_starters"]) >= 2

    mock_hint = client.post("/api/ielts-speaking/hint", json={
        "set_id": first_set["id"],
        "part": "part2",
        "mode": "mock",
    })
    assert mock_hint.status_code == 400

    # 3. Short / empty speech refuses score honestly
    short_eval = client.post("/api/ielts-speaking/evaluate", json={
        "set_id": first_set["id"],
        "part": "part2",
        "transcript": "I like reading.",
        "duration_seconds": 10.0,
    })
    assert short_eval.status_code == 200
    assert short_eval.json()["report"]["sufficient_evidence"] is False
    assert short_eval.json()["report"]["pronunciation_scored"] is False

    # 4. Two real attempts compare improvements cleanly
    auth_res = client.post("/api/auth/device", json={"device_id": f"spk-ielts-dev-{uuid.uuid4().hex[:8]}"})
    uid = auth_res.json()["user_id"]
    headers = {"Authorization": f"Bearer {auth_res.json()['token']}"}
    from tests.conftest import grant_test_pass
    grant_test_pass(client, uid, headers)

    attempt1 = client.post("/api/ielts-speaking/evaluate", headers=headers, json={
        "set_id": first_set["id"],
        "part": "part2",
        "mode": "mock",
        "prompt": first_set["part2"]["topic"],
        "transcript": (
            "I had a hard time learning to write clear reports for my college class last year. "
            "At first it was very slow for me. Then I started reading good examples every night "
            "and writing one small summary every day. Now I can write much better and faster."
        ),
        "duration_seconds": 55.0,
    })
    assert attempt1.status_code == 200
    r1 = attempt1.json()["report"]
    assert r1["sufficient_evidence"] is True
    assert r1["pronunciation_scored"] is False
    assert r1["criteria"]["pronunciation"]["scored"] is False
    assert r1["criteria"]["pronunciation"]["range_label"] == "Not scored"
    assert len(r1["criteria"]["fluency_and_coherence"]["evidence"]) >= 1
    assert 1 <= len(r1["fixes"]) <= 3
    assert len(r1["band8_sample"].split()) >= 30
    assert attempt1.json()["comparison"] is None

    attempt2 = client.post("/api/ielts-speaking/evaluate", headers=headers, json={
        "set_id": first_set["id"],
        "part": "part2",
        "mode": "learn",
        "prompt": first_set["part2"]["topic"],
        "transcript": (
            "I want to talk about improving analytical writing for university research last year. "
            "Initially, organizing complex arguments felt quite overwhelming because I lacked academic structure. "
            "However, once I began analyzing high-scoring essays each evening and practicing concise topic sentences, "
            "my coherence progressed steadily. Consequently, although academic writing still takes focus, "
            "I feel far more confident explaining complex trade-offs clearly."
        ),
        "duration_seconds": 65.0,
    })
    assert attempt2.status_code == 200
    cmp_res = attempt2.json()["comparison"]
    assert cmp_res is not None
    assert cmp_res["band_delta"] >= 0

    history_res = client.get(f"/api/ielts-speaking/attempts/{uid}", headers=headers)
    assert history_res.status_code == 200
    assert len(history_res.json()["attempts"]) == 2

    # 5. Real situation + Mic HTTP route
    sit_res = client.post("/api/ielts-speaking/real-situation", json={
        "situation": "Scholarship panel interview",
        "goal": "Speak clearly under follow-up questions",
    })
    assert sit_res.status_code == 200
    assert len(sit_res.json()["prompts"]) == 3

    good_b64 = base64.b64encode(struct.pack("<10h", *([2000, -2000] * 5))).decode("ascii")
    mic_res = client.post("/api/ielts-speaking/mic-check", json={"pcm16_base64": good_b64})
    assert mic_res.status_code == 200
    assert mic_res.json()["status"] == "good"
