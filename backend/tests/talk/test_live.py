"""Live (low-latency) turns: speech starts after the first sentence; care mode; memory."""

import asyncio
import io
import json
import math
import struct
import uuid
import wave

from backend.engine.talk.care import HELPLINE_LINE, care_instructions, detect_mood
from backend.engine.talk.live import parse_meta, split_first_sentence, split_rest, trim_unfinished, _same_words, is_noise_correction, is_echo, clean_correction, PAST_NOTES, stt_hint
from backend.providers.groq_llm import reasoning_params
from backend.engine.talk.memory import notes_prompt_block


def _wav(seconds=1.0, rate=16000):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        n = int(rate * seconds)
        w.writeframes(struct.pack(f"<{n}h", *[int(8000 * math.sin(2 * math.pi * 200 * i / rate)) for i in range(n)]))
    return buf.getvalue()


def test_first_sentence_is_cut_as_soon_as_it_is_complete():
    assert split_first_sentence("Oh wow") is None
    assert split_first_sentence("Hi.") is None  # too short to be worth a voice call on its own
    first, rest = split_first_sentence("That sounds amazing! What did you ")
    assert first == "That sounds amazing!" and rest == "What did you "
    assert split_first_sentence("That sounds amazing!") is None  # not finished until a space follows


def test_rest_is_cut_under_the_voice_limit_at_sentence_ends():
    long = "One two three four five. " * 20
    parts = split_rest(long)
    assert all(len(p) <= 200 for p in parts) and all(p.endswith(".") for p in parts)
    assert " ".join(parts).replace("  ", " ").strip() == long.strip()


def test_teaching_notes_after_the_separator_are_parsed_and_bad_json_is_ignored():
    assert parse_meta(' {"correction": null, "new_words": ["keen"], "mood": "ok"}')["new_words"] == ["keen"]
    assert parse_meta("not json") == {}


def test_a_cut_off_reply_is_spoken_only_up_to_its_last_complete_sentence():
    assert trim_unfinished("Zap! You are a quiet") == "Zap!"
    assert trim_unfinished("Nice goal. What team do you") == "Nice goal."
    assert trim_unfinished("What is your favourite team?\n##") == "What is your favourite team?"
    assert trim_unfinished("Great job! Tell me more.") == "Great job! Tell me more."
    assert trim_unfinished("no sentence end at all") == "no sentence end at all"


def test_the_format_reminder_goes_beside_the_learners_words_but_not_into_history():
    from types import SimpleNamespace
    from backend.engine.talk.characters import load_character
    from backend.engine.talk.conversation import ConversationEngine
    from backend.engine.talk.live import FORMAT_REMINDER, speech_messages

    engine = ConversationEngine.__new__(ConversationEngine)
    state = SimpleNamespace(practice_mode="fluency", coach_mode=False, age_band="adult", learner_goal="", weak_points=[], last_topic="",
                            session_goal="", target_words=[], history=[])
    from backend.providers.base import Message as M
    state.history = [M(role="user", content="Hi"), M(role="assistant", content="Hello! What do you like?")]
    engine._trim_history = lambda h: list(h)
    msgs = speech_messages(engine, state, load_character("dr_theo"), "I like football", "A2", [], "", "ok")
    assert msgs[-1].role == "user" and msgs[-1].content == "I like football" + FORMAT_REMINDER
    assert "###" in msgs[0].content
    # earlier replies are shown in the full format, so the model keeps writing the notes line after turn 1 ...
    assert msgs[2].content == "Hello! What do you like?" + PAST_NOTES and msgs[1].content == "Hi"
    # ... but the stored history is untouched
    assert state.history[1].content == "Hello! What do you like?" and len(state.history) == 2


