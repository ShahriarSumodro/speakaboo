import json
import os
import sys
import uuid

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

from fastapi.testclient import TestClient
from backend.engine.talk.characters import CHARACTERS_DIR, build_system_prompt, list_characters, load_character
from backend.main import app


def test_examiner_coach_friend_mascot_memory_and_zero_code_fourth_character():
    # 1. Core 3 characters + onboarding mascot all loaded dynamically from JSON
    chars = list_characters(include_mascot=True)
    by_id = {c.id: c for c in chars}
    assert {"examiner_tariq", "professor_anika", "dhaka_detective", "speakaboo_mascot"}.issubset(by_id.keys())
    assert len(list_characters()) == 7

    # Examiner neutrality & Coach/Practice Friend roles
    examiner = by_id["examiner_tariq"]
    assert examiner.role == "examiner"
    ex_prompt = build_system_prompt(examiner, practice_mode="mock", target_words=["mitigate"])
    assert "no jokes" in ex_prompt.lower()
    assert "no hints" in ex_prompt.lower() or "mid-session hints" in ex_prompt.lower()
    assert "AI character — can make mistakes" in ex_prompt

    mascot = by_id["speakaboo_mascot"]
    assert mascot.role == "mascot"
    assert mascot.bangla_greeting

    # 2. Prove adding a 4th playable character = 1 JSON file, ZERO code changes, then remove cleanly
    temp_id = f"temp_zaman_{uuid.uuid4().hex[:6]}"
    temp_path = CHARACTERS_DIR / f"{temp_id}.json"
    try:
        temp_path.write_text(
            json.dumps({
                "id": temp_id,
                "name": "Chef Zaman",
                "role": "practice_friend",
                "tagline": "Food & hospitality speaking partner",
                "description": "Original culinary host for casual hospitality role-plays.",
                "persona_prompt": "You are Chef Zaman, a friendly restaurant owner guiding English role-plays.",
                "speaking_style": "Warm, direct, practical",
                "teaching_style": "Scenario recasting",
                "voice_id": "troy",
                "difficulty_tones": {"intermediate": "Ask practical hospitality questions."},
                "greeting": "Welcome to the kitchen! Let us practice ordering and hospitality English.",
                "bangla_greeting": "রান্নাঘরে স্বাগতম!",
                "rules": ["Keep tone practical for 16+ learners."],
                "missions": ["Handle a polite restaurant complaint cleanly"],
                "ai_disclaimer": "AI character — can make mistakes. Practice estimate only.",
            }),
            encoding="utf-8",
        )

        with TestClient(app) as client:
            res = client.get("/api/characters/")
            assert res.status_code == 200
            ids = [c["id"] for c in res.json()]
            assert temp_id in ids

            # Authenticate user, save profile goal & start chat with goal + target words
            auth = client.post("/api/auth/device", json={"device_id": f"c4-{uuid.uuid4().hex[:6]}", "display_name": "Nabil"})
            uid = auth.json()["user_id"]
            headers = {"Authorization": f"Bearer {auth.json()['auth_token']}"}
            client.put(
                "/api/auth/profile",
                headers=headers,
                json={"exam_type": "ielts_academic", "target_band": 8.0, "age_band": "adult"},
            )

            start = client.post(
                "/api/conversation/start",
                headers=headers,
                json={
                    "user_id": uid,
                    "character_id": temp_id,
                    "session_goal": "Use natural hedging phrases in a formal complaint",
                    "target_words": ["nevertheless", "feasible"],
                },
            )
            assert start.status_code == 200
            sjson = start.json()
            assert sjson["character_name"] == "Chef Zaman"
            assert "AI character" in sjson["ai_disclaimer"]
            assert sjson["session_goal"] == "Use natural hedging phrases in a formal complaint"
            assert sjson["target_words"] == ["nevertheless", "feasible"]
            assert "ielts_academic" in sjson["memory_context"]["learner_goal"]

            client.delete(f"/api/privacy/user/{uid}", headers=headers)
    finally:
        if temp_path.exists():
            temp_path.unlink()

    # Confirm cleanup succeeded and 4th temporary test character is gone
    after_ids = {c.id for c in list_characters()}
    assert temp_id not in after_ids
