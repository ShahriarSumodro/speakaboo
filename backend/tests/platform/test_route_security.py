"""v6 Phase A: payments and AI routes cannot be abused by anonymous or other users."""

import uuid

from tests.conftest import grant_test_pass


def _login(client, tag="sec"):
    r = client.post("/api/auth/device", json={"device_id": f"{tag}-{uuid.uuid4().hex[:10]}"})
    assert r.status_code == 200
    return r.json()["user_id"], {"Authorization": f"Bearer {r.json()['token']}"}


def _owner(client):
    token = client.post("/api/studio/login", json={"password": "test-studio-pass"}).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_refund_requires_studio_owner_not_just_any_learner(client):
    uid, headers = _login(client)
    res = client.post("/api/payment/refund", headers=headers, json={"payment_id": "x"})
    assert res.status_code == 401


def test_cannot_read_or_create_payments_for_another_user(client):
    _, mine = _login(client, "me")
    victim, _ = _login(client, "victim")
    # TEST_MODE lets the shared test identity bypass; a real signed-in learner must be blocked.
    assert client.get(f"/api/payment/entitlements/{victim}", headers=mine).status_code == 403
    res = client.post(
        "/api/payment/checkout",
        headers=mine,
        json={"user_id": victim, "gateway": "bkash", "purpose": "pass_30d"},
    )
    assert res.status_code == 403


def test_manual_trxid_does_not_grant_until_owner_approves(client):
    uid, headers = _login(client)
    trx = f"TRX{uuid.uuid4().hex[:8].upper()}"
    res = client.post(
        "/api/payment/manual-trxid",
        headers=headers,
        json={"trx_id": trx, "purpose": "pass_30d", "gateway": "bkash"},
    )
    assert res.status_code == 200
    assert res.json()["status"] == "pending_review"
    assert client.get(f"/api/payment/entitlements/{uid}", headers=headers).json() == []
    # learner cannot approve their own payment
    assert client.post(f"/api/payment/manual-approve/direct_{trx}", headers=headers).status_code == 401
    ok = client.post(f"/api/payment/manual-approve/direct_{trx}", headers=_owner(client))
    assert ok.status_code == 200
    assert len(client.get(f"/api/payment/entitlements/{uid}", headers=headers).json()) == 1


def test_manual_trxid_rejection_grants_nothing(client):
    uid, headers = _login(client)
    trx = f"TRX{uuid.uuid4().hex[:8].upper()}"
    client.post("/api/payment/manual-trxid", headers=headers, json={"trx_id": trx, "purpose": "pass_30d"})
    rej = client.post(f"/api/payment/manual-approve/direct_{trx}?approve=false", headers=_owner(client))
    assert rej.json()["status"] == "rejected"
    assert client.get(f"/api/payment/entitlements/{uid}", headers=headers).json() == []


def test_webhook_needs_valid_signature_outside_sandbox(client, monkeypatch):
    import hashlib
    import hmac
    import json

    from backend.routes import payment as pay_mod

    class Pay:
        sandbox_mode = False
        webhook_secret = "s3cret"

    class S:
        payment = Pay()

    monkeypatch.setattr(pay_mod, "load_settings", lambda: S())
    body = json.dumps({"payment_id": "p1"}).encode()
    bad = client.post("/api/payment/webhook", content=body, headers={"x-signature": "nope"})
    assert bad.status_code == 401
    good_sig = hmac.new(b"s3cret", body, hashlib.sha256).hexdigest()
    ok = client.post("/api/payment/webhook", content=body, headers={"x-signature": good_sig})
    assert ok.status_code == 200
    Pay.webhook_secret = ""
    assert client.post("/api/payment/webhook", content=body).status_code == 503


def test_production_refuses_fake_payment_sandbox(monkeypatch):
    import pytest

    from backend import config

    monkeypatch.delenv("TEST_MODE", raising=False)
    monkeypatch.setenv("DEBUG", "false")
    monkeypatch.setenv("PAYMENT_SANDBOX_MODE", "true")
    monkeypatch.setenv("GROQ_API_KEY", "x")
    settings = config.load_settings()
    with pytest.raises(RuntimeError, match="PAYMENT_SANDBOX_MODE"):
        config.validate_providers(settings)


