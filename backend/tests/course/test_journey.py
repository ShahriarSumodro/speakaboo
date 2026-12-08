"""The 90-day IELTS journey: content shape, progress rules, the free/paid line and the API."""

import uuid

import pytest
from fastapi.testclient import TestClient

from backend.engine.course.course_store import AUTO_GRADED, ClassPlan, NotebookCard, ProduceTask, get_course_store
from backend.engine.course.journey import build_journey_overview, day_done, day_locked

JOURNEY = "ielts_journey_v1"


def _learner(client: TestClient):
    r = client.post("/api/auth/device", json={"device_id": f"journey-{uuid.uuid4().hex[:10]}"})
    return r.json()["user_id"], {"Authorization": f"Bearer {r.json()['token']}"}


def _days():
    return get_course_store().journey_days(JOURNEY)


# ---- content -------------------------------------------------------------

def test_days_are_written_in_order_with_no_gaps_and_part_one_is_complete():
    days = _days()
    assert len(days) >= 14
    assert [d.day for d in days] == list(range(1, len(days) + 1))
    assert all(d.class_plan is not None for d in days)
    course = get_course_store().get_course(JOURNEY)
    assert course.journey.total_days == 90 and course.journey.free_days == 14


def test_every_class_has_three_teaching_styles_and_marked_practice():
    for d in _days():
        if d.kind == "checkpoint":
            continue
        styles = {e.style for e in d.all_explanations()}
        assert styles == {"rule", "scenario", "contrast"}, d.id
        assert sum(1 for g in d.question_groups if g.type in AUTO_GRADED) >= 5, d.id
        assert all(len(g.variants) == 3 for g in d.question_groups), d.id


def test_listening_questions_carry_a_script_not_a_visible_passage():
    listening = [v for d in _days() for g in d.question_groups for v in g.variants if v.audio_script]
    assert len(listening) >= 20
    # A map or a page of notes may be shown with the audio, but the transcript itself must never be visible.
    assert all(not v.passage or (v.passage.strip() not in v.audio_script and v.audio_script.strip() not in v.passage) for v in listening)


def test_checkpoints_close_each_chapter():
    kinds = {d.day: d.kind for d in _days()}
    assert kinds[7] == "checkpoint" and kinds[14] == "checkpoint"
    assert kinds[13] == "mixed"
    # Every seventh day up to Day 84 closes a chapter with a checkpoint (Exam Week is different).
    assert all(kind == "checkpoint" for day, kind in kinds.items() if day % 7 == 0 and day <= 84)


def test_only_full_speaking_answers_can_be_ai_marked():
    with pytest.raises(ValueError):
        ProduceTask(mode="write", prompt="Write an overview.", checklist=["a", "b"], model_answer="Overall, x rose.", ai_mark=True)
    ok = ProduceTask(mode="speak", part="part2", prompt="Describe a journey.", checklist=["a", "b"], model_answer="I'd like to talk about...", ai_mark=True)
    assert ok.ai_mark
    marked = [d.class_plan.produce for d in _days() if d.class_plan.produce and d.class_plan.produce.ai_mark]
    assert marked and all(p.mode == "speak" and p.part for p in marked)


# ---- progress rules -------------------------------------------------------

def test_day_is_done_only_when_every_marked_group_is_answered():
    day1 = _days()[0]
    groups = [g.id for g in day1.question_groups if g.type in AUTO_GRADED]
    some = [{"topic_id": day1.id, "group_id": g} for g in groups[:-1]]
    assert not day_done(day1, some)
    everything = some + [{"topic_id": day1.id, "group_id": groups[-1]}]
    assert day_done(day1, everything)


def test_overview_points_to_the_first_unfinished_day_and_grows_the_notebook():
    course = get_course_store().get_course(JOURNEY)
    days = _days()
    fresh = build_journey_overview(course, days, [], has_pass=False)
    assert fresh["next_day"] == 1 and fresh["done_count"] == 0
    assert all(d["notebook"] is None for d in fresh["days"])

    day1 = days[0]
    answers = [{"topic_id": day1.id, "group_id": g.id} for g in day1.question_groups]
    after = build_journey_overview(course, days, answers, has_pass=False)
    assert after["next_day"] == 2 and after["done_count"] == 1
    assert after["days"][0]["notebook"]["rule"] == day1.class_plan.notebook.rule


