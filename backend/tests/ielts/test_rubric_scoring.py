"""Rubric scoring must be checkable and must fail loudly rather than invent bands."""

import json

import pytest

from backend.engine.ielts.writing import WRITING_TASKS, evaluate_writing_submission
from backend.engine.ielts.rubric_scoring import ScoringUnavailable, rubric_score
from backend.providers.base import LlmProvider, LlmResult, ProviderError

KEYS = ["lexical_resource", "grammatical_range_and_accuracy"]
REAL_ESSAY = (
    "Many people believe that governments should invest more in public transport. I agree with this view for "
    "several reasons. Firstly, buses and trains carry far more passengers than private cars, so cities suffer "
    "less traffic. Secondly, cleaner transport protects the health of residents, especially children. "
    "Admittedly, building metro lines is expensive and takes many years. However, the long-term savings in "
    "fuel, accidents and hospital costs usually outweigh the initial price. Cities such as Singapore show that "
    "reliable public transport can change how people travel every day. "
    "In conclusion, governments ought to prioritise public transport because it benefits the economy, the "
    "environment and ordinary families who cannot afford a car."
)
TEXT = "I goes to market yesterday and buyed some fresh fish for my family dinner."


class ScriptedBrain(LlmProvider):
    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls = 0

    async def chat(self, messages, max_tokens=256, temperature=0.7, json_mode=False):
        self.calls += 1
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return LlmResult(content=reply, tokens_in=1, tokens_out=1, model="scripted")

    @property
    def name(self):
        return "scripted"


def _good(band=5.5, quote="I goes to market"):
    return json.dumps({
        "criteria": {k: {"band": band, "note": "n", "evidence": [quote, "words the learner never wrote"]} for k in KEYS},
        "fixes": [
            {"original": "buyed some fresh fish", "issue": "irregular past", "improved": "bought some fresh fish"},
            {"original": "invented text", "issue": "x", "improved": "y"},
        ],
        "band8_sample": "sample",
    })


async def _score(brain):
    return await rubric_score(brain, skill="writing", task_prompt="t", learner_text=TEXT,
                              criteria_keys=KEYS, fix_original_key="original")


@pytest.mark.asyncio
async def test_invented_quotes_and_fixes_are_dropped():
    out = await _score(ScriptedBrain(_good()))
    assert out["criteria"]["lexical_resource"]["evidence"] == ["I goes to market"]
    assert [f["original"] for f in out["fixes"]] == ["buyed some fresh fish"]


@pytest.mark.asyncio
async def test_band_is_snapped_to_half_bands():
    out = await _score(ScriptedBrain(_good(band=5.7)))
    assert out["criteria"]["lexical_resource"]["band"] == 5.5


@pytest.mark.asyncio
async def test_bad_json_is_retried_once_then_fails_loudly():
    brain = ScriptedBrain("not json", "{still not")
    with pytest.raises(ScoringUnavailable):
        await _score(brain)
    assert brain.calls == 2


@pytest.mark.asyncio
async def test_out_of_range_band_is_rejected():
    brain = ScriptedBrain(_good(band=12), _good(band=0))
    with pytest.raises(ScoringUnavailable):
        await _score(brain)


@pytest.mark.asyncio
async def test_retry_recovers_from_one_bad_answer():
    out = await _score(ScriptedBrain("garbage", _good()))
    assert out["criteria"]["lexical_resource"]["band"] == 5.5


@pytest.mark.asyncio
async def test_provider_error_retries_once_then_raises_unavailable():
    brain = ScriptedBrain(ProviderError("down", provider="x"), ProviderError("still down", provider="x"))
    with pytest.raises(ScoringUnavailable):
        await _score(brain)
    assert brain.calls == 2


@pytest.mark.asyncio
async def test_json_mode_rejection_recovers_with_plain_retry():
    brain = ScriptedBrain(ProviderError("json_validate_failed", provider="x"), _good())
    out = await _score(brain)
    assert out["criteria"]["lexical_resource"]["band"] == 5.5


@pytest.mark.asyncio
async def test_missing_brain_raises_unavailable():
    with pytest.raises(ScoringUnavailable):
        await _score(None)


@pytest.mark.asyncio
async def test_writing_has_no_heuristic_fallback_when_brain_missing():
    task = next(t for t in WRITING_TASKS if t["task_number"] == 2)
    essay = REAL_ESSAY
    with pytest.raises(ScoringUnavailable):
        await evaluate_writing_submission(task["id"], essay, brain_provider=None)


def test_route_returns_503_when_marker_fails(client, monkeypatch):
    from backend.providers import registry

    switch = registry.get_ai_switchboard()
    monkeypatch.setattr(switch.brain, "chat", _always_fail)
    task = next(t for t in WRITING_TASKS if t["task_number"] == 2)
    essay = REAL_ESSAY
    res = client.post("/api/ielts-writing/evaluate", json={"task_id": task["id"], "essay_text": essay})
    assert res.status_code == 503
    assert res.json()["code"] == "scoring_unavailable"


async def _always_fail(*a, **k):
    raise ProviderError("down", provider="x")
