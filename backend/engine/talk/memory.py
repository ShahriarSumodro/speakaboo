"""
What the characters remember about the learner's life.

After a few turns, a small AI pass turns the recent conversation into short notes ("Has a physics exam on Friday",
"Sister is called Mitu", "Loves cricket") and one thing worth following up next time. Notes are shared by all characters
(it is one person's life), injected into the character's prompt, and used to greet the learner when they come back.
"""

import json
import logging
from typing import Any, Optional

from backend.providers.base import Message

logger = logging.getLogger("speakaboo.engine.memory")

MAX_NOTES = 25

MEMORY_SYSTEM = """You keep short memory notes about a person, from their chats with a friendly AI character.
Given the existing notes and the latest conversation, return ONLY JSON:
{"notes": ["short fact about the person", ...], "follow_up": "one thing to ask about next time, or empty", "name": "their first name if they said it, else empty"}
Rules: keep facts the person said about themselves (name, studies, family, friends, hobbies, plans, worries, achievements, likes).
Merge duplicates, drop stale or trivial details, at most 25 notes, each under 12 words. Never store passwords, phone numbers,
addresses, or exact locations. Be kind and neutral in wording."""


def notes_prompt_block(notes: list[str], follow_up: str = "") -> str:
    if not notes and not follow_up:
        return ""
    lines = ["\nWHAT YOU REMEMBER ABOUT THIS PERSON (use naturally, never list it back to them):"]
    lines += [f"- {n}" for n in notes[:MAX_NOTES]]
    if follow_up:
        lines.append(f"- Worth asking about when it fits: {follow_up}")
    return "\n".join(lines)


def _json(text: str) -> dict[str, Any]:
    text = text.strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("no JSON object")
    return json.loads(text[start : end + 1])


async def update_notes(brain: Any, notes: list[str], recent: list[tuple[str, str]]) -> Optional[dict[str, Any]]:
    """Return {"notes", "follow_up", "name"} or None if the AI call fails (memory is a bonus, never a blocker)."""
    convo = "\n".join(f"{who}: {text}" for who, text in recent[-12:])
    user = f"EXISTING NOTES:\n{json.dumps(notes, ensure_ascii=False)}\n\nLATEST CONVERSATION:\n{convo}"
    try:
        res = await brain.chat(messages=[Message(role="system", content=MEMORY_SYSTEM), Message(role="user", content=user)], max_tokens=500, temperature=0.2, json_mode=True)
        data = _json(res.content)
        new_notes = [str(n).strip() for n in data.get("notes", []) if str(n).strip()][:MAX_NOTES]
        return {"notes": new_notes, "follow_up": str(data.get("follow_up", "")).strip(), "name": str(data.get("name", "")).strip()}
    except Exception as e:  # noqa: BLE001 - logged; the conversation must go on without memory
        logger.warning("memory update failed: %s", e)
        return None


GREETING_SYSTEM = """You are {name}. {persona}
Write ONE short spoken greeting (max 20 words) for a friend who just opened the app again. Use what you remember to make it
personal, e.g. ask about something they mentioned. Natural, warm, in character. Output only the greeting text."""


async def personal_greeting(brain: Any, character: Any, notes: list[str], follow_up: str) -> Optional[str]:
    if not notes and not follow_up:
        return None
    memory = notes_prompt_block(notes, follow_up)
    try:
        res = await brain.chat(
            messages=[Message(role="system", content=GREETING_SYSTEM.format(name=character.name, persona=character.persona_prompt[:600])), Message(role="user", content=memory)],
            max_tokens=80, temperature=0.8,
        )
        text = res.content.strip().strip('"').strip()
        return text[:200] if 4 < len(text) else None
    except Exception as e:  # noqa: BLE001
        logger.warning("personal greeting failed: %s", e)
        return None
