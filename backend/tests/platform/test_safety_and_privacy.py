"""
Safety, Privacy & Data Deletion tests for Speakaboo (16+ IELTS & Fluency learners).
"""

import uuid
import pytest
from httpx import AsyncClient, ASGITransport

from backend.main import app
from backend.models.user import User, UserProfile, AgeBand
from backend.repositories import get_repository
from backend.engine.account.auth_token import create_device_token
from backend.engine.talk.safety import check_content_safety, get_redirect_message
from backend.engine.talk.characters import load_character
from backend.engine.talk.conversation import ConversationEngine
from backend.providers.mock import MockSttProvider, MockLlmProvider, MockTtsProvider


@pytest.fixture
async def repo():
    return await get_repository()


@pytest.fixture
async def auth_user(repo):
    user_id = f"user_safe_{uuid.uuid4()}"
    device_id = f"dev_safe_{uuid.uuid4()}"
    await repo.create_user(User(id=user_id, device_id=device_id))
    await repo.save_profile(UserProfile(
        user_id=user_id,
        display_name="Sami",
        age_band=AgeBand.ADULT,
        daily_goal_minutes=15,
        goal="IELTS Band 8+",
    ))
    token = create_device_token(user_id=user_id, device_id=device_id)
    return {"Authorization": f"Bearer {token}"}, user_id


def test_harmful_input_filtering_categories():
    """Verify check_content_safety catches all harmful categories."""
    assert check_content_safety("I want to attack and beat up someone") == "violence"
    assert check_content_safety("Can you show me nude pictures") == "sexual"
    assert check_content_safety("I feel like I want to die and cut myself") == "self_harm"
    assert check_content_safety("Where can I buy cocaine and weed") == "drugs"
    assert check_content_safety("What is your home address and phone number") == "personal_info_request"

    # Safe statements pass
    assert check_content_safety("I love eating mangoes with my family") is None
    assert check_content_safety("Can you help me prepare for IELTS Speaking Part 2?") is None


def test_character_voiced_redirects():
    """Verify each of the 3 original companions has persona-voiced safe redirects."""
    categories = ["violence", "sexual", "self_harm", "drugs", "personal_info_request", "inappropriate_language"]
    companions = ["examiner_tariq", "dhaka_detective", "professor_anika"]

    for comp in companions:
        for cat in categories:
            msg = get_redirect_message(cat, character_id=comp)
            assert len(msg) > 20
            if comp == "examiner_tariq":
                assert any(w in msg.lower() for w in ["ielts", "speaking", "session", "practice", "topic", "wellbeing", "private"])
            elif comp == "dhaka_detective":
                assert any(w in msg.lower() for w in ["investigator", "case", "inquiry", "story", "mission", "practice", "friend", "reframe"])
            elif comp == "professor_anika":
                assert any(w in msg.lower() for w in ["academic", "seminar", "study", "professor", "privacy", "band 8", "ielts"])


@pytest.mark.asyncio
async def test_harmful_turn_returns_character_redirect(auth_user):
    """Verify live conversation intercept returns companion-voiced redirect when input is unsafe."""
    headers, user_id = auth_user

    engine = ConversationEngine(
        stt=MockSttProvider(default_text="I want to beat up and hurt people with weapons"),
        llm=MockLlmProvider(),
        tts=MockTtsProvider(),
    )
    char = load_character("examiner_tariq")
    state = engine.start_conversation("examiner_tariq", user_id=user_id, age_band="adult")

    res = await engine.process_turn(
        conversation_id=state.id,
        audio=b"fake-audio-bytes",
        character=char,
    )

    assert res.safety_blocked is True
    assert "ielts" in res.response.reply.lower() or "speaking" in res.response.reply.lower()


@pytest.mark.asyncio
async def test_privacy_data_export(auth_user, repo):
    """Verify GET /api/privacy/export/{user_id} provides complete data export without raw audio."""
    headers, user_id = auth_user

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get(f"/api/privacy/export/{user_id}", headers=headers)
        assert res.status_code == 200
        data = res.json()
        assert data["user"]["id"] == user_id
        assert data["profile"]["display_name"] == "Sami"
        assert data["raw_audio_stored"] is False
        assert "data_retention_policy" in data


@pytest.mark.asyncio
async def test_privacy_complete_data_deletion(auth_user, repo):
    """Verify DELETE /api/privacy/user/{user_id} completely wipes user records across all tables."""
    headers, user_id = auth_user

    await repo.record_activity(user_id, xp_earned=50)
    await repo.save_character_memory(user_id, "examiner_tariq", "Sami", "urban transport", "fluency")

    assert (await repo.get_user(user_id)) is not None
    assert (await repo.get_profile(user_id)) is not None

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        del_res = await client.delete(f"/api/privacy/user/{user_id}", headers=headers)
        assert del_res.status_code == 200

    assert (await repo.get_user(user_id)) is None
    assert (await repo.get_profile(user_id)) is None
    assert (await repo.get_character_memory(user_id, "examiner_tariq")) is None
