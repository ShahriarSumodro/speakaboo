import sqlite3
import uuid

from backend.repositories import get_repository

TEXT = "Early every morning, the town bazaar fills with the aroma of fresh tea and fruits. Farmers bring their harvest to market before the sun rises high."


def _login(client):
    r = client.post("/api/auth/device", json={"device_id": f"sh-{uuid.uuid4().hex[:8]}"}).json()
    return r["user_id"], {"Authorization": f"Bearer {r['token']}"}


def _shadow(client, h, body_user_id="someone-else"):
    return client.post("/api/learning/shadowing/evaluate", headers=h, json={"user_id": body_user_id, "script_id": "script_morning_market", "transcript": TEXT, "duration_seconds": 14}).json()


def test_shadowing_xp_is_for_the_first_two_attempts_per_script_per_day(client):
    uid, h = _login(client)
    xp = [_shadow(client, h)["xp_earned"] for _ in range(4)]
    assert xp[0] > 0 and xp[1] > 0 and xp[2] == 0 and xp[3] == 0  # repeating one text all day is not a way to level up
    assert client.get(f"/api/learning/progress/{uid}", headers=h).json()["xp"] == xp[0] + xp[1]


def test_shadowing_credits_the_signed_in_learner_not_the_name_in_the_body(client):
    victim, vh = _login(client)
    attacker, ah = _login(client)
    res = _shadow(client, ah, body_user_id=victim)  # names someone else in the body
    assert res["xp_earned"] > 0
    assert client.get(f"/api/learning/progress/{victim}", headers=vh).json()["xp"] == 0
    assert client.get(f"/api/learning/progress/{attacker}", headers=ah).json()["xp"] == res["xp_earned"]


def test_shadowing_without_signing_in_earns_nothing(client):
    res = client.post("/api/learning/shadowing/evaluate", json={"user_id": "anyone", "script_id": "script_morning_market", "transcript": TEXT, "duration_seconds": 14}).json()
    assert res["xp_earned"] == 0


def test_speech_recognition_on_shadowing_needs_a_signed_in_learner(client):
    # (with no header at all, test mode lets a shared "test-user" through; a bad token is refused in every mode)
    res = client.post("/api/learning/shadowing/evaluate-audio", headers={"Authorization": "Bearer not-a-real-token"}, data={"script_id": "script_morning_market"}, files={"audio": ("a.wav", b"RIFF" + b"0" * 2000, "audio/wav")})
    assert res.status_code == 401


def test_deleting_an_account_leaves_no_row_in_any_table(client):
    uid, h = _login(client)
    for q in client.get("/api/course/ielts_journey_v1/topics/day-01-how-ielts-works", headers=h).json()["questions"]:
        client.post("/api/course/answer", headers=h, json={"course_id": "ielts_journey_v1", "topic_id": "day-01-how-ielts-works", "group_id": q["group_id"], "variant_id": q["variant"]["id"], "answer": "x"})
    _shadow(client, h)
    client.post(f"/api/learning/vocabulary/{uid}", headers=h, json={"word_or_phrase": "mitigate", "context_sentence": "reduce harm"})
    assert client.delete(f"/api/privacy/user/{uid}", headers=h).status_code == 200

    import asyncio
    repo = asyncio.run(get_repository())
    conn: sqlite3.Connection = repo._conn
    leftovers = {}
    for (table,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
        cols = [r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
        for col in [c for c in cols if c in ("user_id", "referrer_user_id", "referee_user_id")]:
            n = conn.execute(f"SELECT COUNT(*) FROM {table} WHERE {col} = ?", (uid,)).fetchone()[0]
            if n:
                leftovers[f"{table}.{col}"] = n
    assert leftovers == {}, f"data of a deleted learner is still stored: {leftovers}"
