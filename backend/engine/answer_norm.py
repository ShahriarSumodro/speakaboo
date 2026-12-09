"""
One way to compare a typed answer with the key, for the 90-day course and the listening and reading tests.

A learner who knows the answer must not lose the mark for how they typed it. Seen in simulated learners: "decision." and "5.5." were
marked wrong because the full stop was kept, and three copies of this rule had drifted apart.

Case, spaces, quotes, trailing punctuation, apostrophes and hyphens versus spaces do not matter. Dots, colons and slashes inside
numbers and times do ("5.5", "10:30", "1/2").
"""

import re

_QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-", " ": " "})


def normalize_answer(text: str) -> str:
    s = (text or "").translate(_QUOTES).strip().lower()
    s = s.replace("'", "")  # don't = dont
    s = re.sub(r"(?<=\w)-(?=\w)", " ", s)  # well-known = well known
    s = re.sub(r"(?<=\d)[.:/](?=\d)", "\u0001", s)  # protect 5.5, 10:30, 1/2
    s = re.sub(r"[^\w\s%\u0001]", " ", s)  # every other punctuation mark is only punctuation
    s = s.replace("\u0001", ".")
    return re.sub(r"\s+", " ", s).strip()


_NUMBER = re.compile(r"^-?\d+(\.\d+)?%?$")


def _as_number(s: str):
    s = s.replace(" ", "")  # "40 %" is "40%"
    return float(s.rstrip("%")) if _NUMBER.match(s) else None


def answers_match(given: str, accepted: list[str]) -> bool:
    g = normalize_answer(given)
    if not g:
        return False
    keys = {normalize_answer(a) for a in accepted}
    if g in keys:
        return True
    n = _as_number(g)  # 7 is 7.0, and 6.50 is 6.5 (a band typed without its decimal is still right)
    return n is not None and any(_as_number(k) == n and k.endswith("%") == g.endswith("%") for k in keys if _as_number(k) is not None)  # a percentage is not a plain number
