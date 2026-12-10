"""
Tests for the character system.
"""

import pytest
from backend.engine.talk.characters import load_character, list_characters, build_system_prompt


class TestCharacterLoading:

    def test_load_dr_theo(self):
        char = load_character("dr_theo")
        assert char.id == "dr_theo"
        assert char.name == "Sheriff Dusty"
        assert char.role == "practice_friend"
        assert char.avatar_style == "toy_cowboy"
        assert char.persona_prompt
        assert char.voice_id
        assert not char.locked
        assert char.price_bdt == 0
        assert char.vocabulary_focus
        assert char.bangla_greeting
        assert char.ai_disclaimer

    def test_the_two_shipped_characters_exist(self):
        chars = list_characters()
        assert {c.id for c in chars} == {"dr_theo", "zappo"}
        assert {c.avatar_style for c in chars} == {"toy_cowboy", "pixel_block"}

    def test_characters_have_vocabulary_focus(self):
        chars = list_characters()
        for c in chars:
            assert c.vocabulary_focus, f"Character {c.id} missing vocabulary_focus"

    def test_load_nonexistent_raises(self):
        with pytest.raises(FileNotFoundError):
            load_character("nonexistent_character")

    def test_list_characters(self):
        chars = list_characters()
        assert len(chars) == 2

    def test_difficulty_tones(self):
        char = load_character("dr_theo")
        assert "beginner" in char.difficulty_tones
        assert "intermediate" in char.difficulty_tones
        assert "advanced" in char.difficulty_tones


class TestSystemPrompt:

    def test_build_system_prompt_beginner(self):
        char = load_character("zappo")
        prompt = build_system_prompt(char, "beginner")
        assert "Zappo" in prompt
        assert "JSON" in prompt
        assert "200 characters" in prompt or "200 chars" in prompt

    def test_build_system_prompt_advanced(self):
        char = load_character("dr_theo")
        prompt = build_system_prompt(char, "advanced")
        assert "idioms" in prompt.lower() or "advanced" in prompt.lower()

    def test_prompt_includes_safety_rules(self):
        char = load_character("dr_theo")
        prompt = build_system_prompt(char)
        assert "violence" in prompt.lower()
        assert "private details" in prompt.lower()  # never asks for address, phone, passwords
        # someone who is hurting gets care, never a redirect to practice (care mode depends on this)
        assert "hurting themselves" in prompt and "never brush it aside" in prompt
        # seen in a real test: invented "a street art festival near Gulshan last weekend" and an opinion on elections
        assert "Never invent news" in prompt and "stay neutral" in prompt
        assert "you are an AI character" in prompt and "won't write it for them" in prompt

    def test_feedback_style_override(self):
        char = load_character("zappo")
        prompt = build_system_prompt(char, feedback_style_override="Be very detailed and analytical")
        assert "very detailed" in prompt


class TestCharacterPreviewAudio:

    def test_get_preview_audio_success(self):
        from fastapi.testclient import TestClient
        from backend.main import app
        client = TestClient(app)

        res = client.get("/api/characters/dr_theo/preview-audio")
        assert res.status_code == 200
        assert "audio/wav" in res.headers["content-type"]
        assert len(res.content) > 0

    def test_get_preview_audio_nonexistent(self):
        from fastapi.testclient import TestClient
        from backend.main import app
        client = TestClient(app)

        res = client.get("/api/characters/nonexistent_char/preview-audio")
        assert res.status_code == 404

    def test_get_preview_audio_cached(self):
        from fastapi.testclient import TestClient
        from backend.main import app
        client = TestClient(app)

        res1 = client.get("/api/characters/zappo/preview-audio")
        assert res1.status_code == 200
        res2 = client.get("/api/characters/zappo/preview-audio")
        assert res2.status_code == 200
        assert res1.content == res2.content
