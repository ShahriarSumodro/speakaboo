"""
Tests for learning endpoints (progress, missions, scenarios, topics, shadowing)
and confirmation that retired parent routes are unmounted.
"""

import os
import tempfile
import pytest

from backend.repositories.sqlite_repo import SqliteRepository, dhaka_today
from backend.repositories import set_repository
from backend.models.user import User, Plan
from backend.models.learning import VocabularyItem


@pytest.fixture
async def seeded_repo():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    repo = SqliteRepository(path)
    await repo.initialize()
    set_repository(repo)

    user = User(id="learner-101", device_id="device-learner-101", display_name="Aarif", plan=Plan.FREE)
    await repo.create_user(user)

    today = dhaka_today()
    await repo.increment_usage("learner-101", minutes=12.5, date=today)
    await repo.record_activity("learner-101", xp_earned=150, date=today)

    await repo.add_vocabulary(VocabularyItem(user_id="learner-101", word_or_phrase="generous"))
    await repo.add_vocabulary(VocabularyItem(user_id="learner-101", word_or_phrase="diligent"))
    await repo.add_vocabulary(VocabularyItem(user_id="learner-101", word_or_phrase="perseverance"))

    yield repo
    await repo.close()
    os.unlink(path)


def test_retired_parent_routes_return_404(seeded_repo, client):
    """Retired parent dashboard routes must not be mounted in v4."""
    assert client.get("/api/parent/learner-101/summary").status_code == 404
    assert client.get("/api/parent/learner-101/safety-flags").status_code == 404
    assert client.post("/api/auth/set-parent-pin", json={"pin": "1234"}).status_code == 404


def test_learning_routes(seeded_repo, client):
    """Test learning endpoints (progress, missions, scenarios, topics, shadowing)."""
    p_res = client.get("/api/learning/progress/learner-101")
    assert p_res.status_code == 200
    assert p_res.json()["xp"] >= 150

    m_res = client.get("/api/learning/missions/learner-101")
    assert m_res.status_code == 200
    assert len(m_res.json()) >= 4

    s_res = client.get("/api/learning/scenarios")
    assert s_res.status_code == 200
    assert len(s_res.json()) >= 5

    comp_res = client.post("/api/learning/scenarios/job_interview/complete/learner-101")
    assert comp_res.status_code == 200
    assert comp_res.json()["status"] == "completed"

    t_res = client.get("/api/learning/topics")
    assert t_res.status_code == 200
    assert len(t_res.json()) >= 3

    sh_res = client.get("/api/learning/shadowing/scripts")
    assert sh_res.status_code == 200
    assert len(sh_res.json()) >= 3

    eval_res = client.post(
        "/api/learning/shadowing/evaluate",
        json={
            "user_id": "learner-101",
            "script_id": "script_morning_market",
            "transcript": "Early every morning the town bazaar fills with fresh tea and fruits",
            "duration_seconds": 6.0,
        },
    )
    assert eval_res.status_code == 200
    eval_data = eval_res.json()
    assert "accuracy_score" in eval_data
    assert "pace_wpm" in eval_data
    assert eval_data["xp_earned"] > 0
