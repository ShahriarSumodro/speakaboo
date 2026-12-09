import time
import uuid

from backend.engine.course.course_store import get_course_store
from backend.engine.course.review import MAX_PER_CLASS, pick_review

COURSE = "ielts_journey_v1"


def _learner(client):
    r = client.post("/api/auth/device", json={"device_id": f"rv-{uuid.uuid4().hex[:8]}"}).json()
    return r["user_id"], {"Authorization": f"Bearer {r['token']}"}


def _finish_days(client, h, upto, right=True):
    store = get_course_store()
    for d in store.journey_days(COURSE):
        if d.day > upto:
            break
        t = client.get(f"/api/course/{COURSE}/topics/{d.id}", headers=h).json()
        for q in t["questions"]:
            g = next(g for g in d.question_groups if g.id == q["group_id"])
            v = next(v for v in g.variants if v.id == q["variant"]["id"])
            client.post("/api/course/answer", headers=h, json={"course_id": COURSE, "topic_id": d.id, "group_id": g.id, "variant_id": v.id, "answer": v.answer if right else "no idea"})


def test_review_is_empty_until_a_class_is_finished_then_comes_from_finished_classes_only(client):
    uid, h = _learner(client)
    assert client.get(f"/api/course/{COURSE}/review", headers=h).json()["items"] == []
    _finish_days(client, h, 3)
    items = client.get(f"/api/course/{COURSE}/review?count=8", headers=h).json()["items"]
    assert 1 <= len(items) <= 8
    assert {i["day"] for i in items} <= {1, 2, 3}  # never a class the learner has not done
    assert all(i["variant"]["options"] is not None and "answer" not in i["variant"] for i in items)  # the answer is not sent
    per_class = {}
    for i in items:
        per_class[i["topic_id"]] = per_class.get(i["topic_id"], 0) + 1
    assert max(per_class.values()) <= MAX_PER_CLASS


def test_questions_missed_come_back_first_and_review_counts_for_streak_with_a_daily_xp_cap(client):
    uid, h = _learner(client)
    _finish_days(client, h, 2, right=False)  # missed everything
    first = client.get(f"/api/course/{COURSE}/review?count=3", headers=h).json()["items"]
    assert first
    xp0 = client.get(f"/api/learning/progress/{uid}", headers=h).json()["xp"]
    # answer 12 review questions: the first 10 earn 2 XP each, then nothing; the streak is counted
    gained = []
    for _ in range(12):
        it = client.get(f"/api/course/{COURSE}/review?count=1", headers=h).json()["items"][0]
        r = client.post("/api/course/answer", headers=h, json={"course_id": COURSE, "topic_id": it["topic_id"], "group_id": it["group_id"], "variant_id": it["variant"]["id"], "answer": "x", "style": "review"}).json()
        gained.append(r["xp_earned"])
        assert r["day_completed"] is False
    assert gained[:10] == [2] * 10 and gained[10:] == [0, 0]
    prog = client.get(f"/api/learning/progress/{uid}", headers=h).json()
    assert prog["xp"] - xp0 == 20 and prog["current_streak"] >= 1


def test_review_prefers_recently_missed_and_long_unseen_questions():
    store = get_course_store()
    days = store.journey_days(COURSE)[:2]
    now = time.time()
    answers = []
    for d in days:
        for g in d.question_groups:
            if g.type in ("mcq", "tfng", "fill", "ynng"):
                answers.append({"topic_id": d.id, "group_id": g.id, "variant_id": g.variants[0].id, "correct": True, "created_at": now - 86400 * 5, "style": "", "date": ""})
    missed = next(a for a in answers if a["topic_id"] == days[1].id)
    missed["correct"] = False
    chosen = pick_review(days, answers, 3, now)
    assert (chosen[0][0].id, chosen[0][1].id) == (missed["topic_id"], missed["group_id"])
