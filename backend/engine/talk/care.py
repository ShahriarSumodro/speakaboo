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

_CRISIS = re.compile(
    r"\b(kill myself|killing myself|end my life|ending my life|suicid\w*|want to die|wanna die|better off dead|"
    r"hurt myself|hurting myself|self[- ]harm|cut myself|no reason to live|don'?t want to (live|be alive))\b",
    re.I,
)
_LOW = re.compile(
    r"\b(sad|lonely|alone|depress\w*|anxious|anxiety|stressed|stress|crying|cried|hopeless|worthless|tired of everything|"
    r"nobody (cares|loves)|no one (cares|to talk)|heartbroken|broke up|panic|scared|afraid|overwhelmed|miss (him|her|them))\b",
    re.I,
)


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
            "- Listen first. No corrections and no English lessons this turn.\n"
            "- Reflect their feeling in simple, warm words and ask one open, gentle question.\n"
            "- Do not rush to fix things or to change the subject; stay with them.\n"
        )
    return ""