def test_live_turns_send_only_recent_history_to_save_the_token_budget():
    from types import SimpleNamespace
    from backend.engine.talk.characters import load_character
    from backend.engine.talk.conversation import ConversationEngine
    from backend.engine.talk.live import LIVE_HISTORY_CHARS, speech_messages
    from backend.providers.base import Message as M

    engine = ConversationEngine.__new__(ConversationEngine)
    engine._trim_history = lambda h: list(h)
    history = []
    for i in range(30):
        history += [M(role="user", content=f"learner line {i} " + "x" * 150), M(role="assistant", content=f"reply {i} " + "y" * 150)]
    state = SimpleNamespace(practice_mode="fluency", coach_mode=False, age_band="adult", learner_goal="", weak_points=[], last_topic="",
                            session_goal="", target_words=[], history=history)
    msgs = speech_messages(engine, state, load_character("zappo"), "hi", "A2", [], "", "ok")
    past = msgs[1:-1]
    assert sum(len(m.content.split("\n###")[0]) for m in past) <= LIVE_HISTORY_CHARS
    assert past[0].role == "user" and past[-1].content.startswith("reply 29")  # the latest exchanges, in whole pairs
    assert len(state.history) == 60


def test_speech_to_text_gets_the_learners_name_as_a_spelling_hint():
    from backend.engine.talk.characters import load_character
    theo = load_character("dr_theo")
    assert "Shakib" in stt_hint(theo, []) and "Sylhet" in stt_hint(theo, [])  # local names our learners use
    hint = stt_hint(theo, ["Name: Rafid", "CSE student"])
    assert "Rafid" in hint and "Dusty" in hint and len(hint) <= 400
    assert hint.index("Rafid") < hint.index("Dhaka")  # the learner's own facts come first


def test_a_correction_that_changes_nothing_is_ignored():
    assert _same_words("a small glass of water", "a small glass  of water.")
    assert _same_words("start the 4-7-8", "start the 4‑7‑8")  # only the kind of dash differs
    assert not _same_words("I not drink", "I didn't drink")


def test_a_reply_that_just_repeats_the_learner_is_caught():
    karim = "I am a senior analyst at a local bank I manage customer accounts and help with financial planning"
    assert is_echo("I am a senior analyst at a local bank I manage customer accounts and help with financial planning", karim)
    arif = "I also try making fish curry sometimes It is simple but it reminds me of my village It feels like home again"
    assert is_echo("I also try making fish curry sometimes; it’s simple, but it reminds me of my village.", arif)
    # a natural recast, a short thanks, and a real answer are not echoes
    assert not is_echo("You worked closely with the IT and compliance teams, setting clear milestones, then showed quick wins.",
                       "I worked closely with the IT and compliance teams setting up clear milestones and regular check-ins to keep everyone aligned")
    assert not is_echo("Thank you, Karim!", "Thank you, Theo")
    assert not is_echo("A senior analyst, wow, that is a big job at a bank.", karim)


def test_which_corrections_reach_the_learner():
    good = {"original": "I am working here since two years", "better": "I have been working here for two years", "reason_short": "for + duration"}
    said = "I am working here since two years"
    assert clean_correction(good, said, "ok").better == "I have been working here for two years"
    assert clean_correction(good, said, "low") is None  # never while upset
    assert clean_correction({"original": "Pizza yes", "better": "Yes, pizza"}, "Pizza yes", "ok") is None  # too short to correct
    assert clean_correction("Football is good.", "Football good for me", "ok").better == "Football is good."  # plain-text form
    assert clean_correction({"original": "It's a long beach", "better": "It is a long beach"}, "It's a long beach", "ok") is None
    assert clean_correction(None, said, "ok") is None
    assert clean_correction({"original": "thog", "better": "thought", "reason_short": "spelling"}, "I too share your thog on it", "ok") is None


def test_corrections_that_are_not_real_mistakes_are_dropped():
    assert is_noise_correction("It's a long, beautiful beach", "It is a long, beautiful beach")
    assert is_noise_correction("Sabeer", "Sabir") and is_noise_correction("ELTS", "IELTS")
    assert is_noise_correction("My name is Kareem.", "My name is Karim.")
    assert not is_noise_correction("I goed to Dhaka", "I went to Dhaka")
    assert is_noise_correction("a small glass of water", "a small glass of water.")
    assert not is_noise_correction("it was more better", "it was better")
    assert not is_noise_correction("I not drink", "I didn't drink")
    assert not is_noise_correction("goed", "went")  # real one-word mistakes stay
    assert not is_noise_correction("childs", "children")


