"""Blind answer-key check with a scripted fake AI (no network)."""

import json

import pytest

from backend.engine.course.answer_key_check import verify_answer_key
from backend.engine.course.course_store import Topic
from backend.providers.base import LlmProvider, LlmResult


def _topic(answer_b="FALSE"):
    return Topic.model_validate({
        "id": "t1", "course_id": "c1", "chapter_id": "ch1", "order": 1, "skill": "reading",
        "title": "True False Not Given", "title_bn": "", "estimated_minutes": 10,
        "blocks": [{"id": "rule", "kind": "rule", "title": "The test", "body_md": "Pick TRUE, FALSE or NOT GIVEN.", "body_bn": ""}],
        "question_groups": [{
            "id": "g1", "type": "tfng", "skill_tag": "silent",
            "variants": [
                {"id": "a", "passage": "Mira has a red bicycle.", "stem": "Mira's bicycle was expensive.", "answer": "NOT GIVEN", "explanation": "Price is never given."},
                {"id": "b", "passage": "The shop shuts at six.", "stem": "The shop is open late.", "answer": answer_b, "explanation": "Six is not late."},
            ],
        }],
    })


class Scripted(LlmProvider):
    def __init__(self, *replies):
        self.replies, self.prompts = list(replies), []

    async def chat(self, messages, max_tokens=256, temperature=0.7, json_mode=False):
        self.prompts.append(messages[-1].content)
        return LlmResult(content=json.dumps(self.replies.pop(0)), tokens_in=1, tokens_out=1, model="s")

    @property
    def name(self):
        return "scripted"


@pytest.mark.asyncio
async def test_answer_key_check_drops_disputed_variants():
    checked, notes = await verify_answer_key(Scripted({"answers": {"1": "NOT GIVEN", "2": "NOT GIVEN"}}), _topic())
    assert [v.id for v in checked.question_groups[0].variants] == ["a"]
    assert checked.review_status == "draft" and "dropped g1/b" in notes[0]


@pytest.mark.asyncio
async def test_answer_key_check_marks_ai_checked_when_all_agree():
    checked, notes = await verify_answer_key(Scripted({"answers": {"1": "NOT GIVEN", "2": "FALSE"}}), _topic())
    assert checked.review_status == "ai_checked" and notes == []


@pytest.mark.asyncio
async def test_listening_variants_are_checked_against_the_recording_script():
    topic = _topic().model_copy(deep=True)
    v = topic.question_groups[0].variants[0]
    v.passage, v.audio_script = "", "Mira: My bike is red. I got it from my cousin."
    brain = Scripted({"answers": {"1": "NOT GIVEN", "2": "FALSE"}})
    await verify_answer_key(brain, topic)
    assert "(recording) Mira: My bike is red." in brain.prompts[0]
