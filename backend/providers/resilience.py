"""
Provider-agnostic resilience wrappers:
- Bounded concurrency queue (asyncio.Semaphore)
- Friendly retry/backoff on RateLimitError
- Persistent/in-memory VoiceAudioCache to minimize repeat TTS calls
"""

import asyncio
import hashlib
import logging
from collections import OrderedDict
from pathlib import Path
from typing import Optional

from backend.providers.base import (
    LlmProvider, SttProvider, TtsProvider,
    Message, LlmResult, TranscriptResult, TtsResult,
    RateLimitError,
)

logger = logging.getLogger("speakaboo.providers.resilience")


class VoiceAudioCache:
    """Bounded LRU + optional disk cache for synthesized voice clips."""

    def __init__(self, max_items: int = 256, cache_dir: Optional[Path] = None):
        self._max_items = max_items
        self._cache_dir = cache_dir
        self._memory: OrderedDict[str, bytes] = OrderedDict()
        if self._cache_dir:
            self._cache_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def make_key(provider_name: str, voice_id: str, speed: float, text: str) -> str:
        raw = f"{provider_name}|{voice_id}|{speed:.2f}|{text}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def get(self, key: str) -> Optional[bytes]:
        if key in self._memory:
            self._memory.move_to_end(key)
            return self._memory[key]
        if self._cache_dir:
            p = self._cache_dir / f"{key}.wav"
            if p.exists():
                data = p.read_bytes()
                self._put_memory(key, data)
                return data
        return None

    def put(self, key: str, audio: bytes) -> None:
        if not audio:
            return
        self._put_memory(key, audio)
        if self._cache_dir:
            try:
                (self._cache_dir / f"{key}.wav").write_bytes(audio)
            except OSError as e:
                logger.warning(f"Could not write voice cache file: {e}")

    def _put_memory(self, key: str, audio: bytes) -> None:
        self._memory[key] = audio
        self._memory.move_to_end(key)
        while len(self._memory) > self._max_items:
            self._memory.popitem(last=False)


class ResilientBrain(LlmProvider):
    """Queues and retries brain requests cleanly on transient rate limits."""

    def __init__(self, inner: LlmProvider, max_concurrency: int = 4, max_retries: int = 2):
        self._inner = inner
        self._sem = asyncio.Semaphore(max_concurrency)
        # Live speech has its own slots: it must never queue behind background work (memory updates, greetings) that is
        # waiting out a rate limit.
        self._speech_sem = asyncio.Semaphore(max_concurrency)
        self._max_retries = max_retries

    async def chat(
        self,
        messages: list[Message],
        max_tokens: int = 256,
        temperature: float = 0.7,
        json_mode: bool = False,
    ) -> LlmResult:
        async with self._sem:
            for attempt in range(self._max_retries + 1):
                try:
                    return await self._inner.chat(
                        messages=messages,
                        max_tokens=max_tokens,
                        temperature=temperature,
                        json_mode=json_mode,
                    )
                except RateLimitError as e:
                    if attempt >= self._max_retries:
                        raise RateLimitError(
                            "Our AI is busy right now. Please wait a few seconds and try again.",
                            provider=self.name,
                            retry_after=e.retry_after or 5.0,
                        ) from e
                    delay = min(4.0, float(e.retry_after or (0.5 * (attempt + 1))))
                    logger.warning(f"Brain rate limited, queued retry {attempt + 1} in {delay:.1f}s")
                    await asyncio.sleep(delay)
        raise RateLimitError("Our AI is busy right now. Please try again shortly.", provider=self.name)

    async def chat_stream(self, messages: list[Message], max_tokens: int = 256, temperature: float = 0.7):
        async with self._speech_sem:
            async for piece in self._inner.chat_stream(messages=messages, max_tokens=max_tokens, temperature=temperature):
                yield piece

    @property
    def name(self) -> str:
        return self._inner.name


class ResilientEars(SttProvider):
    """Queues and retries ears requests cleanly on transient rate limits."""

    def __init__(self, inner: SttProvider, max_concurrency: int = 4, max_retries: int = 2):
        self._inner = inner
        self._sem = asyncio.Semaphore(max_concurrency)
        self._max_retries = max_retries

    async def transcribe(
        self, audio: bytes, language: str = "en", format: str = "wav", prompt: str = ""
    ) -> TranscriptResult:
        async with self._sem:
            for attempt in range(self._max_retries + 1):
                try:
                    if prompt:
                        return await self._inner.transcribe(audio=audio, language=language, format=format, prompt=prompt)
                    return await self._inner.transcribe(audio=audio, language=language, format=format)
                except RateLimitError as e:
                    if attempt >= self._max_retries:
                        raise RateLimitError(
                            "Speech recognition is busy right now. Please wait a few seconds and try again.",
                            provider=self.name,
                            retry_after=e.retry_after or 5.0,
                        ) from e
                    delay = min(4.0, float(e.retry_after or (0.5 * (attempt + 1))))
                    logger.warning(f"Ears rate limited, queued retry {attempt + 1} in {delay:.1f}s")
                    await asyncio.sleep(delay)
        raise RateLimitError("Speech recognition is busy right now.", provider=self.name)

    @property
    def name(self) -> str:
        return self._inner.name


class ResilientVoice(TtsProvider):
    """Caches voice audio and queues/retries TTS requests cleanly."""

    def __init__(
        self,
        inner: TtsProvider,
        cache: Optional[VoiceAudioCache] = None,
        max_concurrency: int = 4,
        max_retries: int = 2,
    ):
        self._inner = inner
        self._cache = cache or VoiceAudioCache()
        self._sem = asyncio.Semaphore(max_concurrency)
        self._max_retries = max_retries

    async def synthesize(
        self, text: str, voice_id: str, speed: float = 1.0
    ) -> TtsResult:
        key = self._cache.make_key(self._inner.name, voice_id, speed, text)
        cached = self._cache.get(key)
        if cached is not None:
            return TtsResult(
                audio=cached,
                format="wav",
                duration_seconds=max(0.1, len(cached) / 32000),
                characters_billed=0,  # served from cache
            )

        async with self._sem:
            for attempt in range(self._max_retries + 1):
                try:
                    res = await self._inner.synthesize(text=text, voice_id=voice_id, speed=speed)
                    self._cache.put(key, res.audio)
                    return res
                except RateLimitError as e:
                    # A long wait means the quota is used up: give up at once (the app speaks with the device voice).
                    if attempt >= self._max_retries or float(e.retry_after or 0) > 5:
                        raise RateLimitError(
                            "Voice synthesis is busy right now. Your text reply is still ready.",
                            provider=self.name,
                            retry_after=e.retry_after or 5.0,
                        ) from e
                    delay = min(4.0, float(e.retry_after or (0.5 * (attempt + 1))))
                    logger.warning(f"Voice rate limited, queued retry {attempt + 1} in {delay:.1f}s")
                    await asyncio.sleep(delay)
        raise RateLimitError("Voice synthesis is busy right now.", provider=self.name)

    @property
    def name(self) -> str:
        return self._inner.name