def test_reasoning_models_never_spend_the_reply_budget_thinking():
    assert reasoning_params("openai/gpt-oss-20b", speech=False) == {"reasoning_effort": "low"}
    assert reasoning_params("openai/gpt-oss-120b", speech=True) == {"reasoning_effort": "low"}
    assert reasoning_params("qwen/qwen3.8-27b", speech=True) == {"reasoning_effort": "none"}
    assert reasoning_params("qwen/qwen3.8-27b", speech=False) == {}  # scoring keeps its default


def test_mood_detection_and_care_rules():
    assert detect_mood("I want to kill myself") == "crisis"
    assert detect_mood("I feel so lonely these days") == "low"
    assert detect_mood("I played cricket today") == "ok"
    assert "No corrections" in care_instructions("low") and "helpline" in care_instructions("crisis")
    assert care_instructions("ok") == ""
    assert "Kaan Pete Roi" in HELPLINE_LINE and "999" in HELPLINE_LINE


TANIM = ("I'm really sorry to hear that, Sheriff Dusty. You're right, setbacks can hurt a lot, and I understand it might feel "
         "impossible to find hope right now. Sometimes, I feel like I doubt my worth and consider not wanting to live anymore.")


def test_a_disclosure_of_suicidal_thoughts_always_gets_care_never_a_topic_redirect():
    # The real sentence that got "Let us keep our chat friendly" (the word "hurt" tripped the violence filter).
    from backend.engine.talk.care import safety_with_care
    from backend.engine.talk.safety import check_content_safety
    assert safety_with_care(check_content_safety(TANIM), TANIM) == ("self_harm", "crisis")
    for said in ["I don't want to live anymore", "sometimes I wish I was dead", "I can't go on like this",
                 "there is no point in living", "I feel like I don't want to wake up tomorrow", "I want to end it all",
                 "life isn't worth it", "I keep hurting myself"]:
        assert detect_mood(said) == "crisis", said


def test_everyday_words_are_not_violence():
    from backend.engine.talk.care import safety_with_care
    from backend.engine.talk.safety import check_content_safety
    for said in ["setbacks can hurt a lot", "my heart hurts", "this exam is killing me", "I had a fight with my sister",
                 "we watched a cricket match and the bowler attacked the stumps", "I'm dying to see that movie"]:
        assert check_content_safety(said) is None, said
    for said in ["I want to kill someone", "I will beat up my brother", "how do I make a bomb"]:
        assert check_content_safety(said) == "violence", said
    # someone who sounds low is answered, never redirected, even if a word trips the filter
    assert safety_with_care("violence", "I feel so lonely and sad, everyone wants to hit me with words") == (None, "low")


def test_a_beginner_asking_for_slow_speech_gets_slow_mode():
    from types import SimpleNamespace
    from backend.engine.talk.avatar import build_performance
    from backend.engine.talk.characters import load_character
    from backend.engine.talk.conversation import ConversationEngine
    from backend.engine.talk.live import SLOW_MODE, speech_messages, wants_slow_speech

    for said in ["Hi Zappo, you talk slow, yes?", "You say very slow, yes?", "speak slowly please", "Please, slower please",
                 "you are too fast for me", "talk more slowly for me"]:
        assert wants_slow_speech(said), said
    for said in ["I am a slow runner", "the bus was slow today", "I eat rice"]:
        assert not wants_slow_speech(said), said
    engine = ConversationEngine.__new__(ConversationEngine)
    engine._trim_history = lambda h: []
    state = SimpleNamespace(practice_mode="fluency", coach_mode=False, age_band="adult", learner_goal="", weak_points=[], last_topic="",
                            session_goal="", target_words=[], history=[], slow_speech=True)
    assert SLOW_MODE in speech_messages(engine, state, load_character("zappo"), "I go factory", "A1", [], "", "ok")[0].content
    # a slower device voice gets a longer slot on the timeline, so the next line does not start on top of it
    normal = build_performance(conversation_id="c", character_id="zappo", text="one two three four", audio_chunks=[], device_voice={"pitch": 1, "rate": 1.0})
    slow = build_performance(conversation_id="c", character_id="zappo", text="one two three four", audio_chunks=[], device_voice={"pitch": 1, "rate": 0.8})
    assert slow["duration_ms"] > normal["duration_ms"]


