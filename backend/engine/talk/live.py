"""
Live turn: the low-latency conversation pipeline.

The old turn waited for everything (speech-to-text, the whole AI reply, the whole voice) before the character said a
word. Here the AI reply is streamed; as soon as the first sentence is complete it is sent to the voice, and each spoken
piece is published to every screen as its own timed segment while the rest is still being generated. The character
starts talking after roughly: speech-to-text + first sentence + its voice, instead of the full reply + all its voice.

The reply comes back "speech first": plain spoken text, then a line `###`, then a JSON line with the teaching notes
(correction, new words, mood). Works with any LLM provider; those that cannot stream simply produce one segment.
No routes and no storage here; the caller supplies `emit` (publish to watchers) and handles memory.
"""

import asyncio
import difflib
import json
import logging
import re
import time
import uuid
from typing import Any, Awaitable, Callable, Optional

from backend.engine.talk.avatar import build_performance, now_ms
from backend.engine.talk.care import CRISIS_REPLY, HELPLINE_LINE, care_instructions, safety_with_care
from backend.engine.talk.characters import Character
from backend.engine.talk.correction import Correction, TurnResponse
from backend.engine.talk.level import estimate_level
from backend.engine.talk.memory import notes_prompt_block
from backend.engine.talk.safety import check_content_safety, get_redirect_message
from backend.engine.talk.voice import say as say_in_voice
from backend.providers.base import Message

logger = logging.getLogger("speakaboo.engine.live")

Emit = Callable[[dict[str, Any], Optional[list[bytes]]], Awaitable[Any]]

LEAD_MS = 350  # time for screens to receive a segment before it starts
FIRST_SEGMENT_MIN_CHARS = 18
SEPARATOR = "###"

SPEECH_FORMAT = """OUTPUT FORMAT (this is spoken aloud, so the words come first):
1. Write your spoken reply as plain text: 1-3 short sentences, natural speech, no emojis, no markdown, no lists.
2. Then a new line containing exactly: ###
3. Then ONE line of JSON: {"correction": {"original": "...", "better": "...", "reason_short": "..."} or null, "new_words": [], "mood": "ok" | "low" | "crisis"}
Set "mood" to how the learner seems right now. Never put the JSON before the spoken reply.
STAY ON THEIR TOPIC (this matters more than any other habit): what they said LAST decides what you talk about. If they ask
you something or change the subject, answer it and stay on that new subject. Do not drag the old subject back, and do not
glue the two together (they ask about physics after mentioning cake: talk about physics, not whether the cake gave them
energy). A question is welcome but not required: about half the time just react, agree, or add something of your own and
stop. When you do ask, ask about what you are discussing right now. It is a chat between friends, not an interview, and
not everything is about them: share your own view too.
"correction" is only for a clear grammar or word mistake the learner really made. Their words come from speech-to-text,
so never correct punctuation, capital letters, names, spelling, or anything that could be a listening error; if the
sentence is already correct or you are not sure, use null. If a word looks odd, assume they said the sensible thing:
never joke about or comment on strange words, which are usually listening errors (e.g. "Sheriff Dusky" means "Sheriff Dusty"). Never explain grammar in the spoken reply: at most, use the
better phrase naturally in what you say. If they ask about you, answer from your own life with one concrete detail.
If they answered a question already, build on their answer; never ask it again.
If they ask something you already answered, answer again kindly in new words (never "I already told you").
Never repeat the learner's sentences back as if they were yours: when you reflect what they said, use "you"/"your". When they
ask for your opinion, give a real one with a reason before your question.
Never repeat or shorten one of your earlier replies: answer what they just said with something new. Do not reuse a
catchphrase or an opening you already used in this conversation. If they ask you for something (a tip, a reminder, an
explanation), give it correctly first. If they tell you their name or ask you to remember it,
say their name back warmly in your reply. Do not "correct" how a name is spelled. If they keep giving
one-word answers, they are probably bored or shy: stop asking about the same thing, say something light and fun, and
ask what THEY like (games, music, cricket, football, shows, friends), with an easy either/or choice. Never ask the
question from your greeting again.
If they say goodbye, or that they need to go, study, sleep or do something else, let them go: a warm goodbye and good
luck, with no new question and no new activity (if they were having a hard time, also remind them gently that you are
here any time and that talking to someone they trust helps)."""

