import json
import os
import sys
import uuid

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

from fastapi.testclient import TestClient
from backend.engine.talk.characters import build_system_prompt, list_characters, load_character
from backend.main import app


def test_two_characters_ship_and_a_third_is_one_json_file_with_zero_code(characters_dir):
    # 1. The product ships exactly two characters, loaded dynamically from JSON
    chars = list_characters(include_mascot=True)
    by_id = {c.id: c for c in chars}
    assert set(by_id) == {"dr_theo", "zappo"}
    assert len(list_characters()) == 2
    theo_prompt = build_system_prompt(by_id["dr_theo"], practice_mode="accuracy", target_words=["mitigate"])
    assert "AI character" in theo_prompt and "Sheriff Dusty" in theo_prompt
    assert by_id["zappo"].bangla_greeting

    # 2. Prove adding a 3rd playable character = 1 JSON file, ZERO code changes, then remove cleanly
    temp_id = f"temp_zaman_{uuid.uuid4().hex[:6]}"
    temp_path = characters_dir / f"{temp_id}.json"  # a private copy: the real content folder is never touched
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
