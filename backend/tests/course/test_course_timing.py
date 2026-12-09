from backend.engine.course.course_store import get_course_store, lint_topic
from backend.engine.course.timing import estimate_minutes

COURSE = "ielts_journey_v1"


def test_every_class_advertises_the_time_it_really_takes():
    store = get_course_store()
    drift = []
    for d in store.journey_days(COURSE):
        real = estimate_minutes(d.model_dump())
        if abs(real - d.estimated_minutes) >= max(10, 0.4 * real):
            drift.append((d.day, d.estimated_minutes, real))
    assert drift == [], f"advertised minutes do not match the class (day, advertised, real): {drift[:5]}. Run scripts/recompute_minutes.py"


def test_a_longer_class_is_estimated_as_longer():
    store = get_course_store()
    d = store.journey_days(COURSE)[2].model_dump()
    base = estimate_minutes(d)
    d["question_groups"] = d["question_groups"] * 4  # four times the practice
    assert estimate_minutes(d) > base


def test_the_linter_reports_both_new_problems():
    store = get_course_store()
    t = store.journey_days(COURSE)[2]
    t2 = t.model_copy(update={"estimated_minutes": 90})
    assert any("advertised 90 min" in w for w in lint_topic(t2))
