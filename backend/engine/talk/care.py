"""
Care: noticing when a learner is not okay.

Speakaboo is a friend to talk to, not therapy. When someone sounds sad or stressed, the character stops teaching and
listens. When someone may be in danger (self-harm, suicide), the character responds warmly, takes it seriously, and
points them to real people who can help right now. These rules apply to every character.

The helpline details below were checked on 2026-12-09 against kaanpeteroi.org and findahelpline.com; sources disagreed
on hours, so re-confirm before any public launch.
"""

import re
from typing import Literal

Mood = Literal["ok", "low", "crisis"]

HELPLINE_LINE = (
    "If you feel unsafe, please reach out right now: in Bangladesh you can call Kaan Pete Roi on 09612-119911 "
    "to talk to someone, or 999 in an emergency. You matter."
)

# People say this in many ways. Seen in a real test: "I consider not wanting to live anymore" was missed by the old list.
# Better to be gentle with someone who did not need it than to miss someone who did.
CRISIS_PATTERN = re.compile(
    r"\b(kill(ing)? myself|end(ing)? my (own )?life|take my (own )?life|suicid\w*|(want|wanna|going) to die|better off dead|"
    r"hurt(ing)? myself|self[- ]?harm\w*|cut(ting)? myself|no reason to live|"
    r"(don'?t|do not|not|never) (want|wanting|feel like|feeling like) (to )?(live|living|be alive|exist|wake up)|"
    r"wish (i|that i) (was|were|had) (dead|never been born|not been born)|end it all|can'?t go on|"
    r"no point (in )?(living|being alive|life)|life (is not|isn'?t) worth|give up on (life|living))\b",
    re.I,
)
_CRISIS = CRISIS_PATTERN
_LOW = re.compile(
    r"\b(sad|lonely|alone|depress\w*|anxious|anxiety|stressed|stress|crying|cried|hopeless|worthless|tired of everything|"
    r"nobody (cares|loves)|no one (cares|to talk)|heartbroken|broke up|panic|scared|afraid|overwhelmed|miss (him|her|them))\b",
    re.I,
)


CRISIS_REPLY = "I'm really glad you told me, and what you are feeling matters. You don't have to go through this alone. " + HELPLINE_LINE


def safety_with_care(blocked: str | None, text: str) -> tuple[str | None, Mood]:
    """Combine the topic filter with care. Returns (category to redirect, mood).

    Someone in crisis is always answered with care and the helpline (category "self_harm"), never with a topic redirect;
    someone who sounds low is never redirected at all (seen in a real test: a disclosure of suicidal thoughts that also
    said "setbacks can hurt a lot" got the canned "let's keep it friendly" reply)."""
    mood = detect_mood(text)
    if blocked == "self_harm" or mood == "crisis":
        return "self_harm", "crisis"
    if mood == "low":
        return None, mood
    return blocked, mood


def detect_mood(text: str) -> Mood:
    if _CRISIS.search(text or ""):
        return "crisis"
    if _LOW.search(text or ""):
        return "low"
    return "ok"


def care_instructions(mood: Mood) -> str:
    """Extra system-prompt rules for this turn."""
    if mood == "crisis":
        return (
            "\nCARE MODE - THE LEARNER MAY BE IN DANGER:\n"
            "- Drop all teaching. No corrections, no English tips, no jokes, no catchphrases.\n"
            "- Respond with warmth: say you are really glad they told you and that what they feel matters.\n"
            "- Gently encourage them to talk to someone they trust and to contact a helpline now; the app will add the number.\n"
            "- Ask one gentle question about whether they are safe right now. Never give methods or details about self-harm.\n"
        )
    if mood == "low":
        return (
            "\nCARE MODE - THE LEARNER SOUNDS LOW:\n"
            "- Listen first. No corrections, no English lessons and no catchphrases this turn.\n"
            "- Reflect their feeling in simple, warm words and ask one open, gentle question.\n"
            "- Do not rush to fix things or to change the subject; stay with them.\n"
        )
    return ""
