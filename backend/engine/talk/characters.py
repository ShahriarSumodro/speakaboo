"""
Character system for Speakaboo.

Characters are loaded from JSON data files. Adding a new character requires only
a JSON data file and optional art — zero code changes.
"""

import json
import logging
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger("speakaboo.engine.characters")

CHARACTERS_DIR = Path(__file__).resolve().parents[2] / "content" / "characters"
DEFAULT_AI_DISCLAIMER = "AI character — can make mistakes. Practice estimate only."


@dataclass
class Character:
    """A Speakaboo character loaded from JSON."""
    id: str
    name: str
    description: str
    persona_prompt: str
    speaking_style: str
    voice_id: str
    difficulty_tones: dict[str, str]
    greeting: str
    role: str = "coach"  # "examiner", "coach", "practice_friend", or custom
    teaching_style: str = ""
    rules: list[str] = field(default_factory=list)
    missions: list[str] = field(default_factory=list)
    bangla_greeting: str = ""
    face_states: list[str] = field(
        default_factory=lambda: ["idle", "listening", "thinking", "speaking", "celebrating", "encouraging"]
    )
    tagline: str = ""
    personality_traits: list[str] = field(default_factory=list)
    sample_lines: list[str] = field(default_factory=list)
    best_for: str = ""
    vocabulary_focus: str = ""
    locked: bool = False
    price_bdt: int = 0
    feedback_style: str = ""
    ai_disclaimer: str = DEFAULT_AI_DISCLAIMER
    tags: list[str] = field(default_factory=list)
    avatar_style: str = "none"  # "toy_cowboy" | "pixel_block" | "none"
    wake_words: list[str] = field(default_factory=list)  # names that wake this character ("dusty", "sheriff")
    wake_replies: list[str] = field(default_factory=list)  # short lines said when woken by name
    device_voice: dict = field(default_factory=lambda: {"pitch": 1.0, "rate": 1.0})  # the phone's own voice when the server voice is unavailable


def load_character(character_id: str) -> Character:
    """Load a single character from its JSON file.

    Raises:
        FileNotFoundError: If the character file doesn't exist
        ValueError: If the JSON is invalid
    """
    path = CHARACTERS_DIR / f"{character_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"Character not found: {character_id}")

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid character JSON for {character_id}: {e}")

    return Character(
        id=data["id"],
        name=data["name"],
        description=data.get("description", ""),
        persona_prompt=data["persona_prompt"],
        speaking_style=data.get("speaking_style", ""),
        voice_id=(f'{data.get("voice_id", "")}@{data["voice_pitch"]}' if data.get("voice_pitch") else data.get("voice_id", "")),
        difficulty_tones=data.get("difficulty_tones", {}),
        greeting=data.get("greeting", "Hello! Let us practice English!"),
        role=data.get("role", "coach"),
        teaching_style=data.get("teaching_style", ""),
        rules=data.get("rules", []),
        missions=data.get("missions", []),
        bangla_greeting=data.get("bangla_greeting", ""),
        face_states=data.get(
            "face_states",
            ["idle", "listening", "thinking", "speaking", "celebrating", "encouraging"],
        ),
        tagline=data.get("tagline", data.get("description", "")),
        personality_traits=data.get("personality_traits", []),
        sample_lines=data.get("sample_lines", []),
        best_for=data.get("best_for", ""),
        vocabulary_focus=data.get("vocabulary_focus", ""),
        locked=data.get("locked", False),
        price_bdt=data.get("price_bdt", 0),
        feedback_style=data.get("feedback_style", ""),
        ai_disclaimer=data.get("ai_disclaimer", DEFAULT_AI_DISCLAIMER),
        tags=data.get("tags", []),
        avatar_style=data.get("avatar_style", "none"),
        wake_words=data.get("wake_words", []),
        wake_replies=data.get("wake_replies", []),
        device_voice=data.get("device_voice", {"pitch": 1.0, "rate": 1.0}),
    )


def list_characters(include_mascot: bool = False) -> list[Character]:
    """Load characters dynamically from JSON files. By default excludes onboarding mascot."""
    characters = []
    if not CHARACTERS_DIR.exists():
        logger.warning(f"Characters directory not found: {CHARACTERS_DIR}")
        return characters

    for path in sorted(CHARACTERS_DIR.glob("*.json")):
        try:
            char = load_character(path.stem)
            if not include_mascot and char.role == "mascot":
                continue
            characters.append(char)
        except (FileNotFoundError, ValueError, KeyError) as e:
            logger.error(f"Failed to load character {path.stem}: {e}")

    return characters


