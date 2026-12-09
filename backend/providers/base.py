"""
Provider interfaces for Speakaboo AI Plug Room.

Four clean slots, one interface per job:
- brain (LlmProvider): chat, marking, explanations
- ears (SttProvider): speech-to-text
- voice (TtsProvider): text-to-speech
- pronunciation (PronunciationProvider): phoneme / prosody scoring

No provider company name appears outside backend/providers/ adapters and backend/config.py.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


# --- Data Types ---

@dataclass
class TranscriptResult:
    """Result from speech-to-text transcription (ears)."""
    text: str
    language: str = "en"
    duration_seconds: float = 0.0
    confidence: float = 0.0


@dataclass
class Message:
    """A chat message."""
    role: str  # "system", "user", "assistant"
    content: str


@dataclass
class LlmResult:
    """Result from LLM chat completion (brain)."""
    content: str
    tokens_in: int = 0
    tokens_out: int = 0
    model: str = ""


@dataclass
class TtsResult:
    """Result from text-to-speech synthesis (voice)."""
    audio: bytes
    format: str = "wav"
    duration_seconds: float = 0.0
    characters_billed: int = 0


@dataclass
class PronunciationResult:
    """Result from pronunciation scoring (pronunciation)."""
    scored: bool = False
    overall_score: Optional[float] = None
    phoneme_accuracy: Optional[float] = None
    fluency_score: Optional[float] = None
    prosody_score: Optional[float] = None
    note: str = "Pronunciation not scored — speaking estimate excludes pronunciation."
    word_scores: list[dict] = field(default_factory=list)


# --- Provider Interfaces ---

class SttProvider(ABC):
    """Speech-to-Text provider interface (ears)."""

    @abstractmethod
    async def transcribe(
        self, audio: bytes, language: str = "en", format: str = "wav", prompt: str = ""
    ) -> TranscriptResult:
        """Transcribe audio bytes to text. `prompt` is an optional spelling hint (names, words the speaker may use)."""
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider adapter name for logging."""
        ...


class LlmProvider(ABC):
    """Large Language Model provider interface (brain)."""

    @abstractmethod
    async def chat(
        self,
        messages: list[Message],
        max_tokens: int = 256,
        temperature: float = 0.7,
        json_mode: bool = False,
    ) -> LlmResult:
        """Generate a chat completion."""
        ...

    async def chat_stream(
        self,
        messages: list[Message],
        max_tokens: int = 256,
        temperature: float = 0.7,
    ):
        """Yield the reply text in pieces as it is generated. Providers that cannot stream yield it once."""
        result = await self.chat(messages=messages, max_tokens=max_tokens, temperature=temperature)
        yield result.content

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider adapter name for logging."""
        ...


class TtsProvider(ABC):
    """Text-to-Speech provider interface (voice)."""

    @abstractmethod
    async def synthesize(
        self, text: str, voice_id: str, speed: float = 1.0
    ) -> TtsResult:
        """Convert text to speech audio."""
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider adapter name for logging."""
        ...


class PronunciationProvider(ABC):
    """Pronunciation scoring provider interface (pronunciation)."""

    @abstractmethod
    async def score(
        self,
        audio: bytes,
        reference_text: str = "",
        language: str = "en",
        format: str = "wav",
    ) -> PronunciationResult:
        """Score pronunciation quality from audio."""
        ...

    @property
    def is_connected(self) -> bool:
        """Whether a real pronunciation scoring provider is connected."""
        return True

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider adapter name for logging."""
        ...


# Clean v4 slot aliases
EarsProvider = SttProvider
BrainProvider = LlmProvider
VoiceProvider = TtsProvider


# --- Errors ---

class ProviderError(Exception):
    """Base error for provider failures."""
    def __init__(self, message: str, provider: str = "", status_code: int = 0):
        self.provider = provider
        self.status_code = status_code
        super().__init__(message)


class RateLimitError(ProviderError):
    """429 rate limit exceeded."""
    def __init__(
        self,
        message: str = "Our AI is busy right now. Please wait a few seconds and try again.",
        provider: str = "",
        retry_after: float = 0,
    ):
        self.retry_after = retry_after
        super().__init__(message, provider=provider, status_code=429)


class SafetyError(Exception):
    """Content failed safety check."""
    def __init__(self, message: str = "Content blocked by safety filter", category: str = ""):
        self.category = category
        super().__init__(message)
