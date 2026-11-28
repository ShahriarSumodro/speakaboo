"""Tests for P3-06: Book Lessons (all 4 skills), Error-Linked Grammar Path, 5-Word Vocab Loop + Reuse + SRS, Pronunciation Ladder."""

import uuid
from fastapi.testclient import TestClient

from backend.main import app
from backend.models.user import MistakeLog
from backend.repositories import get_repository


def test_book_catalog_vocab_reuse_srs_and_error_linked_grammar(monkeypatch):
    monkeypatch.setenv("TEST_MODE", "true")
    client = TestClient(app)

    # 1. Book catalog covers all 4 skills + 7 book elements + 5-word Vocab Loop + 6-step Pronunciation Ladder
    cat_res = client.get("/api/book/catalog?bangla_help_enabled=true")
    assert cat_res.status_code == 200
    data = cat_res.json()
    skills_covered = {l["skill"] for l in data["lessons"]}
    assert skills_covered == {"reading", "listening", "writing", "speaking"}
    for lesson in data["lessons"]:
        for key in ("lesson", "strategy", "worked_example", "weak_vs_strong", "guided_practice", "timed_test", "review_checklist"):
            assert key in lesson and lesson[key]
        assert lesson["review_status"] != "teacher_checked"

    assert len(data["vocab_loops"]) >= 2
    assert len(data["vocab_loops"][0]["words"]) == 5
    assert data["vocab_loops"][0]["story_bn"]

    ladder = data["pronunciation_ladder"]
    assert [s["stage_key"] for s in ladder] == [
        "hear_difference", "word", "phrase", "stress", "sentence", "talk"
    ]

    # Switching Bangla off clears Bangla strings
    cat_en = client.get("/api/book/catalog?bangla_help_enabled=false")
    assert cat_en.json()["vocab_loops"][0]["story_bn"] == ""

    # 2. Grammar path adapts to user's own real mistakes
    auth_res = client.post("/api/auth/device", json={"device_id": f"book-dev-{uuid.uuid4().hex[:8]}"})
    uid = auth_res.json()["user_id"]
    headers = {"Authorization": f"Bearer {auth_res.json()['token']}"}

    empty_gram = client.get(f"/api/book/grammar/{uid}", headers=headers)
    assert empty_gram.status_code == 200
    assert empty_gram.json()["personalized"] is False

    import asyncio

    async def _seed_mistake():
        repo = await get_repository()
        await repo.log_mistake(MistakeLog(
            user_id=uid,
            category="article_usage",
            original="The education improves the society.",
            better="Education improves society.",
        ))

    asyncio.run(_seed_mistake())

    pers_gram = client.get(f"/api/book/grammar/{uid}", headers=headers)
    assert pers_gram.status_code == 200
    assert pers_gram.json()["personalized"] is True
    assert pers_gram.json()["modules"][0]["category"] == "article_usage"
    assert pers_gram.json()["modules"][0]["your_recent_slips"][0]["original"] == "The education improves the society."

    # 3. Vocab Loop reuse check rejects bare word list, accepts real contextual sentences, and saves to SRS
    bad_reuse = client.post("/api/book/vocab-loop/reuse", headers=headers, json={
        "loop_id": "vloop_urban_resilience",
        "response_text": "mitigate feasible",
    })
    assert bad_reuse.status_code == 200
    assert bad_reuse.json()["passed"] is False
    assert bad_reuse.json()["saved_to_srs_count"] == 0

    good_reuse = client.post("/api/book/vocab-loop/reuse", headers=headers, json={
        "loop_id": "vloop_urban_resilience",
        "response_text": (
            "Widening shaded drainage channels offers a feasible step for Dhaka wards. "
            "Over two monsoons, this pragmatic policy can mitigate street flooding noticeably."
        ),
    })
    assert good_reuse.status_code == 200
    assert good_reuse.json()["passed"] is True
    assert set(good_reuse.json()["reused_words"]) >= {"feasible", "pragmatic", "mitigate"}
    assert good_reuse.json()["saved_to_srs_count"] >= 3

    vocab_res = client.get(f"/api/learning/vocabulary/{uid}", headers=headers)
    assert vocab_res.status_code == 200
    words_in_srs = {w["word_or_phrase"] for w in vocab_res.json()}
    assert "mitigate" in words_in_srs
    assert "feasible" in words_in_srs

    # Privacy purge removes everything
    assert client.delete(f"/api/privacy/user/{uid}", headers=headers).status_code == 200
