"""
Official IELTS Band Rounding and Score Conversion Rules.

Follows the official IELTS overall rounding convention verified against ielts.org:
- Overall score = arithmetic mean of Listening, Reading, Writing, Speaking
  (or weighted Task 1 + Task 2 * 2 / 3 for Writing).
- Fractional rounding to nearest 0.5 band:
  - < .25  -> .0 (down)
  - .25 .. < .75 -> .5
  - >= .75 -> next whole band (up)
- Listening and Reading 40-question raw-to-band conversion tables are explicitly
  labelled *approximate* for practice tests.
"""

from dataclasses import dataclass
import math


def clamp_band(score: float) -> float:
    """Clamp an IELTS score strictly to [1.0, 9.0]."""
    return max(1.0, min(9.0, score))


def round_to_ielts_band(raw_score: float) -> float:
    """Round any numeric IELTS average to the nearest half band per official rules.

    Examples:
        6.125 -> 6.0
        6.25  -> 6.5
        6.50  -> 6.5
        6.75  -> 7.0
        6.875 -> 7.0
    """
    clamped = clamp_band(raw_score)
    whole = math.floor(clamped)
    frac = clamped - whole
    # Small epsilon handles IEEE-754 representation (e.g. 0.2499999999999999)
    if frac < 0.25 - 1e-9:
        result = float(whole)
    elif frac < 0.75 - 1e-9:
        result = float(whole) + 0.5
    else:
        result = float(whole) + 1.0
    return clamp_band(result)


def compute_overall_ielts_band(
    listening: float,
    reading: float,
    writing: float,
    speaking: float,
) -> float:
    """Compute official IELTS Overall Band Score from 4 skill bands."""
    mean = (listening + reading + writing + speaking) / 4.0
    return round_to_ielts_band(mean)


def compute_writing_combined_band(task1_band: float, task2_band: float) -> float:
    """Task 2 carries twice the weight of Task 1 in IELTS Writing."""
    weighted = (task1_band + 2.0 * task2_band) / 3.0
    return round_to_ielts_band(weighted)


def format_band_range(center_band: float, half_width: float = 0.5) -> tuple[float, float, str]:
    """Produce an honest band range [low, high] rounded to half bands."""
    low = round_to_ielts_band(clamp_band(center_band - half_width))
    high = round_to_ielts_band(clamp_band(center_band + half_width))
    if low == high:
        high = clamp_band(round_to_ielts_band(low + 0.5))
    return low, high, f"{low:.1f} - {high:.1f}"


@dataclass(frozen=True)
class BandConversionResult:
    raw_correct: int
    total_questions: int
    approximate_band: float
    band_low: float
    band_high: float
    range_label: str
    is_approximate: bool = True
    disclaimer: str = "Approximate practice conversion (official paper difficulty varies slightly)."


# Standard approximate 40-question IELTS Listening cutoffs (upper thresholds checked descending)
_LISTENING_40Q_CUTOFFS: list[tuple[int, float]] = [
    (39, 9.0),
    (37, 8.5),
    (35, 8.0),
    (32, 7.5),
    (30, 7.0),
    (26, 6.5),
    (23, 6.0),
    (18, 5.5),
    (16, 5.0),
    (13, 4.5),
    (11, 4.0),
    (8, 3.5),
    (6, 3.0),
    (4, 2.5),
]

# Standard approximate 40-question IELTS Academic Reading cutoffs
_ACADEMIC_READING_40Q_CUTOFFS: list[tuple[int, float]] = [
    (39, 9.0),
    (37, 8.5),
    (35, 8.0),
    (33, 7.5),
    (30, 7.0),
    (27, 6.5),
    (23, 6.0),
    (19, 5.5),
    (15, 5.0),
    (13, 4.5),
    (10, 4.0),
    (8, 3.5),
    (6, 3.0),
    (4, 2.5),
]

# General Training Reading requires higher raw scores for upper bands (published ielts.org guidance)
_GENERAL_READING_40Q_CUTOFFS: list[tuple[int, float]] = [
    (40, 9.0),
    (39, 8.5),
    (37, 8.0),
    (36, 7.5),
    (34, 7.0),
    (32, 6.5),
    (30, 6.0),
    (27, 5.5),
    (23, 5.0),
    (19, 4.5),
    (15, 4.0),
    (12, 3.5),
    (9, 3.0),
    (6, 2.5),
]


def convert_raw_score_to_band(
    correct_count: int,
    total_questions: int,
    skill: str,
    exam_type: str = "ielts_academic",
) -> BandConversionResult:
    """Convert raw Listening/Reading correct count to an approximate IELTS band & range."""
    total = max(1, total_questions)
    correct = max(0, min(correct_count, total))
    scaled_40 = round((correct / total) * 40)

    skill_norm = skill.strip().lower()
    is_general = "general" in exam_type.strip().lower()
    if skill_norm == "listening":
        table = _LISTENING_40Q_CUTOFFS
    elif is_general:
        table = _GENERAL_READING_40Q_CUTOFFS
    else:
        table = _ACADEMIC_READING_40Q_CUTOFFS

    approx = 2.0
    for min_raw, band in table:
        if scaled_40 >= min_raw:
            approx = band
            break

    spread = 0.5 if total >= 20 else 1.0
    low, high, label = format_band_range(approx, half_width=spread)
    return BandConversionResult(
        raw_correct=correct,
        total_questions=total,
        approximate_band=approx,
        band_low=low,
        band_high=high,
        range_label=label,
    )
