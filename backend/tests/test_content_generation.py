"""Content pipeline logic with a scripted fake AI (no network)."""

import json

import pytest

from backend.engine.content_generation import (
    GenerationFailed,
    find_copied_text,
    generate_topic,
    longest_shared_run,
    verify_answer_key,
)
from backend.engine.course_store import Topic
from backend.providers.base import LlmProvider, LlmResult

SOURCE = (
    "The three-way test for reading questions is simple. Choose true when the passage agrees with the statement, "
    "choose false when it says the opposite, and choose not given when the passage is silent about the point."
)


def _topic_json(rule_text="Pick TRUE if the text agrees, FALSE if it contradicts, and NOT GIVEN if it never mentions the idea.",
                answer_b="NOT GIVEN"):
    return {
        "title": "True False Not Given", "title_bn": "", "estimated_minutes": 10,
        "blocks": [{"id": "rule", "kind": "rule", "title": "The test", "body_md": rule_text, "body_bn": ""}],
        "question_groups": [{
            "id": "g1", "type": "tfng", "skill_tag": "silent",
            "variants": [
                {"id": "a", "passage": "Mira has a red bicycle.", "stem": "Mira's bicycle was expensive.", "answer": "NOT GIVEN", "explanation": "Price is never given."},
                {"id": "b", "passage": "The shop shuts at six.", "stem": "The shop is open late.", "answer": answer_b, "explanation": "Six is not late."},
            ],
        }],
    }


class Scripted(LlmProvider):
    def __init__(self, *replies):
        self.replies, self.prompts = list(replies), []

    async def chat(self, messages, max_tokens=256, temperature=0.7, json_mode=False):
        self.prompts.append(messages[-1].content)
        return LlmResult(content=json.dumps(self.replies.pop(0)), tokens_in=1, tokens_out=1, model="s")

    @property
    def name(self):
        return "scripted"


META = dict(course_id="c1", chapter_id="ch1", topic_id="t1", order=1, skill="reading")


def test_longest_shared_run():
    assert longest_shared_run("choose false when it says the opposite", SOURCE) == 7
    assert longest_shared_run("something entirely different here", SOURCE) == 0


@pytest.mark.asyncio
async def test_generate_accepts_clean_paraphrase():
    topic, notes = await generate_topic(Scripted(_topic_json()), SOURCE, **META)
    assert topic.id == "t1" and topic.review_status == "draft" and len(topic.question_groups[0].variants) == 2


@pytest.mark.asyncio
async def test_copied_text_is_rejected_then_retried_with_feedback():
    copied = _topic_json(rule_text="Choose false when it says the opposite, and choose not given when the passage is silent about the point.")
    brain = Scripted(copied, _topic_json())
    topic, _ = await generate_topic(brain, SOURCE, **META)
    assert "copies" in brain.prompts[1] and topic.blocks[0].body_md.startswith("Pick TRUE")


@pytest.mark.asyncio
async def test_invalid_schema_fails_after_attempts_with_reason():
    bad = _topic_json()
    bad["question_groups"][0]["variants"][0]["answer"] = "MAYBE"
    with pytest.raises(GenerationFailed) as exc:
        await generate_topic(Scripted(bad, bad, bad), SOURCE, max_attempts=3, **META)
    assert "TRUE / FALSE / NOT GIVEN" in str(exc.value)


@pytest.mark.asyncio
async def test_answer_key_check_drops_disputed_variants():
    topic, _ = await generate_topic(Scripted(_topic_json(answer_b="FALSE")), SOURCE, **META)
    # blind solver says variant b is NOT GIVEN? no: 'shop is open late' vs 'shuts at six' -> FALSE; but solver disagrees:
    checked, notes = await verify_answer_key(Scripted({"answers": {"1": "NOT GIVEN", "2": "NOT GIVEN"}}), topic)
    assert [v.id for v in checked.question_groups[0].variants] == ["a"]
    assert checked.review_status == "draft" and "dropped g1/b" in notes[0]


@pytest.mark.asyncio
async def test_answer_key_check_marks_ai_checked_when_all_agree():
    topic, _ = await generate_topic(Scripted(_topic_json(answer_b="FALSE")), SOURCE, **META)
    checked, notes = await verify_answer_key(Scripted({"answers": {"1": "NOT GIVEN", "2": "FALSE"}}), topic)
    assert checked.review_status == "ai_checked" and notes == []


def test_find_copied_text_ignores_short_overlaps():
    topic = Topic.model_validate({**_topic_json(), "id": "t1", "course_id": "c1", "chapter_id": "ch1", "order": 1, "skill": "reading"})
    assert find_copied_text(topic, SOURCE) == []


def test_plan_topics_chunk_cuts_pages(tmp_path, capsys):
    from pipeline import plan_topics

    (tmp_path / "pages.jsonl").write_text(
        "\n".join(json.dumps({"page": i, "text": f"page {i} " + "word " * 100}) for i in range(1, 6)), encoding="utf-8")
    (tmp_path / "outline.json").write_text(json.dumps([
        {"level": 1, "title": "Reading Skills", "page": 1},
        {"level": 2, "title": "True False Not Given", "page": 1},
        {"level": 2, "title": "Skimming", "page": 3},
    ]), encoding="utf-8")
    plan_topics.init(tmp_path)
    toc = json.loads((tmp_path / "toc.json").read_text(encoding="utf-8"))
    assert [(t["topic_id"], t["start_page"], t["end_page"], t["skill"]) for t in toc] == [
        ("true-false-not-given", 1, 2, "reading"), ("skimming", 3, 5, "reading")]
    plan_topics.chunk(tmp_path)
    assert "page 2" in (tmp_path / "chunks" / "true-false-not-given.txt").read_text(encoding="utf-8")
    assert "page 1" not in (tmp_path / "chunks" / "skimming.txt").read_text(encoding="utf-8")