def test_free_days_are_open_and_later_days_need_a_pass():
    course = get_course_store().get_course(JOURNEY)
    day14 = _days()[13]
    assert not day_locked(course, day14, has_pass=False)
    later = day14.model_copy(update={"day": 15, "id": "day-15-test"})
    assert day_locked(course, later, has_pass=False)
    assert not day_locked(course, later, has_pass=True)


def test_next_day_after_the_last_written_class_is_coming_soon():
    course = get_course_store().get_course(JOURNEY)
    days = _days()
    answers = [{"topic_id": d.id, "group_id": g.id} for d in days for g in d.question_groups]
    done = build_journey_overview(course, days, answers, has_pass=False)
    assert done["done_count"] == len(days)
    if len(days) == 90:
        assert done["next_day"] is None  # the book is complete
    else:
        assert done["next_day"] == len(days) + 1 and done["next_topic_id"] is None


def test_class_plan_needs_a_notebook_card():
    with pytest.raises(ValueError):
        ClassPlan.model_validate({"can_do": ["x"]})
    assert ClassPlan(can_do=["x"], notebook=NotebookCard(rule="A rule card.")).hook == ""


# ---- API -------------------------------------------------------------------

def test_journey_endpoint_for_a_guest(client: TestClient):
    res = client.get(f"/api/course/{JOURNEY}/journey")
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["total_days"] == 90 and body["free_days"] == 14
    assert len(body["days"]) == len(_days()) and body["next_day"] == 1
    assert [p["number"] for p in body["parts"]] == [1, 2, 3, 4, 5, 6]


def test_unknown_course_has_no_journey(client: TestClient):
    assert client.get("/api/course/no_such_course/journey").status_code == 404


def test_class_topic_returns_the_class_plan_and_hides_listening_answers(client: TestClient):
    res = client.get(f"/api/course/{JOURNEY}/topics/day-04-listening-paraphrase")
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["day"] == 4 and body["kind"] == "lesson"
    assert body["class_plan"]["notebook"]["rule"]
    assert len(body["explanations"]) == 3
    variant = body["questions"][0]["variant"]
    assert variant["audio_script"]
    assert "answer" not in variant


def test_answering_a_whole_class_moves_the_learner_to_the_next_day(client: TestClient):
    user_id, headers = _learner(client)
    topic = client.get(f"/api/course/{JOURNEY}/topics/day-01-how-ielts-works", headers=headers).json()
    for q in topic["questions"]:
        res = client.post(
            "/api/course/answer",
            headers=headers,
            json={
                "course_id": JOURNEY,
                "topic_id": "day-01-how-ielts-works",
                "group_id": q["group_id"],
                "variant_id": q["variant"]["id"],
                "answer": (q["variant"]["options"] or ["x"])[0],
            },
        )
        assert res.status_code == 200, res.text
    journey = client.get(f"/api/course/{JOURNEY}/journey", headers=headers).json()
    assert journey["done_count"] == 1 and journey["next_day"] == 2
    assert journey["days"][0]["notebook"] is not None


def test_a_later_day_cannot_be_opened_or_answered_before_the_earlier_ones(client: TestClient):
    _, headers = _learner(client)
    overview = client.get(f"/api/course/{JOURNEY}/journey", headers=headers).json()
    assert [d["upcoming"] for d in overview["days"]][:3] == [False, True, True]
    res = client.get(f"/api/course/{JOURNEY}/topics/day-04-listening-paraphrase", headers=headers)
    assert res.status_code == 403
    assert res.json()["detail"]["code"] == "finish_previous" and res.json()["detail"]["open_day"] == 1
    sneaky = client.post(
        "/api/course/answer",
        headers=headers,
        json={"course_id": JOURNEY, "topic_id": "day-04-listening-paraphrase", "group_id": "x", "variant_id": "y", "answer": "z"},
    )
    assert sneaky.status_code in (403, 404)
    assert client.get(f"/api/course/{JOURNEY}/topics/day-01-how-ielts-works", headers=headers).status_code == 200


def test_review_unlock_opens_every_day_in_any_order(client: TestClient, monkeypatch):
    monkeypatch.setenv("REVIEW_UNLOCK_ALL", "true")
    _, headers = _learner(client)
    overview = client.get(f"/api/course/{JOURNEY}/journey", headers=headers).json()
    assert not any(d["upcoming"] or d["locked"] for d in overview["days"])
    assert client.get(f"/api/course/{JOURNEY}/topics/day-04-listening-paraphrase", headers=headers).status_code == 200