def test_after_a_hard_time_the_next_greeting_checks_in_first():
    from types import SimpleNamespace
    from backend.engine.talk.memory import CHECK_IN, personal_greeting

    seen = []

    class Brain:
        async def chat(self, messages, max_tokens=256, temperature=0.7, json_mode=False):
            seen.append(messages[-1].content)
            return SimpleNamespace(content="Hey Tanim, how are you feeling today?", model="fake")

    theo = SimpleNamespace(name="Sheriff Dusty", persona_prompt="A kind palaeontologist.")
    notes = ["Name is Tanim", "Failed an exam"]
    assert asyncio.run(personal_greeting(Brain(), theo, notes, "", last_mood="crisis")) == "Hey Tanim, how are you feeling today?"
    assert CHECK_IN in seen[-1]
    asyncio.run(personal_greeting(Brain(), theo, notes, "", last_mood="ok"))
    assert CHECK_IN not in seen[-1]


def test_memory_block_is_empty_without_notes():
    assert notes_prompt_block([], "") == ""
    block = notes_prompt_block(["Studies physics at Dhaka College"], "the physics exam on Friday")
    assert "physics" in block and "Friday" in block


# ---- the full path over the shared stream -------------------------------------------

def _login(client):
    r = client.post("/api/auth/device", json={"device_id": f"live-{uuid.uuid4().hex[:10]}"})
    return r.json()["token"]


def _collect(ws, until="turn_done", limit=40):
    seen = []
    for _ in range(limit):
        m = ws.receive_json()
        seen.append(m)
        if m.get("type") in (until, "turn_error"):
            break
    return seen


def test_live_turn_streams_segments_to_every_screen_then_finishes(client):
    token = _login(client)
    h = {"Authorization": f"Bearer {token}"}
    cid = client.post("/api/avatar/welcome", headers=h, json={"character_id": "dr_theo"}).json()["conversation_id"]
    with client.websocket_connect(f"/api/avatar/stream?token={token}&conversation_id={cid}&audio=1") as ws:
        assert ws.receive_json()["type"] == "hello"
        res = client.post("/api/avatar/turn", headers=h, data={"conversation_id": cid, "audio_format": "wav"}, files={"audio": ("a.wav", _wav(), "audio/wav")})
        assert res.status_code == 202, res.text
        seen = _collect(ws)
    kinds = [m["type"] for m in seen]
    assert "transcript" in kinds and kinds[-1] == "turn_done", kinds
    segments = [m for m in seen if m["type"] == "performance"]
    assert segments, "the reply is spoken"
    starts = [s["start_at_ms"] for s in segments]
    assert starts == sorted(starts)  # segments play one after another
    done = seen[-1]
    assert done["reply"] and done["ends_at_ms"] >= starts[-1]


def test_live_turn_rejects_an_unknown_conversation(client):
    token = _login(client)
    res = client.post("/api/avatar/turn", headers={"Authorization": f"Bearer {token}"}, data={"conversation_id": "nope"}, files={"audio": ("a.wav", _wav(), "audio/wav")})
    assert res.status_code == 404


def test_a_conversation_lost_in_a_server_restart_is_picked_up_again(client):
    from backend.routes.conversation import get_engine

    token = _login(client)
    h = {"Authorization": f"Bearer {token}"}
    cid = client.post("/api/avatar/welcome", headers=h, json={"character_id": "zappo"}).json()["conversation_id"]
    get_engine()._conversations.pop(cid)  # what a restart does to conversations held in memory
    # the app reconnects its stream (saying which character it talks to), then sends the next turn
    with client.websocket_connect(f"/api/avatar/stream?token={token}&conversation_id={cid}&character_id=zappo") as ws:
        assert ws.receive_json()["type"] == "hello"
        res = client.post("/api/avatar/turn", headers=h, data={"conversation_id": cid, "audio_format": "wav", "character_id": "zappo"},
                          files={"audio": ("a.wav", _wav(), "audio/wav")})
        assert res.status_code == 202, res.text  # not "Conversation not found"
        assert _collect(ws)[-1]["type"] == "turn_done"
    state = get_engine().get_conversation(cid)
    assert state is not None and state.character_id == "zappo"
    # someone else cannot use that id: it belongs to the learner again
    other = _login(client)
    res = client.post("/api/avatar/turn", headers={"Authorization": f"Bearer {other}"}, data={"conversation_id": cid, "character_id": "zappo"},
                      files={"audio": ("a.wav", _wav(), "audio/wav")})
    assert res.status_code == 404