LIVE_HISTORY_CHARS = 3000
LONG_WAIT_S = 45  # an AI outage longer than this is announced with its length, and hands-free listening pauses
MIN_WORDS_TO_CORRECT = 4
PAST_NOTES ='\n###\n{"correction": null, "new_words": [], "mood": "ok"}'
FORMAT_REMINDER = ('\n\n[Now answer them in character, in your own words (do not repeat what they said), then a line ###,'
                   ' then the JSON line with "correction", "new_words" and "mood".]')
ECHO_NUDGE = "\n[You just repeated the learner's words. Do not do that: react to what they said and ask them something.]"


# The learner is asking or requesting something, so the reply must be about that (speech-to-text often drops the "?").
_ASKS = re.compile(r"\?|^\W*(so |and |but |okay |ok |well |hey |um |uh )*(what|why|how|who|where|when|which|can|could|do|does|did|is|are|am|will|would|have|has|should|tell|explain|give|teach|help)\b", re.I)
ASKED_NUDGE = ("\n[They asked you something. Answer exactly that, then stay on that subject or just stop. Do not return to"
               " anything talked about before.]")


def asks_something(text: str) -> bool:
    return bool(_ASKS.search((text or "").strip()))


class EchoReply(Exception):
    """The model repeated the learner's own sentence instead of answering."""


def _word_list(s: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", s.lower().replace("’", "'"))


def is_echo(sentence: str, learner_text: str) -> bool:
    """True when a reply sentence is (almost) a copy of what the learner just said. Short sentences ("Thank you!") and
    natural recasts that change pronouns ("You worked..." for "I worked...") do not count."""
    s, l = _word_list(sentence), _word_list(learner_text)
    if len(s) < 6 or not l:
        return False
    if " ".join(s) in " ".join(l):
        return True
    m = difflib.SequenceMatcher(None, s, l)
    matched = sum(b.size for b in m.get_matching_blocks())
    return matched / len(s) >= 0.9

_SENTENCE_END = re.compile(r"([.!?…])(\s+|$)")


# Names our learners say often that speech-to-text gets wrong without context (seen: "Shakib" -> "Shacob",
# "Mirpur" -> "Dakismirpur", "Sylhet" -> "Silhet").
BASE_STT_HINT = "Dhaka, Mirpur, Chattogram, Sylhet, Rajshahi, Khulna, Cox's Bazar, Shakib, Tamim, biryani, fuchka, dal, cha, HSC, SSC, IELTS"


# "You talk slow, yes?", "speak slowly please", "too fast": a beginner asking for slower speech (seen in every turn of a
# real A1 learner's conversation, and ignored every time).
SLOW_REQUEST = re.compile(
    r"\b(speak|talk|say|tell)\w*\b[^.?!]{0,20}\b(slow|slowly|slower)\b|\b(slow|slowly|slower),? please\b|\btoo fast\b|\bnot so fast\b",
    re.I,
)
SLOW_RATE = 0.8  # device voice speed while slow mode is on
SLOW_MODE = """
SLOW MODE - THE LEARNER ASKED YOU TO SPEAK SLOWLY:
- If they just asked, first say kindly that you will (e.g. "Okay! I will speak slowly.").
- Use very short sentences (at most 8 words) and only the simplest, everyday words. One idea at a time. No idioms.
- Ask one very easy question they can answer in a few words."""


def wants_slow_speech(text: str) -> bool:
    return bool(SLOW_REQUEST.search(text or ""))


def stt_hint(character: Character, notes: list[str]) -> str:
    """Whisper context: the character's name, what we know about the learner (their name, places, people) first, then
    common Bangladeshi names. Whisper reads only ~224 tokens, so the learner's own facts come before the general list."""
    return f"{character.name}. {' '.join(notes)} {BASE_STT_HINT}".replace("  ", " ")[:400].strip()


def _same_words(a: str, b: str) -> bool:
    norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())  # noqa: E731 - ignores spacing, punctuation, dashes
    return norm(a) == norm(b)


_CONTRACTIONS = {"it's": "it is", "i'm": "i am", "don't": "do not", "can't": "cannot", "won't": "will not", "i've": "i have",
                 "i'll": "i will", "i'd": "i would", "that's": "that is", "you're": "you are", "we're": "we are", "they're": "they are",
                 "isn't": "is not", "didn't": "did not", "doesn't": "does not", "there's": "there is", "what's": "what is"}


