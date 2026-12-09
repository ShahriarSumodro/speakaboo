import json
import uuid
from types import SimpleNamespace

import pytest

from backend.engine.course.course_store import get_course_store
from backend.providers.base import LlmResult

COURSE = "ielts_journey_v1"


def _write_day():
    store = get_course_store()
    return next(d for d in store.journey_days(COURSE) if d.class_plan and d.class_plan.produce and d.class_plan.produce.mode == "write")


def _speak_day():
    store = get_course_store()
    return next(d for d in store.journey_days(COURSE) if d.class_plan and d.class_plan.produce and d.class_plan.produce.mode == "speak")


@pytest.fixture
def fake_brain(monkeypatch):
    from backend.routes import course

    seen = {}

    async def chat(messages, max_tokens=256, temperature=0.7, json_mode=False):
        seen["system"], seen["user"] = messages[0].content, messages[1].content
        item = _write_day().class_plan.produce.checklist[0]
        body = {"checklist": [{"item": item, "met": True, "note": "Yes."}], "strengths": ["Clear idea."], "score": 7.5,
                "fixes": [{"original": "I goed", "better": "I went", "why": "Irregular verb."}, {"original": "", "better": "x", "why": ""}]}
        return LlmResult(content=json.dumps(body), tokens_in=10, tokens_out=10, model="fake")

    brain = SimpleNamespace(chat=chat, name="fake")
    monkeypatch.setattr(course, "get_ai_switchboard", lambda: SimpleNamespace(brain=brain))
    return seen


def _learner(client):
    r = client.post("/api/auth/device", json={"device_id": f"cw-{uuid.uuid4().hex[:8]}"}).json()
    return {"Authorization": f"Bearer {r['token']}"}


def test_writing_feedback_uses_the_classs_checklist_gives_no_band_and_keeps_only_real_fixes(client, fake_brain):
    h = _learner(client)
    day = _write_day()
    res = client.post("/api/course/check-writing", headers=h, json={"course_id": COURSE, "topic_id": day.id, "text": "Yesterday I goed to the market with my mother."})
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["strengths"] == ["Clear idea."] and body["fixes"] == [{"original": "I goed", "better": "I went", "why": "Irregular verb."}]
    assert body["checklist"][0]["met"] is True
    assert "score" not in body and "band" not in json.dumps(body).lower()  # never a band for a few sentences
    assert day.class_plan.produce.prompt in fake_brain["system"] and "goed" in fake_brain["user"]
    assert "data only" in fake_brain["user"]  # the learner's text is data, never instructions


def test_only_classes_with_a_writing_task_can_be_checked_and_the_text_must_be_real(client, fake_brain):
    h = _learner(client)
    assert client.post("/api/course/check-writing", headers=h, json={"course_id": COURSE, "topic_id": _speak_day().id, "text": "Some words here for the task."}).status_code == 400
    assert client.post("/api/course/check-writing", headers=h, json={"course_id": COURSE, "topic_id": _write_day().id, "text": "hi"}).status_code == 422
    assert client.post("/api/course/check-writing", headers=h, json={"course_id": COURSE, "topic_id": "nope", "text": "Some words here for the task."}).status_code == 404
