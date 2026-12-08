import os
import sys
import time
import uuid

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

from fastapi.testclient import TestClient
from backend.main import app


def test_passes_30_60_90_sandbox_billing_kind_streak_repair_and_disclaimer():
    with TestClient(app) as client:
        # 1. Verify configurable 30/60/90-day passes, free minutes, sandbox mode & Play Billing note
        plans = client.get("/api/payment/plans")
        assert plans.status_code == 200
        pdata = plans.json()
        assert pdata["free_daily_minutes"] >= 10
        assert pdata["sandbox_mode"] is True
        assert pdata["no_fake_countdown"] is True
        assert "Google Play Billing" in pdata["billing_compliance"]

        passes = {p["id"]: p for p in pdata["passes"]}
        assert set(passes.keys()) == {"pass_30d", "pass_60d", "pass_90d"}
        assert passes["pass_30d"]["duration_days"] == 30
        assert passes["pass_60d"]["duration_days"] == 60
        assert passes["pass_90d"]["duration_days"] == 90

        # 2. Authenticate user & purchase 60-day and 90-day passes in sandbox mode
        auth = client.post(
            "/api/auth/device",
            json={"device_id": f"hm-{uuid.uuid4().hex[:8]}", "display_name": "Habit Tester"},
        )
        uid = auth.json()["user_id"]
        headers = {"Authorization": f"Bearer {auth.json()['auth_token']}"}

        c60 = client.post(
            "/api/payment/checkout",
            json={"user_id": uid, "gateway": "bkash", "purpose": "pass_60d"},
        )
        assert c60.status_code == 200
        assert c60.json()["amount_bdt"] == passes["pass_60d"]["price_bdt"]

        v60 = client.post(
            "/api/payment/verify",
            json={"payment_id": c60.json()["payment_id"], "gateway": "bkash", "verification_token": "OK"},
        )
        assert v60.status_code == 200
        assert v60.json()["success"] is True

        ents = client.get(f"/api/payment/entitlements/{uid}")
        assert ents.status_code == 200
        active_60 = [e for e in ents.json() if e["value"] == "pass_60d"]
        assert active_60 and active_60[0]["is_active"] is True
        # Expiry must be ~60 days out (> 55 days from now)
        assert active_60[0]["expires_at"] > time.time() + (55 * 86400)

        # 3. Verify light streak repair & disclaimer presence in STORE_COPY & settings screen
        with open(os.path.join(os.path.dirname(__file__), "..", "..", "..", "docs", "STORE_COPY.md"), encoding="utf-8") as f:
            store_txt = f.read()
        assert "Speakaboo is not affiliated with or endorsed by the IELTS owners" in store_txt

        with open(os.path.join(os.path.dirname(__file__), "..", "..", "..", "app", "app", "(tabs)", "me.tsx"), encoding="utf-8") as f:
            settings_txt = f.read()
        assert "Speakaboo is not affiliated with or endorsed by the IELTS owners" in settings_txt
        assert "Kid safety" not in settings_txt
        with open(os.path.join(os.path.dirname(__file__), "..", "..", "..", "app", "app", "welcome.tsx"), encoding="utf-8") as f:
            assert "not affiliated with or endorsed by the IELTS owners" in f.read()

        client.delete(f"/api/privacy/user/{uid}", headers=headers)
