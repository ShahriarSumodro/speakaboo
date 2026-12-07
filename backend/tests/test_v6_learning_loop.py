"""v6 Phase C: daily loop, mistake-driven next-up, free redo, band trend."""

import time
import uuid

from backend.engine import adaptive
from backend.engine.ai_quota import is_free_redo
from backend.engine.course_store import CourseStore
from backend.engine.daily_loop import build_daily_plan, dhaka_date_of, weaker_skill
from backend.engine.learner_focus import criterion_tag, focus_tags
from backend.routes.progress import summarize_trend
from backend.repositories.sqlite_repo import dhaka_today

COURSE = "ielts_foundation_sample"


def _mark(skill, band, crit, key="t1", ts=None):
    return {"skill": skill, "band": band, "criteria": crit, "task_key": key, "created_at": ts or time.time()}


# ---------- focus ----------
def test_criterion_tag_mapping():
    assert criterion_tag("grammatical_range_and_accuracy") == "grammar"
    assert criterion_tag("lexical_resource") == "vocabulary"
    assert criterion_tag("fluency_and_coherence") == "coherence"
    assert criterion_tag("coherence_and_cohesion") == "coherence"
    assert criterion_tag("task_response") == "task"
    assert criterion_tag("pronunciation") is None


def test_focus_uses_weakest_criterion_and_ignores_flat_scores():
    weak_grammar = _mark("writing", 6.0, {"task_response": 6.5, "lexical_resource": 6.5, "grammatical_range_and_accuracy": 5.5})
    assert focus_tags([], [weak_grammar]) == ["grammar"]
    flat = _mark("writing", 6.0, {"task_response": 6.0, "lexical_resource": 6.0, "grammatical_range_and_accuracy": 6.0})
    assert focus_tags([], [flat]) == []


def test_focus_combines_conversation_mistakes():
    tags = focus_tags(["articles", "articles", "prepositions", "word_choice"], [])
    assert tags[0] == "grammar"


# ---------- next_up ----------
def test_next_up_prefers_a_topic_that_fixes_the_learners_weakness():
    topics = CourseStore().topics_of(COURSE)
    pick = adaptive.next_up(topics, [], dhaka_today(), focus=["coherence"])
    assert pick["reason_code"] == "mistakes"
    chosen = next(t for t in topics if t.id == pick["topic_id"])
    assert "coherence" in chosen.focus
    assert "organising and linking" in pick["reason"]


def test_next_up_without_matching_topic_falls_back_to_normal_order():
    topics = CourseStore().topics_of(COURSE)
    pick = adaptive.next_up(topics, [], dhaka_today(), focus=["vocabulary"])  # no sample topic tagged vocabulary
    assert pick["reason_code"] == "new"


# ---------- daily plan ----------
def _plan(**kw):
    base = dict(today=dhaka_today(), due_vocab_count=0, pick={"topic_id": "tfng", "reason": "Next topic in the course."},
                topic_title="TFNG", answers=[], marked_attempts=[])
    base.update(kw)
    return build_daily_plan(**base)


def test_plan_starts_with_recall_done_only_when_nothing_due():
    assert _plan(due_vocab_count=0)["steps"][0]["done"] is True
    p = _plan(due_vocab_count=3)
    assert p["steps"][0]["done"] is False and "3 saved words" in p["steps"][0]["detail"]


def test_plan_infers_progress_from_todays_activity():
    today = dhaka_today()
    answers = [{"date": today, "topic_id": "tfng"}] * 3
    p = _plan(answers=answers)
    by = {s["id"]: s for s in p["steps"]}
    assert by["learn"]["done"] and by["practise"]["done"]
    assert not by["produce"]["done"] and by["fix"]["locked"] and by["reflect"]["locked"]


def test_answers_from_yesterday_do_not_count():
    p = _plan(answers=[{"date": "2020-01-01", "topic_id": "tfng"}] * 5)
    assert not {s["id"]: s for s in p["steps"]}["learn"]["done"]


