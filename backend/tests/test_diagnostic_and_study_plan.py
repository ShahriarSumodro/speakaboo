"""Tests for P3-01: IELTS Band Math, 4-Skill Diagnostic, Try-Before-Signup, and Adaptive Study Plan."""

import pytest
from fastapi.testclient import TestClient

from backend.engine.ielts_band import (
    round_to_ielts_band,
    compute_overall_ielts_band,
    compute_writing_combined_band,
    convert_raw_score_to_band,
)
from backend.engine.diagnostic import evaluate_four_skill_diagnostic
from backend.engine.study_plan import generate_study_plan
from backend.main import app
from backend.repositories import get_repository
from backend.repositories.sqlite_repo import dhaka_date_add


def test_ielts_official_half_band_rounding():
    assert round_to_ielts_band(6.125) == 6.0
    assert round_to_ielts_band(6.25) == 6.5
    assert round_to_ielts_band(6.5) == 6.5
    assert round_to_ielts_band(6.75) == 7.0
    assert round_to_ielts_band(6.875) == 7.0
    assert compute_overall_ielts_band(6.5, 6.5, 5.0, 7.0) == 6.5  # mean = 6.25 -> 6.5
    assert compute_overall_ielts_band(6.5, 6.5, 5.5, 7.0) == 6.5  # mean = 6.375 -> 6.5
    assert compute_overall_ielts_band(6.5, 7.0, 6.5, 7.0) == 7.0  # mean = 6.75 -> 7.0
    assert compute_writing_combined_band(6.0, 7.5) == 7.0


def test_approximate_raw_score_conversion_distinguishes_general_and_academic():
    acad = convert_raw_score_to_band(30, 40, skill="reading", exam_type="ielts_academic")
    gen = convert_raw_score_to_band(30, 40, skill="reading", exam_type="ielts_general")
    assert acad.is_approximate is True
    assert gen.is_approximate is True
    assert acad.approximate_band == 7.0
    assert gen.approximate_band == 6.0


def test_diagnostic_honest_refusal_for_too_short_and_gibberish():
    short = evaluate_four_skill_diagnostic(
        writing_text="Too short answer.",
        speaking_transcript="Hello friend.",
    )
    assert short["skills"]["writing"]["sufficient_evidence"] is False
    assert short["skills"]["writing"]["band_low"] is None
    assert short["skills"]["speaking"]["sufficient_evidence"] is False
    assert short["skills"]["speaking"]["band_low"] is None
    assert short["pronunciation_scored"] is False

    spam = evaluate_four_skill_diagnostic(
        writing_text="test test test test test test test test test test test test test test test test test test test test test test test test test test",
        speaking_transcript="asdfgh qwert zxcvb mnbvc lkjh poiuyt fdsaz xcvbnm",
    )
    assert spam["skills"]["writing"]["sufficient_evidence"] is False
    assert spam["skills"]["speaking"]["sufficient_evidence"] is False


def test_diagnostic_full_four_skills_returns_band_ranges_and_weak_order():
    res = evaluate_four_skill_diagnostic(
        exam_type="ielts_academic",
        reading_answers={"r1": "FALSE", "r2": "To stop fine dust from blocking drainage gaps", "r3": "6"},
        listening_answers={"l1": "99", "l2": "00", "l3": "IT Support Room"},
        writing_text=(
            "Quiet libraries provide a structured atmosphere for intensive IELTS preparation because learners "
            "face fewer auditory distractions. Moreover, when students read complex academic articles silently, "
            "they retain detailed evidence much more reliably. Although group cafes feel energetic, excessive noise "
            "frequently slows analytical concentration."
        ),
        speaking_transcript=(
            "I am currently improving my formal presentation skills because university seminars require concise "
            "arguments and natural transitions between supporting points."
        ),
        speaking_duration_seconds=20.0,
    )
    assert res["overall_complete"] is True
    assert res["overall_band_low"] is not None
    assert res["overall_band_high"] is not None
    assert "-" in res["overall_range_label"]
    assert res["skills"]["reading"]["band_low"] >= 7.0
    assert res["skills"]["listening"]["band_low"] <= 4.0
    assert res["weak_skills"][0] == "listening"
    assert res["skills"]["speaking"]["pronunciation_scored"] is False


