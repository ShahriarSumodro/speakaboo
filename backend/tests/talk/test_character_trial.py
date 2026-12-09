"""
Tests for Phase 4: Character Experience, Preview-Before-Buy, and 2-Minute Free Trial.
"""

import json
import uuid
import pytest
from fastapi.testclient import TestClient

from backend.engine.talk.characters import CHARACTERS_DIR
from backend.main import app
from backend.repositories import get_repository
from backend.models.user import Entitlement

client = TestClient(app)

_LOCKED = CHARACTERS_DIR / "locked_pal.json"


@pytest.fixture(autouse=True)
def locked_character():
    """The product ships two free characters, so the paid-character rules are tested with a temporary locked one."""
    data = json.loads((CHARACTERS_DIR / "zappo.json").read_text(encoding="utf-8"))
    data.update({"id": "locked_pal", "name": "Locked Pal", "locked": True, "price_bdt": 350, "personality_traits": ["Observant", "Calm"]})
    _LOCKED.write_text(json.dumps(data), encoding="utf-8")
    yield
    _LOCKED.unlink(missing_ok=True)


@pytest.mark.asyncio
async def test_locked_character_allows_2_minute_trial_and_caps():
    repo = await get_repository()
    user_id = f"trial-user-{uuid.uuid4()}"
    character_id = "locked_pal"  # Locked character (350 BDT)

    # 1. Before trial, user should be able to start conversation
    res = client.post("/api/conversation/start", json={"user_id": user_id, "character_id": character_id})
    assert res.status_code == 200, res.text
    assert res.json().get("is_trial") is True
    assert res.json().get("trial_seconds_remaining") == 120
    conv_id = res.json()["conversation_id"]

    # 2. Check usage is currently 0
    used = await repo.get_character_usage_seconds(user_id, character_id)
    assert used == 0.0

    # 3. Increment trial to 60 seconds (still within 2 minutes)
    await repo.increment_character_usage_seconds(user_id, character_id, 60.0)
    res = client.post("/api/conversation/start", json={"user_id": user_id, "character_id": character_id})
    assert res.status_code == 200
    assert res.json().get("is_trial") is True
    assert res.json().get("trial_seconds_remaining") == 60

    # 4. Increment trial to 120 seconds (exhausting the free trial)
    await repo.increment_character_usage_seconds(user_id, character_id, 60.0)
    res = client.post("/api/conversation/start", json={"user_id": user_id, "character_id": character_id})
    assert res.status_code == 403
    assert "2-minute free trial" in res.json()["detail"]
    assert "IELTS Pass" in res.json()["detail"]

    # 5. After unlocking the character with an entitlement, access is restored
    await repo.add_entitlement(Entitlement(
        id=f"ent-{uuid.uuid4()}",
        user_id=user_id,
        type="character",
        value=character_id,
    ))
    res = client.post("/api/conversation/start", json={"user_id": user_id, "character_id": character_id})
    assert res.status_code == 200


@pytest.mark.asyncio
async def test_character_voice_preview_endpoint():
    res = client.get("/api/characters/dr_theo/preview-audio")
    assert res.status_code == 200
    assert len(res.content) > 0


@pytest.mark.asyncio
async def test_character_detail_metadata():
    res = client.get("/api/characters/locked_pal")
    assert res.status_code == 200
    data = res.json()
    assert data["name"] == "Locked Pal"
    assert data["locked"] is True
    assert data["price_bdt"] == 350
    assert "Observant" in data["personality_traits"]
    assert len(data["sample_lines"]) > 0