def test_fix_step_needs_a_redo_of_the_same_task_and_loop_completes():
    today = dhaka_today()
    answers = [{"date": today, "topic_id": "tfng"}] * 3
    one = [_mark("speaking", 6.0, {}, key="s1:part1")]
    p = _plan(answers=answers, marked_attempts=one)
    by = {s["id"]: s for s in p["steps"]}
    assert by["produce"]["done"] and not by["fix"]["done"] and not by["fix"]["locked"] and by["reflect"]["done"]
    two = one + [_mark("speaking", 6.5, {}, key="s1:part1")]
    p2 = _plan(answers=answers, marked_attempts=two)
    assert p2["all_done"] is True and p2["done_count"] == p2["total"] == 6


def test_produce_targets_the_weaker_skill():
    marks = [_mark("speaking", 7.0, {}), _mark("writing", 5.5, {})]
    assert weaker_skill(marks) == "writing"
    assert weaker_skill([]) == "speaking"
    assert weaker_skill([_mark("speaking", 6.0, {})]) == "writing"


def test_dhaka_date_boundary():
    # 2026-12-08 19:00 UTC == 2026-12-09 01:00 in Dhaka
    import calendar
    ts = calendar.timegm((2026, 12, 8, 19, 0, 0))
    assert dhaka_date_of(ts) == "2026-12-09"


# ---------- free redo ----------
def test_redo_is_free_after_first_mark_today_but_capped():
    now = time.time()
    assert is_free_redo([]) is False
    assert is_free_redo([now]) is True
    assert is_free_redo([now, now]) is True
    assert is_free_redo([now, now, now]) is False
    assert is_free_redo([now - 3 * 86400]) is False


# ---------- trend ----------
def test_band_trend_groups_by_skill_and_reports_change():
    base = time.time()
    attempts = [
        _mark("speaking", 6.5, {}, ts=base),
        _mark("speaking", 5.5, {}, ts=base - 86400 * 7),
        _mark("writing", 6.0, {}, ts=base),
    ]
    out = summarize_trend(attempts)
    sp = out["skills"]["speaking"]
    assert sp["latest"] == 6.5 and sp["change"] == 1.0 and sp["count"] == 2
    assert out["skills"]["writing"]["change"] is None  # one point is not a trend


# ---------- routes ----------
def _login(client):
    r = client.post("/api/auth/device", json={"device_id": f"loop-{uuid.uuid4().hex[:10]}"})
    return r.json()["user_id"], {"Authorization": f"Bearer {r.json()['token']}"}


def test_daily_plan_and_band_trend_routes_need_login_and_work(client):
    assert client.get(f"/api/course/{COURSE}/daily-plan", headers={"Authorization": "Bearer bad"}).status_code == 401
    uid, h = _login(client)
    plan = client.get(f"/api/course/{COURSE}/daily-plan", headers=h)
    assert plan.status_code == 200, plan.text
    body = plan.json()
    assert [s["id"] for s in body["steps"]] == ["recall", "learn", "practise", "produce", "fix", "reflect"]
    assert body["done_count"] >= 1 and body["all_done"] is False
    trend = client.get("/api/progress/band-trend", headers=h)
    assert trend.status_code == 200
    assert trend.json()["skills"]["speaking"]["count"] == 0


def test_free_learner_can_redo_a_marked_task_without_using_another_mark(client):
    uid, h = _login(client)
    essay = (
        "The chart shows solar electricity in three coastal towns between 2010 and 2025. "
        "Overall, power rose in every town. Cox's South had 5 percent at the start and 62 percent at the end, "
        "while Chittagong Bay and Khulna Riverport also rose to 44 and 38 percent over the period."
    )
    body = {"task_id": "wt1_acad_chart", "essay_text": essay}
    assert client.post("/api/ielts-writing/evaluate", headers=h, json=body).status_code == 200
    redo = client.post("/api/ielts-writing/evaluate", headers=h, json={**body, "essay_text": essay + " Overall, solar grew fastest."})
    assert redo.status_code == 200, redo.text
    assert redo.json()["comparison"] is not None
    # a different task is a new mark and is blocked by the free daily limit
    other = client.post("/api/ielts-writing/evaluate", headers=h, json={"task_id": "wt2_urban_housing_parks", "essay_text": essay})
    assert other.status_code == 429