def test_study_plan_adapts_to_weak_skill_and_bangla_toggle():
    diag = {
        "overall_range_label": "5.5 - 6.5",
        "weak_skills": ["listening", "writing", "reading", "speaking"],
        "skills": {
            "listening": {"range_label": "4.5 - 5.5"},
            "writing": {"range_label": "5.5 - 6.0"},
        },
    }
    plan_bn = generate_study_plan(
        user_id="u1",
        exam_type="ielts_academic",
        target_band=8.0,
        exam_date=dhaka_date_add(10),
        daily_minutes=45,
        bangla_help_enabled=True,
        diagnostic_result=diag,
        mistake_categories=["article_usage"],
    )
    assert plan_bn["days_remaining"] == 10
    assert plan_bn["phase"] == "mock_sprint"
    assert plan_bn["today_tasks"][0]["skill"] == "listening"
    assert any(t["bangla_hint"] for t in plan_bn["today_tasks"])
    assert any("Article Usage" in t["title"] for t in plan_bn["today_tasks"])

    plan_en = generate_study_plan(
        user_id="u1",
        bangla_help_enabled=False,
        daily_minutes=30,
    )
    assert all(t["bangla_hint"] == "" for t in plan_en["today_tasks"])


def test_diagnostic_routes_try_before_signup_and_authenticated_persistence(monkeypatch):
    monkeypatch.setenv("TEST_MODE", "true")
    client = TestClient(app)

    # 1. Public tracks & diagnostic items work without signup/token
    tracks_res = client.get("/api/diagnostic/tracks")
    assert tracks_res.status_code == 200
    tracks = tracks_res.json()["tracks"]
    assert {t["id"] for t in tracks} == {"ielts_academic", "ielts_general"}

    items_res = client.get("/api/diagnostic/items?exam_type=ielts_general")
    assert items_res.status_code == 200
    pkg = items_res.json()
    assert "reading" in pkg and "listening" in pkg
    assert "answer" not in pkg["reading"]["questions"][0]

    # 2. Try-before-signup guest diagnostic evaluation works without token
    eval_guest = client.post("/api/diagnostic/evaluate", json={
        "exam_type": "ielts_general",
        "target_band": 7.5,
        "daily_minutes": 30,
        "bangla_help_enabled": True,
        "reading_answers": {"r1": "FALSE", "r2": "Behind the Central Park Tennis Courts", "r3": "parent"},
        "listening_answers": {"l1": "19", "l2": "48", "l3": "Free (no extra charge)"},
        "writing_text": (
            "My neighborhood offers quiet, affordable guest houses along Banani Road near the main park. "
            "Additionally, taking the metro rail makes commuting very reliable, safe, and predictable during "
            "busy weekday mornings before any interview."
        ),
        "speaking_transcript": "I am practicing clear workplace communication so I can explain technical plans concisely in team meetings.",
    })
    assert eval_guest.status_code == 200
    body = eval_guest.json()
    assert body["persisted"] is False
    assert body["diagnostic"]["overall_complete"] is True
    assert body["study_plan"]["user_id"] == "guest_preview"

    # 3. Signed-in learner diagnostic persists & updates Today study plan completion
    auth_res = client.post("/api/auth/device", json={"device_id": "diag-test-dev-1"})
    assert auth_res.status_code == 200
    uid = auth_res.json()["user_id"]
    token = auth_res.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    eval_auth = client.post("/api/diagnostic/evaluate", headers=headers, json={
        "exam_type": "ielts_academic",
        "target_band": 8.0,
        "exam_date": dhaka_date_add(20),
        "daily_minutes": 45,
        "bangla_help_enabled": False,
        "reading_answers": {"r1": "FALSE", "r2": "To stop fine dust from blocking drainage gaps", "r3": "6"},
        "listening_answers": {"l1": "3", "l2": "99", "l3": "Media Desk downstairs"},
        "writing_text": "Although cafes encourage discussion, libraries guarantee quiet focus because noise remains minimal throughout intensive reading tasks.",
        "speaking_transcript": "I am building structured storytelling habits for IELTS Part two cue cards by timing myself daily.",
    })
    assert eval_auth.status_code == 200
    assert eval_auth.json()["persisted"] is True

    today_res = client.get(f"/api/study-plan/today/{uid}", headers=headers)
    assert today_res.status_code == 200
    today_plan = today_res.json()
    first_task_id = today_plan["today_tasks"][0]["id"]

    done_res = client.post(
        f"/api/study-plan/today/{uid}/complete",
        headers=headers,
        json={"task_id": first_task_id},
    )
    assert done_res.status_code == 200
    assert done_res.json()["completed_count"] >= 1
    assert any(t["id"] == first_task_id and t["completed"] for t in done_res.json()["today_tasks"])

    # 4. Delete-my-data purges diagnostic_results & study_plan_progress cleanly
    del_res = client.delete(f"/api/privacy/user/{uid}", headers=headers)
    assert del_res.status_code == 200
