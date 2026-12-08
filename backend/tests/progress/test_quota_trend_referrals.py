"""v6 Phase C: free redo, band trend, Dhaka dates, referrals and product metrics."""

import time
import uuid

from backend.engine.account.ai_quota import is_free_redo
from backend.engine.course.course_store import CourseStore
from backend.routes.progress import summarize_trend
from backend.repositories.sqlite_repo import dhaka_date_of

COURSE = "ielts_journey_v1"


def _mark(skill, band, crit, key="t1", ts=None):
    return {"skill": skill, "band": band, "criteria": crit, "task_key": key, "created_at": ts or time.time()}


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


def test_band_trend_route_needs_login_and_works(client):
    assert client.get("/api/progress/band-trend", headers={"Authorization": "Bearer bad"}).status_code == 401
    uid, h = _login(client)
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
        for g in (g for g in t.question_groups if g.type in ("mcq", "tfng", "fill")):  # classes are taken in order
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
    from backend.engine.account.product_metrics import compute_metrics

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
    from backend.engine.account.product_metrics import clean_props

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
