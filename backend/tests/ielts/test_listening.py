"""Tests for P3-04: IELTS Listening (4 sets x 40 Qs, all 10 Q-types, Content Loop proving lines, Mock plays-once)."""

import json
from pathlib import Path
import uuid
from fastapi.testclient import TestClient

from backend.main import app


ALL_OFFICIAL_LISTENING_TYPES = {
    "multiple_choice",
    "matching",
    "map_diagram_labelling",
    "form_completion",
    "note_completion",
    "table_completion",
    "flow_chart_completion",
    "summary_completion",
    "sentence_completion",
    "short_answer",
}


def test_all_four_listening_sets_content_integrity_and_all_question_types():
    data_dir = Path(__file__).resolve().parents[2] / "content" / "practice" / "listening"
    files = sorted(data_dir.glob("listen_set_*.json"))
    assert len(files) >= 4

    seen_types = set()
    for f in files:
        data = json.loads(f.read_text(encoding="utf-8"))
        parts = data["parts"]
        assert len(parts) == 4, f"{f.name} must have 4 parts"
        total_qs = 0
        for p_idx, part in enumerate(parts, start=1):
            assert part["part_number"] == p_idx
            full_script = " ".join(seg["line"] for seg in part["segments"])
            for q in part["questions"]:
                total_qs += 1
                seen_types.add(q["type"])
                # Verify proving_line is non-empty and its core snippet exists in script
                proving = q["proving_line"].strip().strip(".")
                snippet = proving.replace("...", "").strip()
                # Check longest continuous chunk (handles ellipsis cleanly)
                longest_chunk = max((c.strip() for c in proving.split("...") if c.strip()), key=len)
                assert longest_chunk in full_script, f"{f.name} {q['id']} proving chunk missing from script: {longest_chunk}"
                assert q.get("explanation"), f"{f.name} {q['id']} missing explanation"
        assert total_qs == 40, f"{f.name} must have 40 questions"

    missing = ALL_OFFICIAL_LISTENING_TYPES - seen_types
    assert not missing, f"Missing official IELTS Listening question types: {missing}"


def test_listening_routes_mock_plays_once_audio_chunks_and_grading(monkeypatch):
    monkeypatch.setenv("TEST_MODE", "true")
    client = TestClient(app)

    # 1. List sets
    list_res = client.get("/api/ielts-listening/tests")
    assert list_res.status_code == 200
    assert len(list_res.json()["tests"]) >= 4

    # 2. Fetch test in Mock mode (transcripts hidden) vs Learn mode (segments shown)
    mock_test = client.get("/api/ielts-listening/tests/listen_set_1?mode=mock")
    assert mock_test.status_code == 200
    assert mock_test.json()["plays_once_enforced"] is True
    assert "segments" not in mock_test.json()["parts"][0]
    assert mock_test.json()["parts"][0]["max_plays"] == 1

    learn_test = client.get("/api/ielts-listening/tests/listen_set_1?mode=learn")
    assert learn_test.status_code == 200
    assert "segments" in learn_test.json()["parts"][0]

    # 3. Mock plays-once enforcement via authenticated user
    auth_res = client.post("/api/auth/device", json={"device_id": f"lst-dev-{uuid.uuid4().hex[:8]}"})
    uid = auth_res.json()["user_id"]
    headers = {"Authorization": f"Bearer {auth_res.json()['token']}"}

    play1 = client.post("/api/ielts-listening/part-audio", headers=headers, json={
        "test_id": "listen_set_1",
        "part_number": 1,
        "mode": "mock",
    })
    assert play1.status_code == 200
    assert play1.headers["content-type"] == "audio/wav"
    assert play1.content[:4] == b"RIFF"

    play2 = client.post("/api/ielts-listening/part-audio", headers=headers, json={
        "test_id": "listen_set_1",
        "part_number": 1,
        "mode": "mock",
    })
    assert play2.status_code == 409

    # 4. Grading reveals full transcripts, proving lines, and approximate band
    raw_answers = json.loads(
        (Path(__file__).resolve().parents[2] / "content" / "practice" / "listening" / "listen_set_1.json").read_text(encoding="utf-8")
    )
    perfect = {
        q["id"]: q["answer"]
        for p in raw_answers["parts"]
        for q in p["questions"]
    }
    grade_res = client.post("/api/ielts-listening/grade", headers=headers, json={
        "test_id": "listen_set_1",
        "mode": "mock",
        "answers": perfect,
    })
    assert grade_res.status_code == 200
    rep = grade_res.json()["report"]
    assert rep["correct_count"] == 40
    assert rep["total_questions"] == 40
    assert rep["approximate_band"] == 9.0
    assert rep["is_approximate"] is True
    assert len(rep["transcripts"]) == 4

    att_res = client.get(f"/api/ielts-listening/attempts/{uid}", headers=headers)
    assert att_res.status_code == 200
    assert len(att_res.json()["attempts"]) == 1
