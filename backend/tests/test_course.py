"""Course content validation, adaptive rules, and routes."""

import json
import shutil
import uuid
from pathlib import Path

import pytest

from backend.engine import adaptive
from backend.engine.course_store import COURSES_ROOT, CourseStore, QuestionGroup, grade_variant, lint_topic

COURSE = "ielts_foundation_sample"


# ---------- content validation -------------------------------------------------------------
def test_sample_course_loads_clean():
    store = CourseStore()
    assert store.errors == []
    topics = store.topics_of(COURSE)
    assert len(topics) == 4
    assert [t.id for t in topics][0] == "tfng-vs-not-given"  # chapter/topic order respected


def test_every_auto_graded_group_has_multiple_variants():
    store = CourseStore()
    for t in store.topics_of(COURSE):
        for g in t.question_groups:
            assert len(g.variants) >= 2, f"{t.id}/{g.id} should offer variety"
        assert lint_topic(t) == [], lint_topic(t)


def test_invalid_content_is_rejected_not_served(tmp_path):
    src = COURSES_ROOT / COURSE
    dst = tmp_path / COURSE
    shutil.copytree(src, dst)
    bad = dst / "topics" / "skim-main-idea.json"
    data = json.loads(bad.read_text(encoding="utf-8"))
    data["question_groups"][0]["variants"][0]["answer"] = "an option that does not exist"
    bad.write_text(json.dumps(data), encoding="utf-8")
    store = CourseStore(tmp_path)
    assert any("skim-main-idea" in e and "not one of the options" in e for e in store.errors)
    assert store.get_topic(COURSE, "skim-main-idea") is None
    assert store.get_topic(COURSE, "tfng-vs-not-given") is not None


def test_group_validation_rules():
    with pytest.raises(ValueError):
        QuestionGroup(id="g", type="tfng", skill_tag="x", variants=[{"id": "a", "stem": "abc", "answer": "MAYBE", "explanation": "e"}])
    with pytest.raises(ValueError):
        QuestionGroup(id="g", type="fill", skill_tag="x", variants=[{"id": "a", "stem": "abc ___", "answer": "x"}])  # no explanation


def test_grading_is_forgiving_about_case_and_spacing():
    g = CourseStore().get_topic(COURSE, "skim-main-idea").question_groups[1]
    assert grade_variant("fill", g.variants[0], "  Paragraphs ")
    assert grade_variant("fill", g.variants[0], "PARAGRAPH")
    assert not grade_variant("fill", g.variants[0], "")
    assert not grade_variant("fill", g.variants[0], "sentence")


# ---------- adaptive rules ------------------------------------------------------------------
def _ans(topic, group, variant, correct, ts, date="2026-12-01", style="rule_first", attempt=1):
    return {"topic_id": topic, "group_id": group, "variant_id": variant, "correct": correct,
            "created_at": ts, "date": date, "style": style, "attempt_no": attempt}


def test_variant_rotation_never_repeats_last_and_prefers_unseen():
    ids = ["a", "b", "c"]
    hist = [_ans("t", "g", "a", True, 1.0)]
    for _ in range(5):
        assert adaptive.choose_variant("g", ids, hist, seed="u") in ("b", "c")
    hist.append(_ans("t", "g", "b", True, 2.0))
    assert adaptive.choose_variant("g", ids, hist, seed="u") == "c"


def test_missed_variant_comes_back_before_a_mastered_one():
    ids = ["a", "b"]
    hist = [_ans("t", "g", "a", False, 1.0), _ans("t", "g", "b", True, 2.0), _ans("t", "g", "c", True, 3.0)]
    assert adaptive.choose_variant("g", ["a", "b", "c"], hist, seed="u") == "a"


def test_topic_status_transitions():
    assert adaptive.topic_status("t", []).status == "new"
    weak = [_ans("t", "g", "a", c, i) for i, c in enumerate([False, False, True, False])]
    assert adaptive.topic_status("t", weak).status == "weak"
    good = [_ans("t", "g", "a", True, i) for i in range(4)]
    assert adaptive.topic_status("t", good).status == "mastered"


