"""Wake by name: saying a character's name (even as speech-to-text mishears it) calls them."""

import uuid

from backend.engine.talk.characters import list_characters
from backend.engine.talk.wake import find_wake

CHARS = list_characters()


def test_names_and_common_mishearings_wake_the_right_character():
    for text, who in [
        ("Dusty", "dr_theo"), ("Hey Dusty, are you there?", "dr_theo"), ("Okay Sheriff", "dr_theo"), ("sheriff dusty can we talk", "dr_theo"),
        ("Zappo!", "zappo"), ("hey Jappo", "zappo"), ("Zapo, wake up", "zappo"), ("Zappa are you there", "zappo"),
    ]:
        assert find_wake(text, CHARS) == who, text


def test_other_speech_does_not_wake_anyone():
    for text in ["", "what a lovely day", "I went to the market with my friends today", "the dust on the table", "I told my brother about Dusty yesterday at the museum"]:
        assert find_wake(text, CHARS) is None, text


def test_the_earlier_name_wins():
    assert find_wake("Dusty and Zappo", CHARS) == "dr_theo"
    assert find_wake("Zappo and Dusty", CHARS) == "zappo"


def _login(client):
    r = client.post("/api/auth/device", json={"device_id": f"wake-{uuid.uuid4().hex[:10]}"})
    return r.json()["user_id"], {"Authorization": f"Bearer {r.json()['token']}"}


def test_wake_replies_instead_of_a_greeting_and_the_wake_route_ignores_tiny_clips(client):
    uid, h = _login(client)
    res = client.post("/api/avatar/welcome", headers=h, json={"character_id": "zappo", "wake": True, "in_place": True}).json()
    assert res["greeting"] in next(c for c in CHARS if c.id == "zappo").wake_replies
    assert res["performance"]["kind"] == "reply" and res["performance"]["gestures"][0]["gesture"] != "walk_in"
    tiny = client.post("/api/avatar/wake", headers=h, files={"audio": ("a.wav", b"x" * 100, "audio/wav")}, data={"audio_format": "wav"})
    assert tiny.status_code == 200 and tiny.json()["character_id"] is None
