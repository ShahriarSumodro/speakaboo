import uuid

from backend.routes.avatar import PracticeClass, practice_greeting
from backend.routes.conversation import get_engine


def _login(client):
    r = client.post("/api/auth/device", json={"device_id": f"pc-{uuid.uuid4().hex[:8]}"}).json()
    return r["token"], {"Authorization": f"Bearer {r['token']}"}


def test_the_greeting_names_the_class_and_the_words_and_fits_the_voice_limit():
    p = PracticeClass(title="Paraphrasing: the master skill", can_do=["Paraphrase a sentence"], words=["paraphrase", "synonym", "word form", "extra"])
    for cid in ("dr_theo", "zappo", "someone_new"):
        line = practice_greeting(cid, p)
        assert "Paraphrasing" in line and "paraphrase, synonym, word form" in line and "extra" not in line
        assert len(line) <= 200
    long = PracticeClass(title="A very long class title " * 5, words=["alpha", "beta", "gamma"])
    assert len(practice_greeting("dr_theo", long)) <= 200


def test_practising_a_class_starts_a_new_conversation_with_that_class_as_its_goal(client):
    token, h = _login(client)
    first = client.post("/api/avatar/welcome", headers=h, json={"character_id": "dr_theo"}).json()
    practice = {"title": "Paraphrasing: the master skill", "can_do": ["Paraphrase a sentence using synonyms"], "words": ["paraphrase", "synonym"]}
    res = client.post("/api/avatar/welcome", headers=h, json={"character_id": "dr_theo", "conversation_id": first["conversation_id"], "practice": practice}).json()
    assert res["conversation_id"] != first["conversation_id"] and res["resumed"] is False  # new, not the old chat
    assert "Paraphrasing" in res["greeting"] and "paraphrase, synonym" in res["greeting"]
    state = get_engine().get_conversation(res["conversation_id"])
    assert "Paraphrasing: the master skill" in state.session_goal and state.target_words == ["paraphrase", "synonym"]
    # the character is told the goal in its instructions
    from backend.engine.talk.characters import build_system_prompt, load_character
    prompt = build_system_prompt(load_character("dr_theo"), session_goal=state.session_goal, target_words=state.target_words)
    assert "Paraphrasing: the master skill" in prompt and "synonym" in prompt