def test_payment_sandbox_defaults_off_when_not_debug(monkeypatch):
    from backend import config

    monkeypatch.delenv("TEST_MODE", raising=False)
    monkeypatch.delenv("PAYMENT_SANDBOX_MODE", raising=False)
    monkeypatch.setenv("DEBUG", "false")
    assert config.load_settings().payment.sandbox_mode is False


def test_ai_routes_require_login(client):
    from backend.main import app
    from fastapi.testclient import TestClient

    # Real auth: the TEST_MODE anonymous bypass only applies when no Authorization header is sent,
    # so send a garbage token to prove the routes check tokens at all.
    bad = {"Authorization": "Bearer not-a-real-token"}
    for path, body in (
        ("/api/ielts-writing/evaluate", {"task_id": "wt1_acad_chart", "essay_text": "x " * 40}),
        ("/api/ielts-writing/evaluate-combined", {"task1_id": "a", "task1_text": "x", "task2_id": "b", "task2_text": "y"}),
        ("/api/ielts-speaking/evaluate", {"set_id": "s", "part": "part1", "mode": "learn", "prompt": "p", "transcript": "t", "duration_seconds": 5}),
        ("/api/conversation/start", {"user_id": "u", "character_id": "examiner_tariq"}),
    ):
        assert client.post(path, headers=bad, json=body).status_code == 401, path


def test_free_learner_gets_one_writing_mark_a_day_then_429_and_pass_unlocks_more(client):
    uid, headers = _login(client, "quota")
    essay = (
        "The chart shows solar electricity in three coastal towns between 2010 and 2025. "
        "Overall, power rose in every town. Cox's South had 5 percent at the start and 62 percent at the end, "
        "while Chittagong Bay and Khulna Riverport also rose to 44 and 38 percent respectively over the period."
    )
    body = {"task_id": "wt1_acad_chart", "essay_text": essay}
    first = client.post("/api/ielts-writing/evaluate", headers=headers, json=body)
    assert first.status_code == 200, first.text
    # a *new* task needs another mark (re-marking the same task is a free redo, see test_v6_learning_loop)
    second = client.post(
        "/api/ielts-writing/evaluate", headers=headers, json={**body, "task_id": "wt2_urban_housing_parks"}
    )
    assert second.status_code == 429
    assert second.json()["detail"]["code"] == "quota_exceeded"
    assert second.json()["detail"]["paid"] is False
    grant_test_pass(client, uid, headers)
    third = client.post(
        "/api/ielts-writing/evaluate", headers=headers, json={**body, "task_id": "wt2_urban_housing_parks"}
    )
    assert third.status_code == 200


def test_monthly_plan_and_character_unlocks_are_no_longer_sold(client):
    uid, headers = _login(client)
    for purpose in ("monthly_plan", "character_unlock"):
        res = client.post("/api/payment/checkout", headers=headers, json={"gateway": "bkash", "purpose": purpose})
        assert res.status_code == 400, purpose
        assert "IELTS Pass" in res.json()["detail"]
        res = client.post(
            "/api/payment/manual-trxid", headers=headers, json={"trx_id": "TRX12345678", "purpose": purpose}
        )
        assert res.status_code == 400, purpose


def test_active_pass_unlocks_locked_characters_past_the_trial(client):
    uid, headers = _login(client)
    grant_test_pass(client, uid, headers)
    started = client.post(
        "/api/conversation/start", headers=headers, json={"user_id": uid, "character_id": "dhaka_detective"}
    )
    assert started.status_code == 200, started.text
    assert started.json().get("is_trial") in (False, None)


def test_device_tokens_expire_in_30_days_not_a_year():
    import time

    from backend.engine.account.auth_token import create_device_token, verify_device_token

    payload = verify_device_token(create_device_token("u1", "dev1"))
    lifetime = payload["exp"] - payload["iat"]
    assert lifetime == 30 * 24 * 3600
    assert payload["exp"] > time.time()