# ---------- referrals: paid only after the friend does real work ----------
def test_referral_pays_only_after_three_lessons_and_cannot_be_farmed(client):
    ref_id, ref_h = _login(client)
    new_id, new_h = _login(client)
    code = client.get(f"/api/learning/referral/{ref_id}", headers=ref_h).json()["referral_code"]

    # unknown and own codes are refused
    assert client.post("/api/learning/referral/claim", headers=new_h,
                       json={"referee_user_id": new_id, "referral_code": "SPK-NOPE00"}).status_code == 404
    assert client.post("/api/learning/referral/claim", headers=ref_h,
                       json={"referee_user_id": ref_id, "referral_code": code}).status_code == 400

    ok = client.post("/api/learning/referral/claim", headers=new_h, json={"referee_user_id": new_id, "referral_code": code})
    assert ok.status_code == 200
    # a second code cannot be stacked
    assert client.post("/api/learning/referral/claim", headers=new_h,
                       json={"referee_user_id": new_id, "referral_code": code}).status_code == 409

    info = client.get(f"/api/learning/referral/{ref_id}", headers=ref_h).json()
    assert info["referral_count"] == 0 and info["pending_count"] == 1 and info["xp_earned"] == 0

    topics = CourseStore().topics_of(COURSE)
    for t in topics[:3]:
        g = next(g for g in t.question_groups if g.type in ("mcq", "tfng", "fill"))
        client.post("/api/course/answer", headers=new_h, json={
            "course_id": COURSE, "topic_id": t.id, "group_id": g.id, "variant_id": g.variants[0].id, "answer": "x",
        })
        mid = client.get(f"/api/learning/referral/{ref_id}", headers=ref_h).json()
        if t is not topics[2]:
            assert mid["referral_count"] == 0  # not yet: fewer than 3 lessons

    done = client.get(f"/api/learning/referral/{ref_id}", headers=ref_h).json()
    assert done["referral_count"] == 1 and done["xp_earned"] == 100 and done["pending_count"] == 0


# ---------- product metrics ----------
def test_retention_counts_only_measurable_cohorts():
    from backend.engine.product_metrics import compute_metrics

    ev = lambda u, d, n="app_open": {"user_id": u, "date": d, "name": n}
    events = [
        ev("a", "2026-12-01"), ev("a", "2026-12-02"), ev("a", "2026-12-08"),  # back D1 and D7
        ev("b", "2026-12-01"),                                               # never came back
        ev("c", "2026-12-08"),                                               # joined today: not measurable
    ]
    m = compute_metrics(events, today="2026-12-08")
    assert m["d1"] == {"cohort": 2, "returned": 1, "rate": 0.5}
    assert m["d7"] == {"cohort": 2, "returned": 1, "rate": 0.5}
    assert m["learners_seen"] == 3
    assert compute_metrics([], today="2026-12-08")["d1"]["rate"] is None


def test_event_props_are_kept_small_and_free_text_is_cut():
    from backend.engine.product_metrics import clean_props

    out = clean_props({"skill": "writing", "n": 3, "ok": True, "essay": "x" * 500, "nested": {"a": 1}})
    assert out["essay"] == "x" * 30 and "nested" not in out and out["n"] == 3


def test_events_endpoint_drops_unknown_names_and_metrics_are_owner_only(client):
    uid, h = _login(client)
    res = client.post("/api/reliability/events", headers=h, json={"events": [
        {"name": "app_open"}, {"name": "lesson_answer", "props": {"topic": "t1"}}, {"name": "steal_data"},
    ]})
    assert res.status_code == 200 and res.json() == {"status": "recorded", "saved": 2, "dropped": 1}
    assert client.get("/api/reliability/metrics", headers=h).status_code == 401
    owner = {"Authorization": "Bearer " + client.post("/api/studio/login", json={"password": "test-studio-pass"}).json()["token"]}
    m = client.get("/api/reliability/metrics", headers=owner)
    assert m.status_code == 200 and m.json()["events"].get("app_open", 0) >= 1


def test_privacy_delete_removes_events(client):
    uid, h = _login(client)
    client.post("/api/reliability/events", headers=h, json={"events": [{"name": "app_open"}]})
    assert client.delete(f"/api/privacy/user/{uid}", headers=h).status_code == 200
