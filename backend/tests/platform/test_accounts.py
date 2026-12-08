"""Email accounts: the same learner on the app and on the website."""

import uuid

from fastapi.testclient import TestClient


def _email():
    return f"learner-{uuid.uuid4().hex[:8]}@example.com"


def test_register_keeps_guest_progress_and_login_works_anywhere(client: TestClient):
    device = f"guest-{uuid.uuid4().hex[:10]}"
    guest = client.post("/api/auth/device", json={"device_id": device}).json()
    email = _email()
    reg = client.post("/api/auth/register", json={"email": email, "password": "correct horse", "display_name": "Mina", "device_id": device})
    assert reg.status_code == 200, reg.text
    assert reg.json()["user_id"] == guest["user_id"]  # the guest's progress carries over
    assert reg.json()["display_name"] == "Mina"

    web = client.post("/api/auth/login", json={"email": email.upper(), "password": "correct horse"})
    assert web.status_code == 200 and web.json()["user_id"] == guest["user_id"]
    headers = {"Authorization": f"Bearer {web.json()['token']}"}
    me = client.get("/api/auth/me", headers=headers).json()
    assert me["has_account"] is True and me["email"] == email
    assert client.get("/api/auth/profile", headers=headers).status_code == 200


def test_bad_logins_and_duplicates_are_refused(client: TestClient):
    email = _email()
    assert client.post("/api/auth/register", json={"email": email, "password": "correct horse"}).status_code == 200
    assert client.post("/api/auth/register", json={"email": email, "password": "another one 123"}).status_code == 409
    assert client.post("/api/auth/login", json={"email": email, "password": "wrong password"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": _email(), "password": "correct horse"}).status_code == 401
    assert client.post("/api/auth/register", json={"email": "not-an-email", "password": "correct horse"}).status_code == 400
    assert client.post("/api/auth/register", json={"email": _email(), "password": "short"}).status_code == 422


def test_device_with_an_account_cannot_be_taken_over(client: TestClient):
    device = f"guest-{uuid.uuid4().hex[:10]}"
    first = client.post("/api/auth/register", json={"email": _email(), "password": "correct horse", "device_id": device}).json()
    second = client.post("/api/auth/register", json={"email": _email(), "password": "correct horse", "device_id": device}).json()
    assert first["user_id"] != second["user_id"]


def test_passwords_are_hashed():
    from backend.engine.account.passwords import hash_password, verify_password

    h = hash_password("correct horse")
    assert "correct horse" not in h and verify_password("correct horse", h) and not verify_password("nope", h)