def is_noise_correction(original: str, better: str) -> bool:
    """Corrections that are not real mistakes (all seen in real conversations): no change at all, a contraction written
    out ("It's" -> "It is"), or one word re-spelled, which is nearly always a name, an acronym or a speech-to-text slip
    ("Sabeer" -> "Sabir", "ELTS" -> "IELTS")."""
    if _same_words(original, better):
        return True
    expand = lambda s: " ".join(_CONTRACTIONS.get(w, w) for w in re.findall(r"[a-z0-9']+", s.lower().replace("’", "'")))  # noqa: E731
    if expand(original) == expand(better):
        return True
    a, b = original.split(), better.split()
    if len(a) == len(b):  # exactly one word differs ("My name is Kareem." -> "My name is Karim.")
        diff = [(x, y) for x, y in zip(a, b) if re.sub(r"\W", "", x) != re.sub(r"\W", "", y)]
        if len(diff) == 1:
            x, y = (re.sub(r"\W", "", w) for w in diff[0])
            if x[:1].isupper() or y[:1].isupper():  # a name or acronym, not "childs" -> "children"
                return difflib.SequenceMatcher(None, x.lower(), y.lower()).ratio() >= 0.6
    return False


def clean_correction(corr: Any, user_text: str, mood: str) -> Optional[Correction]:
    """The model's correction, only if it is worth showing. Each rule comes from a real conversation."""
    if mood != "ok":
        return None  # never correct grammar while someone is upset
    if len(_word_list(user_text)) < MIN_WORDS_TO_CORRECT:
        return None  # "Pizza yes" is an answer, not a sentence: correcting it only puts a shy or reluctant learner off
    if isinstance(corr, str) and corr.strip() and corr.strip().lower() != user_text.strip().lower():
        corr = {"original": user_text, "better": corr.strip(), "reason_short": ""}  # some models send just the better sentence
    if not (isinstance(corr, dict) and corr.get("original") and corr.get("better")):
        return None
    if "spell" in str(corr.get("reason_short", "")).lower():
        return None  # in speech there is no spelling: "thog" -> "thought" is a listening error, not the learner's
    if is_noise_correction(str(corr["original"]), str(corr["better"])):
        return None
    return Correction(original=str(corr["original"]), better=str(corr["better"]), reason_short=str(corr.get("reason_short", "")))


def trim_unfinished(text: str) -> str:
    """A reply that was cut off (no `###` arrived) may end mid-sentence: keep only the complete sentences.
    If there is no complete sentence at all, keep the text as it is (something is better than silence)."""
    text = text.rstrip()
    if not text or text[-1] in ".!?…":
        return text
    ends = [m.end(1) for m in _SENTENCE_END.finditer(text)]
    return text[: ends[-1]] if ends else text


def split_first_sentence(text: str) -> Optional[tuple[str, str]]:
    """(first sentence, rest) once a complete sentence of reasonable length is available, else None."""
    for m in _SENTENCE_END.finditer(text):
        if m.end() >= FIRST_SEGMENT_MIN_CHARS and m.group(2):
            return text[: m.end()].strip(), text[m.end():]
    return None


def split_rest(text: str, max_chars: int = 200) -> list[str]:
    """The rest of a reply in pieces of at most `max_chars` (the TTS limit), cut at sentence ends where possible."""
    text = text.strip()
    out: list[str] = []
    while len(text) > max_chars:
        cut = max(text.rfind(". ", 0, max_chars), text.rfind("! ", 0, max_chars), text.rfind("? ", 0, max_chars))
        cut = cut + 1 if cut > 0 else (text.rfind(" ", 0, max_chars) if text.rfind(" ", 0, max_chars) > 0 else max_chars)
        out.append(text[:cut].strip())
        text = text[cut:].strip()
    if text:
        out.append(text)
    return out


def parse_meta(raw: str) -> dict[str, Any]:
    try:
        start, end = raw.find("{"), raw.rfind("}")
        return json.loads(raw[start : end + 1]) if start >= 0 < end else {}
    except ValueError:
        logger.info("live turn: teaching notes were not valid JSON")
        return {}


