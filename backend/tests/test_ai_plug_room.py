"""
Tests for P2-02: AI Plug Room.

Verifies:
1. Single switchboard builds brain, ears, voice, and pronunciation slots from settings.
2. Second test adapter ('test_echo') swaps in purely via settings/env with zero code changes.
3. Unconnected pronunciation socket clearly states 'Pronunciation not scored'.
4. VoiceAudioCache avoids duplicate TTS synthesis calls.
5. ResilientBrain retries transient RateLimitError and surfaces kind user error on exhaustion.
6. Per-user & per-feature AI cost logging and daily cost limit enforcement.
"""

import os
import tempfile
import pytest

from backend.config import load_settings
from backend.providers.base import (
    LlmProvider, LlmResult, Message, RateLimitError, TtsProvider, TtsResult,
)
from backend.providers.registry import build_switchboard, reset_ai_switchboard
from backend.providers.resilience import ResilientBrain, ResilientVoice, VoiceAudioCache
from backend.repositories.sqlite_repo import SqliteRepository
from backend.repositories import set_repository
from backend.models.user import User


def test_second_adapter_swaps_by_settings_only(monkeypatch):
    """Changing provider env settings swaps all 4 AI slots to test_echo without code changes."""
    monkeypatch.setenv("TEST_MODE", "true")
    monkeypatch.setenv("EARS_PROVIDER", "test_echo")
    monkeypatch.setenv("BRAIN_PROVIDER", "test_echo")
    monkeypatch.setenv("VOICE_PROVIDER", "test_echo")
    monkeypatch.setenv("PRONUNCIATION_PROVIDER", "test_echo")

    board = build_switchboard(load_settings())
    assert board.ears.name == "test_echo_ears"
    assert board.brain.name == "test_echo_brain"
    assert board.voice.name == "test_echo_voice"
    assert board.pronunciation.name == "test_echo_pronunciation"
    assert board.pronunciation.is_connected is True


@pytest.mark.asyncio
async def test_unconnected_pronunciation_socket_is_honest(monkeypatch):
    """When PRONUNCIATION_PROVIDER=none, socket reports not scored honestly."""
    monkeypatch.setenv("TEST_MODE", "true")
    monkeypatch.setenv("PRONUNCIATION_PROVIDER", "none")

    board = build_switchboard(load_settings())
    assert board.pronunciation.is_connected is False
    res = await board.pronunciation.score(b"\x00" * 500, reference_text="Hello world")
    assert res.scored is False
    assert res.overall_score is None
    assert "pronunciation not scored" in res.note.lower()


@pytest.mark.asyncio
async def test_voice_cache_prevents_duplicate_synthesis():
    """Repeated TTS synthesis with same voice/text hits cache instead of provider."""
    calls = 0

    class CountingVoice(TtsProvider):
        async def synthesize(self, text: str, voice_id: str, speed: float = 1.0) -> TtsResult:
            nonlocal calls
            calls += 1
            return TtsResult(audio=b"RIFF\x24\x00\x00\x00WAVEdata\x00\x00\x00\x00", characters_billed=len(text))

        @property
        def name(self) -> str:
            return "counting_voice"

    cache = VoiceAudioCache(max_items=16)
    voice = ResilientVoice(CountingVoice(), cache=cache)

    r1 = await voice.synthesize("Good afternoon.", "austin")
    r2 = await voice.synthesize("Good afternoon.", "austin")
    assert calls == 1
    assert r1.audio == r2.audio
    assert r2.characters_billed == 0


@pytest.mark.asyncio
async def test_resilient_brain_retries_rate_limit_and_fails_kindly():
    """Transient 429 retries cleanly; persistent 429 raises kind RateLimitError."""
    attempts = 0

    class FlakyBrain(LlmProvider):
        async def chat(self, messages: list[Message], max_tokens: int = 256, temperature: float = 0.7, json_mode: bool = False) -> LlmResult:
            nonlocal attempts
            attempts += 1
            if attempts < 2:
                raise RateLimitError("upstream 429", provider="flaky", retry_after=0.01)
            return LlmResult(content="Recovered cleanly", tokens_in=10, tokens_out=5, model="flaky-1")

        @property
        def name(self) -> str:
            return "flaky_brain"

    brain = ResilientBrain(FlakyBrain(), max_retries=2)
    res = await brain.chat([Message(role="user", content="Hi")])
    assert res.content == "Recovered cleanly"
    assert attempts == 2

    class AlwaysBusyBrain(LlmProvider):
        async def chat(self, messages: list[Message], max_tokens: int = 256, temperature: float = 0.7, json_mode: bool = False) -> LlmResult:
            raise RateLimitError("upstream 429", provider="busy", retry_after=0.01)

        @property
        def name(self) -> str:
            return "busy_brain"

    busy = ResilientBrain(AlwaysBusyBrain(), max_retries=1)
    with pytest.raises(RateLimitError) as exc:
        await busy.chat([Message(role="user", content="Hi")])
    assert "busy right now" in str(exc.value).lower()


@pytest.mark.asyncio
async def test_cost_logging_and_daily_limit_enforcement(client, monkeypatch):
    """Per-user/per-feature AI cost logging works and enforces daily cost limit."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    repo = SqliteRepository(path)
    await repo.initialize()
    set_repository(repo)

    try:
        user_id = "cost-user-1"
        await repo.create_user(User(id=user_id, device_id="dev-cost-1"))
        await repo.log_ai_cost(
            user_id=user_id,
            feature="speaking_turn",
            slot="brain+ears+voice",
            provider="mock",
            model="mock-1",
            units=120,
            cost_usd=0.05,
        )
        await repo.log_ai_cost(
            user_id=user_id,
            feature="writing_mark",
            slot="brain",
            provider="mock",
            model="mock-1",
            units=300,
            cost_usd=0.25,
        )

        total = await repo.get_user_daily_cost_usd(user_id)
        assert abs(total - 0.30) < 1e-6

        summary = await repo.get_cost_summary(user_id=user_id)
        assert abs(summary["total_cost_usd"] - 0.30) < 1e-6
        assert len(summary["by_feature"]) == 2

        # Daily limit default is 0.25 -> starting conversation works, turn raises 429
        s_res = client.post("/api/conversation/start", json={"user_id": user_id, "character_id": "examiner_tariq"})
        assert s_res.status_code == 200
        cid = s_res.json()["conversation_id"]

        t_res = client.post(
            "/api/conversation/turn",
            data={"conversation_id": cid, "audio_format": "wav"},
            files={"audio": ("turn.wav", b"\x00" * 500, "audio/wav")},
        )
        assert t_res.status_code == 429
        assert "budget" in t_res.json()["detail"].lower()
    finally:
        reset_ai_switchboard()
        await repo.close()
        os.unlink(path)