def test_next_up_priorities_weak_then_review_then_new():
    topics = CourseStore().topics_of(COURSE)
    t1, t2 = topics[0].id, topics[1].id
    assert adaptive.next_up(topics, [], "2026-12-08")["reason_code"] == "new"
    assert adaptive.next_up(topics, [], "2026-12-08")["topic_id"] == t1

    weak = [_ans(t2, "g", "a", c, i) for i, c in enumerate([False, False, False, True])]
    pick = adaptive.next_up(topics, weak, "2026-12-08")
    assert (pick["reason_code"], pick["topic_id"]) == ("weak", t2)

    mastered = [_ans(t1, "g", "a", True, i, date="2026-12-01") for i in range(4)]
    pick = adaptive.next_up(topics, mastered, "2026-12-08")
    assert (pick["reason_code"], pick["topic_id"]) == ("review", t1)
    pick = adaptive.next_up(topics, mastered, "2026-12-01")  # same day: no review due, move on
    assert pick["reason_code"] == "new" and pick["topic_id"] == t2


def test_style_explores_then_exploits_what_works():
    topic = "t"
    seen, rows = set(), []
    for i in range(12):
        style, _ = adaptive.choose_style("u", topic, rows)
        seen.add(style)
        rows.append(_ans(topic, "g", f"v{i}", True, i, style=style))
    assert seen == set(adaptive.STYLES)  # tried all three before settling

    rows = []
    for style, ok in (("rule_first", False), ("example_first", True), ("quiz_first", False)):
        rows += [_ans(topic, "g", f"v{style}{i}", ok, i, style=style) for i in range(4)]
    picks = [adaptive.choose_style(f"user{i}", topic, rows)[0] for i in range(40)]
    assert picks.count("example_first") >= 28  # mostly the best style, some exploration


# ---------- routes --------------------------------------------------------------------------
@pytest.fixture
def auth(client):
    r = client.post("/api/auth/device", json={"device_id": f"course-{uuid.uuid4().hex[:8]}"})
    return {"Authorization": f"Bearer {r.json()['token']}"}


def test_course_listing_and_detail_hide_answers(client):
    assert COURSE in [c["id"] for c in client.get("/api/course/list").json()["courses"]]
    detail = client.get(f"/api/course/{COURSE}").json()
    assert detail["topic_count"] == 4 and len(detail["chapters"]) == 2
    topic = client.get(f"/api/course/{COURSE}/topics/tfng-vs-not-given").json()
    dumped = json.dumps(topic["questions"])
    assert '"answer"' not in dumped and '"explanation"' not in dumped
    assert topic["questions"][0]["variant"]["options"] == ["TRUE", "FALSE", "NOT GIVEN"]
    assert client.get(f"/api/course/{COURSE}/topics/nope").status_code == 404


def test_answer_flow_records_progress_and_rotates_variants(client, auth):
    first = client.get(f"/api/course/{COURSE}/topics/tfng-vs-not-given", headers=auth).json()
    q = first["questions"][0]
    res = client.post("/api/course/answer", headers=auth, json={
        "course_id": COURSE, "topic_id": "tfng-vs-not-given", "group_id": q["group_id"],
        "variant_id": q["variant"]["id"], "answer": "definitely wrong", "style": first["style"],
    }).json()
    assert res["correct"] is False and res["recorded"] is True and res["explanation"]
    second = client.get(f"/api/course/{COURSE}/topics/tfng-vs-not-given", headers=auth).json()
    assert second["questions"][0]["variant"]["id"] != q["variant"]["id"]  # fresh variant next time
    detail = client.get(f"/api/course/{COURSE}", headers=auth).json()
    tfng = detail["chapters"][0]["topics"][0]
    assert tfng["answered"] == 1 and tfng["status"] == "learning"


def test_open_tasks_are_not_auto_graded(client):
    r = client.post("/api/course/answer", json={
        "course_id": COURSE, "topic_id": "speaking-part2-structure", "group_id": "g-speak",
        "variant_id": "a", "answer": "anything"})
    assert r.status_code == 400


def test_next_up_requires_login_and_follows_progress(client, auth):
    bad = {"Authorization": "Bearer not-a-real-token"}
    assert client.get(f"/api/course/{COURSE}/next-up", headers=bad).status_code == 401
    pick = client.get(f"/api/course/{COURSE}/next-up", headers=auth).json()
    assert pick["reason_code"] == "new" and pick["topic_id"] == "tfng-vs-not-given"


def test_explain_is_capped_per_day(client, auth, monkeypatch):
    from backend.routes import course as course_routes

    monkeypatch.setattr(course_routes, "EXPLAIN_DAILY_LIMIT", 2)
    body = {"course_id": COURSE, "topic_id": "tfng-vs-not-given", "mode": "simpler"}
    assert client.post("/api/course/explain", headers=auth, json=body).status_code == 200
    r2 = client.post("/api/course/explain", headers=auth, json=body)
    assert r2.status_code == 200 and r2.json()["remaining_today"] == 0
    assert client.post("/api/course/explain", headers=auth, json=body).status_code == 429
