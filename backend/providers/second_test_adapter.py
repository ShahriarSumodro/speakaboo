"""
Second Test Adapter ('test_echo') for AI Plug Room swap proof.

Selecting 'test_echo' in settings swaps all 4 AI slots (brain, ears, voice,
pronunciation) without changing a single line of engine or route code.
"""

import json
import struct
from backend.providers.base import (
    SttProvider, LlmProvider, TtsProvider, PronunciationProvider,
    TranscriptResult, Message, LlmResult, TtsResult, PronunciationResult,
    ProviderError,
)


class TestEchoEars(SttProvider):
    """Deterministic second ears adapter."""

    async def transcribe(
        self, audio: bytes, language: str = "en", format: str = "wav", prompt: str = ""
    ) -> TranscriptResult:
        if not audio:
            raise ProviderError("Empty audio input", provider=self.name)
        return TranscriptResult(
            text="I enjoy studying urban policy and sustainability in my city.",
            language=language,
            duration_seconds=max(0.2, len(audio) / 32000),
            confidence=0.98,
        )

    @property
    def name(self) -> str:
        return "test_echo_ears"


class TestEchoBrain(LlmProvider):
    """Deterministic second brain adapter."""

    async def chat(
        self,
        messages: list[Message],
        max_tokens: int = 256,
        temperature: float = 0.7,
        json_mode: bool = False,
    ) -> LlmResult:
        if not messages:
            raise ProviderError("No messages provided", provider=self.name)
        if json_mode:
            content = json.dumps({
                "version": 1,
                "reply": "Clear example! Why is urban sustainability urgent today?",
                "correction": None,
                "new_words": ["sustainability", "urgent"],
                "feedback_level": "gentle",
                "detailed_feedback": None,
            })
        else:
            content = "Clear example! Why is urban sustainability urgent today?"
        return LlmResult(
            content=content,
            tokens_in=sum(len(m.content) // 4 + 1 for m in messages),
            tokens_out=len(content) // 4 + 1,
            model="test-echo-brain-v1",
        )

    @property
    def name(self) -> str:
        return "test_echo_brain"


class TestEchoVoice(TtsProvider):
    """Deterministic second voice adapter."""

    async def synthesize(
        self, text: str, voice_id: str, speed: float = 1.0
    ) -> TtsResult:
        if not text:
            raise ProviderError("Empty text input", provider=self.name)
        sample_rate = 16000
        num_samples = 1600
        data_size = num_samples * 2
        wav = bytearray()
        wav.extend(b"RIFF")
        wav.extend(struct.pack("<I", 36 + data_size))
        wav.extend(b"WAVEfmt ")
        wav.extend(struct.pack("<I", 16))
        wav.extend(struct.pack("<H", 1))
        wav.extend(struct.pack("<H", 1))
        wav.extend(struct.pack("<I", sample_rate))
        wav.extend(struct.pack("<I", sample_rate * 2))
        wav.extend(struct.pack("<H", 2))
        wav.extend(struct.pack("<H", 16))
        wav.extend(b"data")
        wav.extend(struct.pack("<I", data_size))
        wav.extend(b"\x01\x00" * num_samples)
        return TtsResult(
            audio=bytes(wav),
            format="wav",
            duration_seconds=0.1,
            characters_billed=len(text),
        )

    @property
    def name(self) -> str:
        return "test_echo_voice"


class TestEchoPronunciation(PronunciationProvider):
    """Deterministic second pronunciation adapter."""

    async def score(
        self,
        audio: bytes,
        reference_text: str = "",
        language: str = "en",
        format: str = "wav",
    ) -> PronunciationResult:
        return PronunciationResult(
            scored=True,
            overall_score=84.0,
            phoneme_accuracy=85.0,
            fluency_score=83.0,
            prosody_score=82.0,
            note="Scored by test_echo_pronunciation adapter.",
            word_scores=[],
        )

    @property
    def is_connected(self) -> bool:
        return True

    @property
    def name(self) -> str:
        return "test_echo_pronunciation"