def speech_messages(engine: Any, state: Any, character: Character, user_text: str, level: str, notes: list[str], follow_up: str, mood: str) -> list:
    msgs = engine._build_llm_messages(state, character, user_text, level)
    system = msgs[0].content
    cut = system.find("OUTPUT FORMAT:")
    if cut > 0:
        system = system[:cut]
    # "Ask about X next time" is for opening a chat. Left in every turn, it kept pulling the talk back to X.
    system += notes_prompt_block(notes, follow_up if not getattr(state, "history", None) or len(state.history) <= 2 else "") + care_instructions(mood) + (SLOW_MODE if getattr(state, "slow_speech", False) else "") + "\n" + SPEECH_FORMAT
    msgs[0].content = system
    # Token budget: every token is spent again on every turn, and the free tier allows ~8k tokens a minute per model.
    # Keep the latest exchanges only; older facts reach the model through the learner notes (memory).
    history = msgs[1:-1]
    while len(history) > 2 and sum(len(m.content) for m in history) > LIVE_HISTORY_CHARS:
        history = history[2:]
    msgs[1:-1] = history
    # History keeps only the spoken words of earlier replies. Seen in real conversations: from the second turn on, the
    # model copies that pattern and drops the teaching-notes line. Show earlier replies in the full format (this request
    # only; the stored history is untouched). The notes of old turns are not kept, so they are shown as empty.
    msgs[1:-1] = [Message(role=m.role, content=m.content + PAST_NOTES) if m.role == "assistant" and SEPARATOR not in m.content else m for m in msgs[1:-1]]
    # With a long system prompt the model often forgets the `###` + JSON line (seen in real conversations): repeat it
    # beside the learner's latest words, which is where the model looks last. Only this request sees it, not the history.
    nudge = ASKED_NUDGE if asks_something(user_text) else ""
    msgs[-1] = Message(role=msgs[-1].role, content=msgs[-1].content + nudge + FORMAT_REMINDER)
    return msgs


