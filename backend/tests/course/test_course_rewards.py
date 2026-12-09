import uuid

from backend.engine.course.course_store import get_course_store

COURSE = "ielts_journey_v1"
TOPIC = "day-03-paraphrasing"


def _learner(client):
    r = client.post("/api/auth/device", json={"device_id": f"rw-{uuid.uuid4().hex[:8]}"}).json()
    return r["user_id"], {"Authorization": f"Bearer {r['token']}"}


def _finish_days_before(client, h, day):
    """Classes are read in order: finish the earlier days first (answering everything, right or wrong)."""
    for d in get_course_store().journey_days(COURSE):
        if d.day >= day:
            break
        t = client.get(f"/api/course/{COURSE}/topics/{d.id}", headers=h).json()
        for q in t["questions"]:
            client.post("/api/course/answer", headers=h, json={"course_id": COURSE, "topic_id": d.id, "group_id": q["group_id"], "variant_id": q["variant"]["id"], "answer": "x"})


def _answer_everything(client, h, right: bool):
    t = client.get(f"/api/course/{COURSE}/topics/{TOPIC}", headers=h).json()
    topic = get_course_store().get_topic(COURSE, TOPIC)
    out = []
    for q in t["questions"]:
        group = next(g for g in topic.question_groups if g.id == q["group_id"])
        variant = next(v for v in group.variants if v.id == q["variant"]["id"])
        given = variant.answer if right else "definitely not this"
        out.append(client.post("/api/course/answer", headers=h, json={"course_id": COURSE, "topic_id": TOPIC, "group_id": q["group_id"], "variant_id": variant.id, "answer": given}).json())
    return out


def test_finishing_a_class_earns_xp_a_streak_and_the_classs_words_but_repeating_does_not_farm_xp(client):
    uid, h = _learner(client)
    _finish_days_before(client, h, 3)
    before = client.get(f"/api/learning/progress/{uid}", headers=h).json()
    results = _answer_everything(client, h, right=True)
    assert all(r["correct"] for r in results)
    assert sum(r["xp_earned"] for r in results) == 10 * len(results) + 50  # right answers + the day bonus
    assert [r["day_completed"] for r in results].count(True) == 1 and results[-1]["day_completed"]
    after = client.get(f"/api/learning/progress/{uid}", headers=h).json()
    assert after["xp"] - before["xp"] == 10 * len(results) + 50 and after["current_streak"] >= 1
    words = client.get(f"/api/learning/vocabulary/{uid}", headers=h).json()
    cards = get_course_store().get_topic(COURSE, TOPIC).class_plan.flashcards
    assert {w["word_or_phrase"] for w in words} >= {c.front.strip().lower() for c in cards} and cards
    assert results[-1]["words_added"] == len(cards)
    # again: nothing more to earn, and no second day bonus
    again = _answer_everything(client, h, right=True)
    assert sum(r["xp_earned"] for r in again) == 0 and not any(r["day_completed"] for r in again)


def test_a_wrong_first_answer_still_earns_a_little_for_trying(client):
    uid, h = _learner(client)
    _finish_days_before(client, h, 3)
    results = _answer_everything(client, h, right=False)
    assert not any(r["correct"] for r in results)
    assert results[0]["xp_earned"] == 3  # effort counts; only the first answer to each question
    assert results[-1]["day_completed"]  # a class is done when everything was answered, as before