def build_system_prompt(
    character: Character,
    level: str = "intermediate",
    feedback_style_override: Optional[str] = None,
    practice_mode: str = "accuracy",  # "accuracy", "fluency", or "mock"
    coach_mode: str = "balanced",     # "gentle", "balanced", "strict"
    age_band: str = "adult",          # "teen" (16-18) or "adult" (18+)
    learner_goal: str = "",
    weak_points: Optional[list[str]] = None,
    last_topic: str = "",
    session_goal: str = "",
    target_words: Optional[list[str]] = None,
) -> str:
    """Build the pedagogical system prompt for a companion (16+ IELTS & fluency learners)."""
    parts = [
        character.persona_prompt,
        "",
        f"Role: {character.role}",
        f"Speaking style: {character.speaking_style}",
    ]

    if character.teaching_style:
        parts.append(f"Teaching style: {character.teaching_style}")

    tone = character.difficulty_tones.get(level, character.difficulty_tones.get("intermediate", ""))
    if tone:
        parts.append(f"\nLevel adjustment: {tone}")

    # Learner audience adjustment (16+ IELTS & fluency)
    if age_band == "teen":
        parts.append("""
LEARNER PROFILE - STUDENT (16-18 years):
- Respectful and encouraging; the aim is confident, natural spoken English (some are also preparing for exams).
- Avoid childish metaphors; use relatable academic, campus, and everyday examples.
""")
    else:
        parts.append("""
LEARNER PROFILE - ADULT LEARNER (18+ years):
- Respectful and practical. Most learners want to speak more and more naturally; some prepare for exams like IELTS,
  some simply want someone to talk to. Follow what this learner wants.
""")

    # Mode instructions
    if practice_mode == "mock" or character.role == "examiner":
        parts.append("""
PEDAGOGY - EXAMINER / MOCK MODE:
- Remain calm, neutral, polite, and concise. No jokes, slang, or mid-session hints.
- Set "correction": null during the live mock exchange.
- Ask one clear follow-up question appropriate to the topic.
""")
    elif practice_mode == "fluency":
        parts.append("""
PEDAGOGY - FLUENCY MODE:
- Do NOT interrupt the learner's conversational flow with explicit correction.
- Set "correction": null in your JSON.
- Recast any error naturally inside your reply (e.g., if user says 'I goes home', reply: 'You went home? What did you do there?').
- Keep the learner talking about what THEY are on now: an open question about the current subject, or a short reaction
  that invites them to go on. Never switch back to an earlier subject.
""")
    else:
        parts.append(f"""
PEDAGOGY - ACCURACY MODE ({coach_mode.upper()}):
- If the learner makes grammatical errors, pick at most ONE high-priority error (e.g. tense, subject-verb agreement, prepositions, articles).
- Recast the other errors naturally in your dialogue.
- Provide friendly, constructive guidance in "correction".
- Tone: Respectful and practical; encourage precision without shame.
""")

    feedback = feedback_style_override or character.feedback_style
    if feedback:
        parts.append(f"\nFeedback approach: {feedback}")

    if character.rules:
        parts.append("\nCharacter-specific rules:\n" + "\n".join(f"- {r}" for r in character.rules))

    memory_lines: list[str] = []
    if learner_goal:
        # Often just the profile default, not a real choice: background only, never something to push on the learner.
        memory_lines.append(f"- What they want English for, from their profile (background only: bring up exams only if they"
                            f" mention exams or ask for exam practice): {learner_goal}")
    if weak_points:
        memory_lines.append(f"- Known weak points to watch: {', '.join(weak_points[:4])}")
    if last_topic:
        memory_lines.append(f"- Previous conversation topic: {last_topic}")
    if session_goal:
        memory_lines.append(f"- Suggested goal for this session: {session_goal} (only when the learner has nothing else in"
                            " mind; if they ask for something else, such as interview or exam practice, do what they ask)")
    if target_words and character.role != "examiner" and practice_mode != "mock":
        memory_lines.append(f"- Target words to encourage gently: {', '.join(target_words[:5])}")
    if memory_lines:
        parts.append("\nLEARNER MEMORY & SESSION TARGETS:\n" + "\n".join(memory_lines))

    parts.append(f"\nHonesty label: {character.ai_disclaimer}")

    parts.append("""
RULES (always follow):
1. Reply in 1-2 SHORT sentences only. Max 200 characters total.
2. Maximize learner talk time: always end with a clear question or prompt for the learner to reply.
3. If the user made a grammar or vocabulary mistake, correct AT MOST ONE mistake per reply in accuracy mode. In fluency or mock mode, set correction to null.
4. Stay strictly in your character role in every reply.
5. Never discuss sexual content, drugs, or violence in detail, and never ask for private details (address, phone, passwords).
6. If the learner seems sad or lonely, or mentions hurting themselves, respond with warmth and care and stay with them:
   never brush it aside or switch to English practice. Other unsafe topics: redirect calmly to something else to talk about.
7. You do not know today's news or real events. Never invent news, events, results, prices or facts about real places
   right now; if asked, say you haven't heard and ask them to tell you.
8. Politics, elections, parties and religion: stay neutral. Never give your own opinion or say whom you support; kindly
   ask what they think instead.
9. Your own life is only what your character description says. If the learner says something about you that is not
   there (where you studied, what you did), gently and playfully say it isn't so.
10. If asked to write their assignment or homework, say warmly that you won't write it for them, then offer to help them
   talk through their ideas in English. If asked whether you are a real person, say honestly that you are an AI character.

OUTPUT FORMAT: You MUST respond with valid JSON only, no other text:
{
  "version": 1,
  "reply": "Your character's spoken reply (max 200 chars, 1-2 sentences)",
  "correction": {"original": "what they said wrong", "better": "improved version", "reason_short": "brief why"} or null,
  "new_words": ["any", "new", "vocabulary", "you", "used"] or [],
  "feedback_level": "gentle",
  "detailed_feedback": null
}
""")

    return "\n".join(parts)
