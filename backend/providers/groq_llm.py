"""
Groq LLM Provider

Uses the Groq API for chat completions (OpenAI-compatible endpoint).
Supports automatic fallback models if the primary model is decommissioned or throttled.
"""

import logging
import asyncio
import json
import time
from typing import Optional

import httpx

from backend.providers.base import (
    LlmProvider, Message, LlmResult, ProviderError, RateLimitError,
)

logger = logging.getLogger("speakaboo.providers.groq_llm")

GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"
MAX_RETRIES = 3
INITIAL_BACKOFF = 1.0
SPEECH_MAX_WAIT_S = 8.0  # live speech: someone is waiting in silence
BACKGROUND_MAX_WAIT_S = 20.0  # memory updates, greetings, scoring: can wait a little longer


def reasoning_params(model: str, speech: bool) -> dict:
    """How much hidden "thinking" a model may do before it answers. Thinking tokens count against max_tokens, so a
    reasoning model left on its default can spend the whole budget thinking and return a reply cut mid-sentence
    (or nothing). gpt-oss always thinks: keep it low. Qwen3 thinks silently: switch it off for live speech, where
    every token of delay is heard; elsewhere (scoring) it keeps its default."""
    if "gpt-oss" in model:
        return {"reasoning_effort": "low"}
    if speech and "qwen3" in model:
        return {"reasoning_effort": "none"}
    return {}


