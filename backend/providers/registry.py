"""
AI Plug Room Switchboard.

Single central place that reads Settings and wires the 4 AI job slots:
- brain (chat, marking, explanations)
- ears (speech to text)
- voice (text to speech)
- pronunciation (sound scoring socket)

No other module in routes/, engine/, models/, or repositories/ should ever
import or reference a specific AI vendor or adapter class.
"""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from backend.config import Settings, load_settings
from backend.providers.base import (
    LlmProvider,
    SttProvider,
    TtsProvider,
    PronunciationProvider,
)
from backend.providers.groq_llm import GroqLlmProvider
from backend.providers.groq_stt import GroqSttProvider
from backend.providers.groq_tts import GroqTtsProvider
from backend.providers.mock import MockLlmProvider, MockSttProvider, MockTtsProvider
from backend.providers.resilience import (
    ResilientBrain,
    ResilientEars,
    ResilientVoice,
    VoiceAudioCache,
)
from backend.providers.second_test_adapter import (
    TestEchoBrain,
    TestEchoEars,
    TestEchoVoice,
    TestEchoPronunciation,
)
from backend.providers.unconnected_pronunciation import UnconnectedPronunciationProvider


@dataclass
class AISwitchboard:
    """Wired AI provider instances for all 4 Speakaboo job slots."""
    brain: LlmProvider
    ears: SttProvider
    voice: TtsProvider
    pronunciation: PronunciationProvider
    voice_cache: VoiceAudioCache


_switchboard: Optional[AISwitchboard] = None


def build_switchboard(settings: Optional[Settings] = None) -> AISwitchboard:
    """Construct an AISwitchboard strictly from Settings."""
    cfg = settings or load_settings()
    is_test_mode = (
        os.environ.get("TEST_MODE", "").lower() in ("true", "1", "yes")
        or cfg.server.test_mode
    )

    ears_key = cfg.stt.provider
    brain_key = cfg.llm.provider
    voice_key = cfg.tts.provider
    pron_key = cfg.pronunciation.provider

    # When running in TEST_MODE, production providers resolve to 'mock' unless a test
    # adapter (e.g., 'test_echo') is explicitly selected.
    if is_test_mode:
        if ears_key not in ("mock", "test_echo"):
            ears_key = "mock"
        if brain_key not in ("mock", "test_echo"):
            brain_key = "mock"
        if voice_key not in ("mock", "test_echo"):
            voice_key = "mock"

    ears_raw = _build_ears(ears_key, cfg)
    brain_raw = _build_brain(brain_key, cfg)
    voice_raw = _build_voice(voice_key, cfg)
    pron_raw = _build_pronunciation(pron_key)

    cache_dir = None if is_test_mode else (Path(__file__).parent.parent / ".voice_cache")
    voice_cache = VoiceAudioCache(max_items=256, cache_dir=cache_dir)

    return AISwitchboard(
        brain=ResilientBrain(brain_raw),
        ears=ResilientEars(ears_raw),
        voice=ResilientVoice(voice_raw, cache=voice_cache),
        pronunciation=pron_raw,
        voice_cache=voice_cache,
    )


def _build_ears(provider_name: str, cfg: Settings) -> SttProvider:
    if provider_name == "test_echo":
        return TestEchoEars()
    if provider_name == "mock":
        return MockSttProvider()
    if provider_name == "groq":
        return GroqSttProvider(api_key=cfg.stt.api_key, model=cfg.stt.model)
    raise ValueError(f"Unknown ears provider: {provider_name}")


def _build_brain(provider_name: str, cfg: Settings) -> LlmProvider:
    if provider_name == "test_echo":
        return TestEchoBrain()
    if provider_name == "mock":
        return MockLlmProvider()
    if provider_name == "groq":
        return GroqLlmProvider(
            api_key=cfg.llm.api_key,
            model=cfg.llm.model,
            fallback_models=list(cfg.llm.fallback_models),
        )
    raise ValueError(f"Unknown brain provider: {provider_name}")


def _build_voice(provider_name: str, cfg: Settings) -> TtsProvider:
    if provider_name == "test_echo":
        return TestEchoVoice()
    if provider_name == "mock":
        return MockTtsProvider()
    if provider_name == "groq":
        return GroqTtsProvider(
            api_key=cfg.tts.api_key,
            model=cfg.tts.model,
            default_voice=cfg.tts.voice,
        )
    raise ValueError(f"Unknown voice provider: {provider_name}")


def _build_pronunciation(provider_name: str) -> PronunciationProvider:
    if provider_name == "test_echo":
        return TestEchoPronunciation()
    if provider_name in ("none", "", "unconnected"):
        return UnconnectedPronunciationProvider()
    raise ValueError(f"Unknown pronunciation provider: {provider_name}")


def get_ai_switchboard() -> AISwitchboard:
    """Return the singleton AISwitchboard (creating it from Settings on first use)."""
    global _switchboard
    if _switchboard is None:
        _switchboard = build_switchboard()
    return _switchboard


def set_ai_switchboard(switchboard: Optional[AISwitchboard]) -> None:
    """Override the singleton AISwitchboard (primarily for tests)."""
    global _switchboard
    _switchboard = switchboard


def reset_ai_switchboard() -> None:
    """Clear the cached switchboard so next call reloads from Settings."""
    global _switchboard
    _switchboard = None
