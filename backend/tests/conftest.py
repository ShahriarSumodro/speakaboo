"""
Pytest configuration and shared fixtures for Speakaboo backend tests.
"""

import os
# Ensure test mode is enabled for automated unit tests so mock providers are permitted
os.environ["TEST_MODE"] = "true"

import tempfile
import pytest

os.environ.setdefault("LISTENING_AUDIO_DIR", tempfile.mkdtemp(prefix="speakaboo_listen_"))
from fastapi.testclient import TestClient

from backend.main import app


@pytest.fixture
def client():
    """Create a test client for the FastAPI app."""
    with TestClient(app) as c:
        yield c


@pytest.fixture
def characters_dir(tmp_path, monkeypatch):
    """A private copy of the character folder. Tests that add characters write here, never into backend/content
    (the dev server watches that folder and would restart mid-conversation)."""
    import shutil
    from backend.engine.talk import characters

    copy = tmp_path / "characters"
    shutil.copytree(characters.CHARACTERS_DIR, copy)
    monkeypatch.setattr(characters, "CHARACTERS_DIR", copy)
    return copy


def grant_test_pass(client, user_id: str, headers: dict) -> None:
    """Give a test learner an active pass through the real manual-payment + owner-approval flow."""
    import uuid

    trx = f"TRX{uuid.uuid4().hex[:8].upper()}"
    res = client.post(
        "/api/payment/manual-trxid",
        headers=headers,
        json={"user_id": user_id, "gateway": "bkash", "trx_id": trx, "purpose": "pass_30d"},
    )
    assert res.status_code == 200, res.text
    token = client.post("/api/studio/login", json={"password": "test-studio-pass"}).json()["token"]
    ok = client.post(f"/api/payment/manual-approve/direct_{trx}", headers={"Authorization": f"Bearer {token}"})
    assert ok.status_code == 200, ok.text
