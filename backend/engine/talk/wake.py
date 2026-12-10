"""
Wake by name: which character (if any) did the learner just call?

A short clip is transcribed and checked for a character's name near the start ("Dusty", "hey Zappo, are you there?").
Names are listed per character in `wake_words` (with the spellings speech-to-text tends to produce, like "Jappo" for
"Zappo"); a close spelling also counts. Pure logic: no I/O.
"""

import difflib
import re
from typing import Iterable, Optional

from backend.engine.talk.characters import Character

NAME_WITHIN_FIRST_WORDS = 4  # the name must be among the first few words: a call, not a sentence about someone
FUZZY = 0.84


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z']+", text.lower().replace("’", "'"))


def find_wake(transcript: str, characters: Iterable[Character]) -> Optional[str]:
    """The id of the called character, or None. The earliest name in the clip wins."""
    words = _tokens(transcript)[:NAME_WITHIN_FIRST_WORDS + 2]
    best: Optional[tuple[int, str]] = None
    for ch in characters:
        names = [n for w in ch.wake_words for n in [_tokens(w)] if n]
        for name in names:
            n = len(name)
            for i in range(0, max(0, len(words) - n) + 1):
                if i >= NAME_WITHIN_FIRST_WORDS:
                    break
                window = words[i : i + n]
                if len(window) < n:
                    continue
                # a word that is only the name cut short is usually a real word ("dust" is not "Dusty")
                same = all(w == t or (len(t) >= 5 and not t.startswith(w) and difflib.SequenceMatcher(None, w, t).ratio() >= FUZZY) for w, t in zip(window, name))
                if same and (best is None or i < best[0]):
                    best = (i, ch.id)
    return best[1] if best else None
