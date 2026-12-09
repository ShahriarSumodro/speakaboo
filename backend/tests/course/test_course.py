"""Course content validation, adaptive rules, and the class routes (all on the IELTS journey course)."""

import json
import shutil
import uuid

import pytest

from backend.engine.course import adaptive
from backend.engine.course.course_store import COURSES_ROOT, CourseStore, QuestionGroup, grade_variant, lint_topic

COURSE = "ielts_journey_v1"
DAY1 = "day-01-how-ielts-works"
DAY10 = "day-10-reading-tfng"


def _group(topic_id: str, group_id: str):
    topic = CourseStore().get_topic(COURSE, topic_id)
    return next(g for g in topic.question_groups if g.id == group_id)


# ---------- content validation -------------------------------------------------------------
LONGEST_OPTION_CLASSES_STILL_TO_FIX = 33  # ratchet: lower this when scripts/lengthen_options.py has fixed more classes


def test_course_loads_clean_and_lints_clean():
    store = CourseStore()
    assert store.errors == []
    topics = store.topics_of(COURSE)
    assert len(topics) >= 14
    long_option_classes = 0
    for t in topics:
        warnings = lint_topic(t)
        # Classes whose right answer is the longest option are being rewritten by scripts/improve_content.ps1 (AI, free quota, slow).
        # Everything else must be clean; the number of such classes may only go DOWN. Lower the baseline as the script fixes classes; target 0.
        long_option_classes += any("longest option" in w for w in warnings)
        assert [w for w in warnings if "longest option" not in w] == [], (t.id, warnings)
    assert long_option_classes <= LONGEST_OPTION_CLASSES_STILL_TO_FIX, f"{long_option_classes} classes have guessable options (allowed {LONGEST_OPTION_CLASSES_STILL_TO_FIX}); run scripts/improve_content.ps1"


def test_invalid_content_is_rejected_not_served(tmp_path):
    dst = tmp_path / COURSE
    shutil.copytree(COURSES_ROOT / COURSE, dst)
    bad = dst / "topics" / f"{DAY1}.json"
    data = json.loads(bad.read_text(encoding="utf-8"))
    mcq = next(g for g in data["question_groups"] if g["type"] == "mcq")
    mcq["variants"][0]["answer"] = "an option that does not exist"
    bad.write_text(json.dumps(data), encoding="utf-8")
    store = CourseStore(tmp_path)
    assert any(DAY1 in e and "not one of the options" in e for e in store.errors)
    assert store.get_topic(COURSE, DAY1) is None
    assert store.get_topic(COURSE, DAY10) is not None


def test_group_validation_rules():
    with pytest.raises(ValueError):
        QuestionGroup(id="g", type="tfng", skill_tag="x", variants=[{"id": "a", "stem": "abc", "answer": "MAYBE", "explanation": "e"}])
    with pytest.raises(ValueError):
        QuestionGroup(id="g", type="fill", skill_tag="x", variants=[{"id": "a", "stem": "abc ___", "answer": "x"}])  # no explanation


def test_grading_is_forgiving_about_case_and_spacing():
    v = _group(DAY1, "writing-numbers").variants[0]
    assert grade_variant("fill", v, f"  {v.answer.upper()} ")
    assert not grade_variant("fill", v, "")
    assert not grade_variant("fill", v, "definitely not it")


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
    hist = [_ans("t", "g", "a", False, 1.0), _ans("t", "g", "b", True, 2.0), _ans("t", "g", "c", True, 3.0)]
    assert adaptive.choose_variant("g", ["a", "b", "c"], hist, seed="u") == "a"


def test_topic_status_transitions():
    assert adaptive.topic_status("t", []).status == "new"
    weak = [_ans("t", "g", "a", c, i) for i, c in enumerate([False, False, True, False])]
    assert adaptive.topic_status("t", weak).status == "weak"
    good = [_ans("t", "g", "a", True, i) for i in range(4)]
    assert adaptive.topic_status("t", good).status == "mastered"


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


def test_class_hides_answers(client):
    topic = client.get(f"/api/course/{COURSE}/topics/{DAY10}").json()
    dumped = json.dumps(topic["questions"])
    assert '"answer"' not in dumped and '"explanation"' not in dumped
    tfng = next(q for q in topic["questions"] if q["type"] == "tfng")
    assert tfng["variant"]["options"] == ["TRUE", "FALSE", "NOT GIVEN"]
    assert client.get(f"/api/course/{COURSE}/topics/nope").status_code == 404


def _finish_days_before(client, auth, last_day: int):
    """Classes are taken in order, so a learner must finish the earlier days before Day `last_day`."""
    days = client.get(f"/api/course/{COURSE}/journey", headers=auth).json()["days"]
    for d in (x for x in days if x["day"] < last_day):
        topic = client.get(f"/api/course/{COURSE}/topics/{d['topic_id']}", headers=auth).json()
        for q in topic["questions"]:
            client.post("/api/course/answer", headers=auth, json={
                "course_id": COURSE, "topic_id": d["topic_id"], "group_id": q["group_id"],
                "variant_id": q["variant"]["id"], "answer": (q["variant"]["options"] or ["x"])[0], "style": topic["style"],
            })


def test_answer_flow_records_progress_and_rotates_variants(client, auth):
    _finish_days_before(client, auth, 10)
    first = client.get(f"/api/course/{COURSE}/topics/{DAY10}", headers=auth).json()
    q = first["questions"][0]
    res = client.post("/api/course/answer", headers=auth, json={
        "course_id": COURSE, "topic_id": DAY10, "group_id": q["group_id"],
        "variant_id": q["variant"]["id"], "answer": "definitely wrong", "style": first["style"],
    }).json()
    assert res["correct"] is False and res["recorded"] is True and res["explanation"]
    second = client.get(f"/api/course/{COURSE}/topics/{DAY10}", headers=auth).json()
    assert second["questions"][0]["variant"]["id"] != q["variant"]["id"]  # fresh variant next time
    assert second["topic"]["answered"] == 1 and second["topic"]["status"] == "learning"


def test_unknown_group_is_not_graded(client):
    r = client.post("/api/course/answer", json={
        "course_id": COURSE, "topic_id": DAY1, "group_id": "no-such-group", "variant_id": "a", "answer": "x"})
    assert r.status_code == 404


def test_explain_is_capped_per_day(client, auth, monkeypatch):
    from backend.routes import course as course_routes

    monkeypatch.setattr(course_routes, "EXPLAIN_DAILY_LIMIT", 2)
    body = {"course_id": COURSE, "topic_id": DAY10, "mode": "simpler"}
    assert client.post("/api/course/explain", headers=auth, json=body).status_code == 200
    r2 = client.post("/api/course/explain", headers=auth, json=body)
    assert r2.status_code == 200 and r2.json()["remaining_today"] == 0
    assert client.post("/api/course/explain", headers=auth, json=body).status_code == 429