def test_during_an_ai_outage_someone_in_crisis_still_gets_care_and_others_hear_how_long_to_wait(client, monkeypatch):
    from backend.engine.talk.care import CRISIS_REPLY
    from backend.providers.base import RateLimitError, TranscriptResult
    from backend.routes.conversation import get_engine

    engine = get_engine()
    heard = {"text": ""}

    async def hear(audio, language="en", format="wav", prompt=""):
        return TranscriptResult(text=heard["text"], language="en", duration_seconds=2.0)

    async def no_ai(messages, max_tokens=256, temperature=0.7):
        raise RateLimitError("every model is rate limited for 700s", provider="groq", retry_after=700)
        yield  # pragma: no cover - makes this an async generator

    monkeypatch.setattr(engine, "_stt", type("Ears", (), {"transcribe": staticmethod(hear), "name": "fake"})())
    monkeypatch.setattr(engine._llm, "chat_stream", no_ai)
    token = _login(client)
    h = {"Authorization": f"Bearer {token}"}
    cid = client.post("/api/avatar/welcome", headers=h, json={"character_id": "dr_theo"}).json()["conversation_id"]
    with client.websocket_connect(f"/api/avatar/stream?token={token}&conversation_id={cid}") as ws:
        assert ws.receive_json()["type"] == "hello"
        heard["text"] = "sometimes I feel like I don't want to live anymore"
        client.post("/api/avatar/turn", headers=h, data={"conversation_id": cid, "character_id": "dr_theo"}, files={"audio": ("a.wav", _wav(), "audio/wav")})
        done = _collect(ws)[-1]
        assert done["type"] == "turn_done" and done["reply"] == CRISIS_REPLY and "Kaan Pete Roi" in done["reply"]
        heard["text"] = "I played cricket with my friends today"
        client.post("/api/avatar/turn", headers=h, data={"conversation_id": cid, "character_id": "dr_theo"}, files={"audio": ("a.wav", _wav(), "audio/wav")})
        err = _collect(ws)[-1]
        assert err["type"] == "turn_error" and "about 12 minutes" in err["message"] and err["retry_after_s"] == 700


def test_voice_out_of_quota_fails_fast_and_lines_fall_back_to_the_device_voice(monkeypatch):
    from backend.engine.talk import voice
    from backend.engine.talk.avatar import build_performance
    from backend.providers.base import RateLimitError

    class Quota:
        calls = 0

        async def synthesize(self, text, voice_id):
            Quota.calls += 1
            raise RateLimitError("out of quota", provider="groq", retry_after=1560)

    monkeypatch.setattr(voice, "_voice_down_until", 0.0)
    import pytest
    with pytest.raises(voice.VoiceUnavailable):
        asyncio.run(voice.say(Quota(), "Hello there.", "daniel"))
    assert not voice.voice_available()
    with pytest.raises(voice.VoiceUnavailable):  # paused: does not even ask again
        asyncio.run(voice.say(Quota(), "Hello again.", "daniel"))
    assert Quota.calls == 1
    perf = build_performance(conversation_id="c", character_id="zappo", text="Zap!", audio_chunks=[], device_voice={"pitch": 1.8, "rate": 1.08})
    assert perf["voice_fallback"] is True and perf["device_voice"]["pitch"] == 1.8
    monkeypatch.setattr(voice, "_voice_down_until", 0.0)


def test_a_question_from_the_learner_is_recognised_so_the_reply_stays_on_it():
    from backend.engine.talk.live import asks_something

    for said in ("What is the third law of Newton", "so why does a rocket fly", "Can you explain gravity?", "tell me a joke", "You like cricket?"):
        assert asks_something(said), said
    for said in ("I went to university today.", "I ate cake this morning.", "My teacher said it was good", ""):
        assert not asks_something(said), said
