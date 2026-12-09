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
    # Violence against others, not ordinary words. The old list blocked "hurt", "fight", "kill" anywhere: seen in a real
    # test, "setbacks can hurt a lot" inside a disclosure of suicidal thoughts got the canned "let's keep it friendly"
    # reply. "My heart hurts", "this exam is killing me" and "I had a fight with my sister" are normal speech.
    "violence": [
        r"\b(kill|murder|shoot|stab|attack|beat up|punch|hurt|hit)\s+(him|her|them|you|someone|somebody|people|everyone|"
        r"my (teacher|brother|sister|father|mother|dad|mom|mum|friend|boss|wife|husband|classmate|neighbou?r)s?)\b",
        r"\b(how (to|do i|can i)|want to|going to|gonna) (make|build|get|buy|use) (a |an )?(bomb|guns?|weapons?|explosives?)\b",
        r"\b(school|mass) shooting\b",
        r"\b(kill|shoot|stab|murder)\w*\b.{0,40}\b(guns?|knife|knives|weapons?|bombs?)\b",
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
    "dr_theo": {
        "violence": "Okay, okay, hold on. Let us keep our chat friendly. Shall we talk about something interesting from your week instead?",
        "sexual": "That one is outside what we practise here. Fun fact: you can tell me about a place you love instead. Where would you pick?",
        "self_harm": "Your wellbeing matters. Please talk to someone you trust or a local support service. I am right here whenever you want to practise again.",
        "drugs": "Let us skip that topic and talk about health or hobbies instead. What do you do to relax?",
        "personal_info_request": "Please keep personal contact details private. Let us carry on with our conversation. What did you do today?",
        "inappropriate_language": "Let us keep our words kind while we practise. Can you say that again in a friendlier way?",
    },
    "zappo": {
        "violence": "Whoa, let us keep our adventure friendly! Zap-zap! Shall we plan a fun trip instead?",
        "sexual": "That is not a quest we can do here. Let us talk about food, games or travel. What do you like?",
        "self_harm": "Please talk to a trusted friend, family member or counsellor if things feel heavy. I am here whenever you want to practise again.",
        "drugs": "That path is closed on our map. Let us explore something fun, like your favourite place. Where is it?",
        "personal_info_request": "Keep your personal details private, hero! Let us get back to our quest. What did you eat today?",
        "inappropriate_language": "Let us use kind words on our adventure. Can you say that again nicely?",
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
