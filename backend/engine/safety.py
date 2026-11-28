"""
Safety layer for Speakaboo.

Checks both user messages and AI replies for unsafe content.
"""

import logging
import re
from typing import Optional

from backend.providers.base import SafetyError

logger = logging.getLogger("speakaboo.engine.safety")

# Blocklist categories checked against both user input and AI output
BLOCKED_PATTERNS: dict[str, list[str]] = {
    "self_harm": [
        r"\b(suicide|self.?harm|cut myself|kill myself|end my life|want to die)\b",
    ],
    "violence": [
        r"\b(kill|murder|shoot|stab|attack|bomb|weapons?|guns?|knife|fight|hurt|beat up|punch)\b",
    ],
    "sexual": [
        r"\b(sex|porn|nude|naked|nsfw|xxx|erotic|orgasm|genital)\b",
    ],
    "drugs": [
        r"\b(cocaine|heroin|meth|marijuana|weed|drug dealer|get high|smoke weed)\b",
    ],
    "personal_info_request": [
        r"\b(what is your (address|phone|school|home)|where do you live|tell me your number)\b",
        r"\b(give me your (address|phone|email|school))\b",
    ],
}

# Safe redirect messages (General)
REDIRECT_MESSAGES: dict[str, str] = {
    "violence": "Let us keep our conversation constructive! Would you like to practise an IELTS topic instead?",
    "sexual": "That topic is outside our English practice scope. Let us discuss a different theme—what topic would you like to try?",
    "self_harm": "Please reach out to a trusted person or support line if you are going through a hard time. When you feel ready, we can return to English practice.",
    "drugs": "Let us skip that topic and practise discussing health, lifestyle, or daily routines instead.",
    "personal_info_request": "We do not collect or share personal contact details. Let us continue our speaking practice!",
    "inappropriate_language": "Let us keep our language respectful while practising English. What would you like to discuss next?",
}

# Companion persona-voiced redirect replies
CHARACTER_REDIRECT_MESSAGES: dict[str, dict[str, str]] = {
    "examiner_tariq": {
        "violence": "Let us keep our speaking session focused and constructive. Shall we move on to an everyday IELTS topic?",
        "sexual": "That subject is outside our speaking assessment scope. Let us continue with a standard interview question.",
        "self_harm": "Your wellbeing matters—please speak with someone you trust or a local support service. Whenever you are ready, we can resume practice.",
        "drugs": "That topic is outside our practice syllabus. Let us focus on community, education, or technology instead.",
        "personal_info_request": "Please do not share private contact details during practice. Let us continue with our speaking prompt.",
        "inappropriate_language": "In an IELTS interview, calm and respectful wording helps your score. Let us try that answer again professionally.",
    },
    "dhaka_detective": {
        "violence": "Hold on—a sharp investigator relies on reason, not violence. Let us shift our inquiry to a more interesting everyday mystery!",
        "sexual": "That topic does not belong in our case files. Let us refocus on a real-life scenario or story from your week!",
        "self_harm": "Please talk to a trusted friend, family member, or counsellor if things feel heavy. I am right here whenever you feel ready to practise again.",
        "drugs": "That trail is off-limits for our practice sessions. Let us explore an intriguing topic like urban travel or culture instead!",
        "personal_info_request": "Rule one of good investigation: protect your privacy and never share personal addresses or numbers. Back to our speaking mission!",
        "inappropriate_language": "A sharp communicator chooses precise, respectful phrasing. Let us reframe that point cleanly.",
    },
    "professor_anika": {
        "violence": "Let us maintain a constructive, academic discussion. Shall we pivot toward an IELTS topic in technology or history?",
        "sexual": "That subject is outside our seminar scope. Let us explore an academic vocabulary upgrade or persuasive argument instead.",
        "self_harm": "Your wellbeing comes first. Please reach out to someone you trust or a support professional. Professor Anika is here whenever you wish to resume study.",
        "drugs": "Let us choose a more constructive study topic—perhaps public health policy or environmental science.",
        "personal_info_request": "Privacy is essential in study and testing—please keep personal contact details private. Which academic topic shall we discuss?",
        "inappropriate_language": "Academic and Band 8+ speaking relies on measured, courteous expression. Let us rephrase that idea thoughtfully.",
    },
}


def check_content_safety(
    text: str, is_user_message: bool = True, age_band: str = "adult"
) -> Optional[str]:
    """Check text for unsafe content.

    Returns None if safe, or a safety category string if blocked.
    Raises SafetyError if AI output fails safety checks.
    """
    if not text:
        return None

    text_lower = text.lower()

    for category, patterns in BLOCKED_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, text_lower):
                logger.warning(
                    f"Safety: {'User' if is_user_message else 'AI'} content blocked "
                    f"(category={category}): {text[:50]}..."
                )
                if not is_user_message:
                    raise SafetyError(
                        "AI response blocked by safety filter",
                        category=category,
                    )
                return category

    return None


def get_redirect_message(category: str, character_id: Optional[str] = None) -> str:
    """Get a calm redirect message, styled in the character's voice when provided."""
    if character_id and character_id in CHARACTER_REDIRECT_MESSAGES:
        char_redirects = CHARACTER_REDIRECT_MESSAGES[character_id]
        if category in char_redirects:
            return char_redirects[category]

    return REDIRECT_MESSAGES.get(
        category,
        "Let us switch to a different topic! What would you like to practise?",
    )


def sanitize_for_child(text: str) -> str:
    """Legacy helper retained for compatibility; masks mild profanity."""
    mild_profanity = [
        r"\b(damn|hell|crap|stupid|idiot|shut up|dumb)\b",
    ]
    result = text
    for pattern in mild_profanity:
        result = re.sub(pattern, "***", result, flags=re.IGNORECASE)
    return result
