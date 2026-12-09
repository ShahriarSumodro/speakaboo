"""
Live speech must not sit in silence because one model is rate limited. Seen in a real conversation: all three models were
limited, and the stream waited 12 s on the last one while another was free again in 1 s.
"""

import json
from types import SimpleNamespace

import httpx
import pytest

from backend.providers import groq_llm
from backend.providers.base import Message

RETRY_AFTER = {"model-a": "9", "model-b": "1", "model-c": "12"}


def _sse(text: str) -> bytes:
    chunk = {"choices": [{"delta": {"content": text}, "finish_reason": None}]}
    return f"data: {json.dumps(chunk)}\n\ndata: [DONE]\n\n".encode()


@pytest.fixture
def groq(monkeypatch):
    calls: list[str] = []
    slept: list[float] = []
    limited = set(RETRY_AFTER)

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        model = body["model"]
        calls.append(model)
        if model in limited:
            limited.discard(model)  # free again on the next try
            return httpx.Response(429, headers={"retry-after": RETRY_AFTER[model]})
        if not body.get("stream"):
            return httpx.Response(200, json={"choices": [{"message": {"content": f"hello from {model}"}}], "usage": {}})
        return httpx.Response(200, content=_sse(f"hello from {model}"), headers={"content-type": "text/event-stream"})

    real_client = httpx.AsyncClient
    monkeypatch.setattr(groq_llm.httpx, "AsyncClient", lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw))

    async def fake_sleep(s):
        slept.append(s)

    monkeypatch.setattr(groq_llm, "asyncio", SimpleNamespace(sleep=fake_sleep))
    provider = groq_llm.GroqLlmProvider("test-key", model="model-a", fallback_models=["model-b", "model-c"])
    return provider, calls, slept


async def _say(provider) -> str:
    return "".join([d async for d in provider.chat_stream([Message(role="user", content="hi")])])


@pytest.mark.asyncio
async def test_when_every_model_is_limited_it_waits_only_for_the_first_one_free(groq):
    provider, calls, slept = groq
    assert await _say(provider) == "hello from model-b"
    assert calls == ["model-a", "model-b", "model-c", "model-b"]  # one pass over all, then the soonest free
    assert len(slept) == 1 and slept[0] <= 1.0  # not 8-12 s


@pytest.mark.asyncio
async def test_background_calls_switch_model_too_instead_of_sleeping_on_one(groq):
    # Before: a memory update slept up to 68 s on the limited first model, holding a slot live speech also needed.
    provider, calls, slept = groq
    res = await provider.chat([Message(role="user", content="update notes")])
    assert res.content == "hello from model-b"
    assert calls == ["model-a", "model-b", "model-c", "model-b"] and len(slept) == 1 and slept[0] <= 1.0


@pytest.mark.asyncio
async def test_when_every_model_needs_minutes_it_says_so_at_once_instead_of_waiting_in_silence(groq):
    # Seen after a heavy day on the free tier: all three models at once said "retry after ~12 minutes".
    import time
    from backend.providers.base import RateLimitError
    provider, calls, slept = groq
    for m in ("model-a", "model-b", "model-c"):
        provider._limited_until[m] = time.monotonic() + 700
    with pytest.raises(RateLimitError) as e:
        await _say(provider)
    assert e.value.retry_after > 600 and calls == [] and slept == []


@pytest.mark.asyncio
async def test_the_next_turn_skips_models_it_knows_are_still_limited(groq):
    provider, calls, slept = groq
    await _say(provider)
    calls.clear()
    assert await _say(provider) == "hello from model-b"
    assert calls == ["model-b"]  # model-a (9 s) and model-c (12 s) are not asked again yet
