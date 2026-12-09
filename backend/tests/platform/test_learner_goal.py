import uuid


def _learner(client):
    r = client.post("/api/auth/device", json={"device_id": f"g-{uuid.uuid4().hex[:8]}"}).json()
    return r["user_id"], {"Authorization": f"Bearer {r['token']}"}


def test_the_goal_is_one_of_a_known_few_and_a_non_exam_goal_reaches_the_character(client):
    uid, h = _learner(client)
    assert client.put("/api/auth/profile", headers=h, json={"goal": "banana"}).status_code == 400
    ok = client.put("/api/auth/profile", headers=h, json={"goal": "job", "exam_type": "fluency"})
    assert ok.status_code == 200 and ok.json()["goal"] == "job"
    start = client.post("/api/conversation/start", headers=h, json={"user_id": uid, "character_id": "dr_theo"}).json()
    assert "not an exam learner" in start["memory_context"]["learner_goal"] and "job" in start["memory_context"]["learner_goal"]
    assert client.put("/api/auth/profile", headers=h, json={"goal": "ielts"}).json()["goal"] == "ielts"


def test_the_level_is_one_of_three_words(client):
    uid, h = _learner(client)
    assert client.put("/api/auth/profile", headers=h, json={"level": "expert"}).status_code == 400
    assert client.put("/api/auth/profile", headers=h, json={"level": "Beginner"}).json()["level"] == "beginner"