async def live_turn(
    engine: Any,
    state: Any,
    character: Character,
    audio: bytes,
    audio_format: str,
    emit: Emit,
    notes: Optional[list[str]] = None,
    follow_up: str = "",
    session_mood: str = "ok",
) -> dict[str, Any]:
    """Run one turn and emit timed speech segments as they become ready. Returns a summary for the caller.

    `session_mood` is the worst mood earlier in this conversation: once someone has said they are struggling, the
    character stays gentle (no corrections) for the rest of the chat, even on turns that sound fine."""
    t0 = time.time()
    turn_id = uuid.uuid4().hex[:12]
    cursor = {"ms": 0}  # when the previous segment finishes (server clock)
    first_audio_ms: Optional[int] = None
    all_audio: list[bytes] = []
    tts_error: Optional[str] = None

    async def speak_segment(index: int, text: str, wav: Optional[bytes]) -> None:
        nonlocal first_audio_ms
        start = max(now_ms() + LEAD_MS, cursor["ms"])
        voice = dict(character.device_voice)
        if getattr(state, "slow_speech", False):
            voice["rate"] = round(float(voice.get("rate", 1.0)) * SLOW_RATE, 2)
        perf = build_performance(conversation_id=state.id, character_id=character.id, text=text, audio_chunks=[wav] if wav else [], kind="reply", start_at_ms=start, device_voice=voice, mood=cursor.get("mood", "ok"))
        perf.update({"id": f"{turn_id}-{index}", "turn_id": turn_id, "segment": index})
        cursor["ms"] = start + perf["duration_ms"]
        if first_audio_ms is None:
            first_audio_ms = int((start - t0 * 1000))
        await emit({"type": "performance", **perf}, [wav] if wav else None)

    async def tts(text: str) -> Optional[bytes]:
        nonlocal tts_error
        try:
            return await say_in_voice(engine._tts, text, character.voice_id)
        except Exception as e:  # noqa: BLE001 - the words still show; the voice is a bonus
            tts_error = str(e)
            logger.error("live turn TTS failed: %s", e)
            return None

    async def say_lines(lines: list[str]) -> None:
        tasks = [asyncio.create_task(tts(x)) for x in lines]
        for i, (line, task) in enumerate(zip(lines, tasks)):
            wav = await task
            if wav:
                all_audio.append(wav)
            await speak_segment(i, line, wav)

    # 1. Hear
    # Spelling hint for speech-to-text: names it would otherwise mishear (seen: "Rafid" heard as "Rayfud").
    hint = stt_hint(character, notes or [])
    try:
        heard = await (engine._stt.transcribe(audio, format=audio_format, prompt=hint) if hint else engine._stt.transcribe(audio, format=audio_format))
    except Exception as e:  # noqa: BLE001
        logger.error("live turn STT failed: %s", e)
        await emit({"type": "turn_error", "turn_id": turn_id, "message": "I could not hear that. Please try again."}, None)
        return {"turn_id": turn_id, "error": "stt"}
    user_text = heard.text.strip()
    timings: dict[str, int] = {"stt_ms": int((time.time() - t0) * 1000)}
    await emit({"type": "transcript", "turn_id": turn_id, "text": user_text}, None)

    if not user_text:
        line = "Sorry, I didn't catch that. Could you say it again?"
        await say_lines([line])
        await emit({"type": "turn_done", "turn_id": turn_id, "reply": line, "transcript": "", "ends_at_ms": cursor["ms"], "mood": "ok"}, None)
        return {"turn_id": turn_id, "reply": line, "user_text": "", "empty": True}

    # 2. Safety and care (a learner in crisis is answered with care, never with a canned redirect)
    blocked, mood = safety_with_care(check_content_safety(user_text, is_user_message=True, age_band=state.age_band), user_text)
    cursor["mood"] = mood  # the character's face follows how the learner seems
    if blocked and blocked != "self_harm":
        line = get_redirect_message(blocked, character_id=character.id)
        await say_lines([line])
        await emit({"type": "turn_done", "turn_id": turn_id, "reply": line, "transcript": user_text, "ends_at_ms": cursor["ms"], "mood": mood, "safety_blocked": True}, None)
        return {"turn_id": turn_id, "reply": line, "user_text": user_text, "safety_blocked": True, "mood": mood}
    if blocked == "self_harm":
        mood = "crisis"

    # 3. Think and speak at the same time
    state.user_transcripts.append(user_text)
    level = estimate_level(state.user_transcripts)
    care_mood = mood if mood != "ok" else ("low" if session_mood in ("low", "crisis") else "ok")
    cursor["mood"] = care_mood
    if wants_slow_speech(user_text) and not state.slow_speech:
        state.slow_speech = True  # stays on for the rest of this conversation
        logger.info("live turn %s: the learner asked for slower speech; slow mode on", turn_id)
    messages = speech_messages(engine, state, character, user_text, level, notes or [], follow_up, care_mood)

    spoken = ""
    meta_raw = ""
    first_sent = False
    tts_tasks: list[asyncio.Task] = []
    pieces: list[str] = []

    async def producer(check_echo: bool) -> None:
        nonlocal spoken, meta_raw, first_sent
        buf = ""
        in_meta = False
        async for delta in engine._llm.chat_stream(messages=messages, max_tokens=320, temperature=0.75):
            timings.setdefault("llm_first_ms", int((time.time() - t0) * 1000))
            if in_meta:
                meta_raw += delta
                continue
            buf += delta
            if SEPARATOR in buf:
                before, after = buf.split(SEPARATOR, 1)
                spoken += before
                meta_raw += after
                in_meta = True
                buf = ""
                continue
            if not first_sent:
                split = split_first_sentence(spoken + buf)
                if split:
                    first, rest = split
                    if check_echo and is_echo(first, user_text):
                        raise EchoReply(first)  # caught before any voice is made: nothing has been heard yet
                    pieces.append(first)
                    tts_tasks.append(asyncio.create_task(tts(first)))
                    first_sent = True
                    spoken = first + " "
                    buf = rest
        spoken += buf
        if not in_meta:
            trimmed = trim_unfinished(spoken)
            if trimmed != spoken.rstrip():
                logger.warning("live turn: reply was cut off, speaking only its complete sentences")
            spoken = trimmed
        if check_echo and not pieces and is_echo(spoken, user_text):
            raise EchoReply(spoken)
        rest_text = spoken[len(pieces[0]):] if pieces else spoken
        for chunk in split_rest(rest_text):
            pieces.append(chunk)
            tts_tasks.append(asyncio.create_task(tts(chunk)))

    timings["prompt_chars"] = sum(len(m.content) for m in messages)
    try:
        try:
            await producer(check_echo=True)
        except EchoReply as echo:
            # Seen in real conversations: the model sometimes "replies" by repeating the learner's sentence. Ask again
            # once with a nudge; the second answer is used as it is.
            logger.warning("live turn %s: reply echoed the learner (%r); asking again", turn_id, str(echo)[:80])
            timings["echo_retry"] = 1
            spoken, meta_raw, first_sent = "", "", False
            pieces.clear()
            tts_tasks.clear()
            messages[-1] = Message(role="user", content=messages[-1].content + ECHO_NUDGE)
            await producer(check_echo=False)
        timings["llm_done_ms"] = int((time.time() - t0) * 1000)
    except Exception as e:  # noqa: BLE001
        logger.error("live turn LLM failed: %s", e)
        for task in tts_tasks:
            task.cancel()
        if mood == "crisis":
            # Care never depends on the AI being available: someone in crisis always hears warmth and the helpline.
            pieces.clear()
            tts_tasks.clear()
            await say_lines([CRISIS_REPLY])
            await emit({"type": "turn_done", "turn_id": turn_id, "reply": CRISIS_REPLY, "transcript": user_text, "ends_at_ms": cursor["ms"], "mood": mood}, None)
            return {"turn_id": turn_id, "reply": CRISIS_REPLY, "user_text": user_text, "mood": mood, "fallback": "crisis"}
        wait_s = float(getattr(e, "retry_after", 0) or 0)
        if wait_s >= LONG_WAIT_S:  # the free AI quota needs minutes: say how long, so nobody keeps talking into silence
            minutes = max(1, round(wait_s / 60))
            message = f"I need a short rest. Let's talk again in about {minutes} minute{'s' if minutes > 1 else ''}!"
        else:
            message = "Our AI is busy right now. Please say that again in a moment."
        await emit({"type": "turn_error", "turn_id": turn_id, "message": message, "retry_after_s": int(wait_s)}, None)
        return {"turn_id": turn_id, "error": "llm"}

    if mood == "crisis":  # always point to real people who can help
        pieces.append(HELPLINE_LINE)
        tts_tasks.append(asyncio.create_task(tts(HELPLINE_LINE)))

    for i, (text, task) in enumerate(zip(pieces, tts_tasks)):
        wav = await task
        if wav:
            all_audio.append(wav)
        await speak_segment(i, text, wav)

    timings["voice_ready_ms"] = int((time.time() - t0) * 1000)
    meta = parse_meta(meta_raw)
    timings["notes_ok"] = int(bool(meta))  # did the teaching-notes line arrive and parse?
    if not meta:
        logger.warning("live turn %s: no teaching notes; reply ends %r, after separator %r", turn_id, spoken[-60:], meta_raw[:160])
    logger.info("live turn %s timings %s", turn_id, timings)
    meta_mood = meta.get("mood") if meta.get("mood") in ("ok", "low", "crisis") else "ok"
    if mood == "ok":
        mood = meta_mood
    correction = clean_correction(meta.get("correction"), user_text, mood if mood != "ok" else care_mood)
    reply =" ".join(p.strip() for p in pieces).strip() or "Tell me more!"
    response = TurnResponse(reply=reply, correction=correction, new_words=[str(w) for w in meta.get("new_words", []) if isinstance(w, str)][:5])
    cost = engine._finalize_turn_state(state=state, user_text=user_text, response=response, stt_seconds=heard.duration_seconds, llm_tokens_in=0, llm_tokens_out=len(spoken) // 4)

    await emit({
        "type": "turn_done", "turn_id": turn_id, "transcript": user_text, "reply": reply,
        "correction": correction.__dict__ if correction else None, "new_words": response.new_words, "mood": mood,
        "ends_at_ms": cursor["ms"], "first_audio_ms": first_audio_ms, "tts_error": tts_error, "timings": timings,
    }, None)
    return {
        "turn_id": turn_id, "reply": reply, "user_text": user_text, "response": response, "mood": mood, "level": level,
        "stt_seconds": heard.duration_seconds, "audio": all_audio, "cost_usd": cost, "first_audio_ms": first_audio_ms,
        "latency_ms": (time.time() - t0) * 1000,
    }
