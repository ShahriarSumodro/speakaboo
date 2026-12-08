"""Cheap checks on learner text before it is sent to an AI examiner (no AI call)."""

import re

_COMMON_ENGLISH_ANCHORS = {
    "i", "me", "my", "we", "you", "your", "he", "she", "it", "they", "their",
    "the", "a", "an", "this", "that", "these", "those", "am", "is", "are", "was", "were",
    "be", "been", "being", "have", "has", "had", "do", "does", "did", "can", "could",
    "will", "would", "should", "may", "might", "must", "to", "of", "in", "on", "at",
    "for", "with", "from", "by", "about", "as", "into", "and", "but", "or", "so",
    "because", "if", "when", "while", "although", "not", "no", "yes", "very", "more",
    "some", "many", "good", "best", "prefer", "think", "believe", "learn", "study",
    "work", "skill", "skills", "time", "people", "students", "help", "make", "need",
}


def is_nonsense_or_spam(text: str) -> bool:
    """Detect repeated single characters, keyboard mashing, or zero real English words."""
    clean = text.strip()
    if not clean:
        return True
    words = re.findall(r"[a-zA-Z']{1,}", clean.lower())
    alpha_words = [re.sub(r"[^a-z]", "", w) for w in words]
    alpha_words = [w for w in alpha_words if w]
    if not alpha_words:
        return True
    # Keyboard mashing: almost all tokens have no standard English vowels
    no_vowel_words = sum(1 for w in alpha_words if not re.search(r"[aeiouy]", w))
    if no_vowel_words / len(alpha_words) > 0.35:
        return True
    # Any natural response of 6+ words contains at least 1 common English anchor word
    if len(alpha_words) >= 6:
        anchor_hits = sum(1 for w in alpha_words if w in _COMMON_ENGLISH_ANCHORS)
        if anchor_hits == 0:
            return True
    unique_ratio = len(set(alpha_words)) / len(alpha_words)
    if len(alpha_words) >= 6 and unique_ratio < 0.22:
        return True
    if re.search(r"(.)\1{5,}", clean):
        return True
    return False