class GroqLlmProvider(LlmProvider):
    """Groq LLM provider with retry, backoff, and model fallback."""

    def __init__(
        self,
        api_key: str,
        model: str = "qwen/qwen3.8-27b",
        fallback_models: Optional[list[str]] = None,
    ):
        if not api_key:
            raise ValueError("Groq API key is required for GroqLlmProvider")
        self._api_key = api_key
        self._model = model
        self._fallback_models = fallback_models or [
            model,
            "qwen/qwen3.8-27b",
            "openai/gpt-oss-120b",
            "openai/gpt-oss-20b",
        ]
        # Ensure unique order
        seen = set()
        self._models_to_try = [m for m in [model] + list(self._fallback_models) if not (m in seen or seen.add(m))]
        self._limited_until: dict[str, float] = {}  # model -> time.monotonic() when its rate limit is expected to lift

    async def _ready_models(self, broken: set[str], max_wait: float) -> list[str]:
        """Models to try now, in priority order. Each model has its own per-minute budget, so every model that is free
        right now is tried before waiting at all. If all are rate limited, wait (at most `max_wait`) only until the first
        one is free again. Seen: waiting 12 s on the last model while another was free in 1 s."""
        now = time.monotonic()
        usable = [m for m in self._models_to_try if m not in broken]
        ready = [m for m in usable if self._limited_until.get(m, 0) <= now]
        if ready or not usable:
            return ready
        free_at, first_free = min((self._limited_until.get(m, 0), m) for m in usable)
        if free_at - now > max_wait * 3:
            # Every model said "come back in minutes" (seen: all three at ~12 min at once after a heavy day on the free
            # tier). Retrying early only wastes the learner's time in silence: say so now, with the real wait.
            raise RateLimitError(f"every model is rate limited for {free_at - now:.0f}s", provider=self.name, retry_after=free_at - now)
        delay = min(max(free_at - now, 0.0), max_wait)
        logger.warning(f"Groq LLM: every model is rate limited; waiting {delay:.1f}s for {first_free}")
        await asyncio.sleep(delay)
        return [first_free]

    async def chat(
        self,
        messages: list[Message],
        max_tokens: int = 256,
        temperature: float = 0.7,
        json_mode: bool = False,
    ) -> LlmResult:
        if not messages:
            raise ProviderError("No messages provided", provider=self.name)

        last_error: Optional[Exception] = None
        broken: set[str] = set()  # models that answered 400/404 this call: not worth retrying

        # Same model choice as live speech: any model that is free now, else wait for the first one to be free. (Before,
        # a background call slept up to 68 s on one rate-limited model while another model was free.)
        for round_no in range(MAX_RETRIES):
            for model_candidate in await self._ready_models(broken, max_wait=BACKGROUND_MAX_WAIT_S):
                payload: dict = {
                    "model": model_candidate,
                    "messages": [{"role": m.role, "content": m.content} for m in messages],
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                    **reasoning_params(model_candidate, speech=False),
                }
                if json_mode:
                    payload["response_format"] = {"type": "json_object"}
                try:
                    async with httpx.AsyncClient(timeout=30.0) as client:
                        response = await client.post(
                            GROQ_CHAT_URL,
                            headers={
                                "Authorization": f"Bearer {self._api_key}",
                                "Content-Type": "application/json",
                            },
                            json=payload,
                        )

                    if response.status_code == 429:
                        retry_after = float(response.headers.get("retry-after", INITIAL_BACKOFF))
                        self._limited_until[model_candidate] = time.monotonic() + retry_after
                        last_error = RateLimitError("Groq rate limited", provider=self.name, retry_after=retry_after)
                        logger.warning(f"Groq LLM ({model_candidate}) rate limited (retry-after {retry_after:.1f}s; {response.text[:160]}); trying another model")
                        continue

                    if response.status_code in (400, 404):
                        # Often indicates model decommissioned or invalid model name
                        logger.warning(
                            f"Groq model '{model_candidate}' returned HTTP {response.status_code}: "
                            f"{response.text[:200]}. Attempting fallback model."
                        )
                        last_error = ProviderError(
                            f"Model error {response.status_code}: {response.text[:200]}",
                            provider=self.name,
                            status_code=response.status_code,
                        )
                        broken.add(model_candidate)
                        continue

                    if response.status_code != 200:
                        raise ProviderError(
                            f"Groq LLM error: {response.status_code} {response.text[:200]}",
                            provider=self.name,
                            status_code=response.status_code,
                        )

                    data = response.json()
                    choice = data["choices"][0]
                    usage = data.get("usage", {})

                    return LlmResult(
                        content=choice["message"]["content"],
                        tokens_in=usage.get("prompt_tokens", 0),
                        tokens_out=usage.get("completion_tokens", 0),
                        model=data.get("model", model_candidate),
                    )

                except (httpx.TimeoutException, httpx.ConnectError) as e:
                    last_error = e
                    logger.warning(f"Groq LLM connection error on {model_candidate} (round {round_no + 1}/{MAX_RETRIES}): {e}")

        raise ProviderError(
            f"Groq LLM failed across candidates {self._models_to_try}: {last_error}",
            provider=self.name,
        )

    async def chat_stream(self, messages: list[Message], max_tokens: int = 256, temperature: float = 0.7):
        """Stream tokens (OpenAI-compatible server-sent events), so speech can start after the first sentence."""
        if not messages:
            raise ProviderError("No messages provided", provider=self.name)
        last_error: Optional[Exception] = None
        broken: set[str] = set()  # models that answered 400/404 this call: not worth retrying
        for round_no in range(MAX_RETRIES):
            # Live speech: someone is waiting in silence. Never wait long.
            for model_candidate in await self._ready_models(broken, max_wait=SPEECH_MAX_WAIT_S):
                payload = {
                    "model": model_candidate,
                    "messages": [{"role": m.role, "content": m.content} for m in messages],
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                    "stream": True,
                    **reasoning_params(model_candidate, speech=True),
                }
                sent_any = False
                try:
                    async with httpx.AsyncClient(timeout=30.0) as client:
                        async with client.stream(
                            "POST", GROQ_CHAT_URL, json=payload,
                            headers={"Authorization": f"Bearer {self._api_key}", "Content-Type": "application/json"},
                        ) as response:
                            if response.status_code == 429:
                                retry_after = float(response.headers.get("retry-after", INITIAL_BACKOFF))
                                self._limited_until[model_candidate] = time.monotonic() + retry_after
                                last_error = RateLimitError("Groq rate limited", provider=self.name, retry_after=retry_after)
                                why = (await response.aread()).decode(errors="replace")[:160]  # which limit: minute, day, organisation
                                logger.warning(f"Groq LLM stream ({model_candidate}) rate limited (retry-after {retry_after:.1f}s; {why}); trying another model")
                                continue
                            if response.status_code in (400, 404):
                                body = (await response.aread()).decode(errors="replace")[:200]
                                logger.warning(f"Groq model '{model_candidate}' stream HTTP {response.status_code}: {body}")
                                last_error = ProviderError(f"Model error {response.status_code}: {body}", provider=self.name, status_code=response.status_code)
                                broken.add(model_candidate)
                                continue
                            if response.status_code != 200:
                                body = (await response.aread()).decode(errors="replace")[:200]
                                raise ProviderError(f"Groq LLM stream error: {response.status_code} {body}", provider=self.name, status_code=response.status_code)
                            if model_candidate != self._models_to_try[0]:
                                logger.info(f"Groq LLM stream served by fallback model {model_candidate}")
                            async for line in response.aiter_lines():
                                if not line.startswith("data:"):
                                    continue
                                data = line[5:].strip()
                                if data == "[DONE]":
                                    return
                                try:
                                    choice = json.loads(data)["choices"][0]
                                    delta = choice.get("delta", {}).get("content")
                                except (ValueError, KeyError, IndexError):
                                    continue
                                if choice.get("finish_reason") == "length":
                                    logger.warning(f"Groq stream ({model_candidate}) reply cut off at max_tokens={max_tokens}")
                                if delta:
                                    sent_any = True
                                    yield delta
                            return
                except (httpx.TimeoutException, httpx.ConnectError) as e:
                    last_error = e
                    if sent_any:
                        raise ProviderError(f"Groq stream broke mid-reply: {e}", provider=self.name)
                    logger.warning(f"Groq LLM stream connection error on {model_candidate} (round {round_no + 1}/{MAX_RETRIES}): {e}")
        raise ProviderError(f"Groq LLM stream failed across {self._models_to_try}: {last_error}", provider=self.name)

    @property
    def name(self) -> str:
        return "groq_llm"
