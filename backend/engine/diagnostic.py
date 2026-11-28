"""
Four-Skill IELTS Diagnostic Engine & Data-Driven Exam Track Registry.

Hard Rules enforced:
- Exam tracks live in data (`EXAM_TRACKS`), never hardcoded screen logic,
  leaving clean slots for future exams (PTE, TOEFL, Cambridge English).
- All diagnostic passages, transcripts, and questions are 100% original.
- Honest scoring: if a response is missing, too short, or gibberish/nonsense,
  we do NOT fabricate a band score (`sufficient_evidence = False`).
- Speaking explicitly notes `pronunciation_scored = False` until a pronunciation
  provider is connected in the AI Plug Room.
"""

from dataclasses import dataclass, asdict
import re
from typing import Any, Optional

from backend.engine.ielts_band import (
    compute_overall_ielts_band,
    convert_raw_score_to_band,
    format_band_range,
    round_to_ielts_band,
)
from backend.engine.placement import evaluate_placement


# Data-driven exam track definitions (future exams can be added here cleanly)
EXAM_TRACKS: list[dict[str, Any]] = [
    {
        "id": "ielts_academic",
        "name": "IELTS Academic",
        "short_name": "Academic",
        "score_scale": {"min": 1.0, "max": 9.0, "step": 0.5, "label": "Band"},
        "target_default": 8.0,
        "status": "active",
        "skills": ["listening", "reading", "writing", "speaking"],
        "summary": "University study, academic reading & charts/process writing (Band 1.0–9.0).",
        "bangla_summary": "উচ্চশিক্ষা ও একাডেমিক আইইএলটিএস প্রস্তুতি (ব্যান্ড ১.০–৯.০)।",
    },
    {
        "id": "ielts_general",
        "name": "IELTS General Training",
        "short_name": "General",
        "score_scale": {"min": 1.0, "max": 9.0, "step": 0.5, "label": "Band"},
        "target_default": 7.5,
        "status": "active",
        "skills": ["listening", "reading", "writing", "speaking"],
        "summary": "Work, migration, workplace/everyday reading & letter writing (Band 1.0–9.0).",
        "bangla_summary": "চাকরি ও অভিবাসনের জন্য জেনারেল ট্রেনিং আইইএলটিএস প্রস্তুতি।",
    },
]

EXAM_TRACK_MAP = {t["id"]: t for t in EXAM_TRACKS}


def list_exam_tracks() -> list[dict[str, Any]]:
    """Return all active data-driven exam tracks and daily study presets."""
    return [dict(t) for t in EXAM_TRACKS]


# Original diagnostic passages/questions (copyright-free, verified proving sentences)
_DIAGNOSTIC_PACKAGES: dict[str, dict[str, Any]] = {
    "ielts_academic": {
        "exam_type": "ielts_academic",
        "reading": {
            "id": "diag_read_acad_1",
            "title": "Cool Corridors in Dense Cities",
            "passage": (
                "Municipal planners in several subtropical cities have begun replacing dark asphalt "
                "sidewalks with pale, porous concrete. Field measurements taken across four summers "
                "showed afternoon surface temperatures along shaded pale walkways stayed up to 6 degrees "
                "Celsius cooler than adjacent traditional streets. Although installation costs roughly "
                "eighteen percent more upfront, city engineers report lower storm-water runoff because "
                "rainwater drains straight into the soil beneath the tiles. However, planners caution "
                "that porous concrete loses effectiveness if fine construction dust clogs its gaps, "
                "requiring twice-yearly street sweeping to preserve drainage."
            ),
            "questions": [
                {
                    "id": "r1",
                    "type": "true_false_not_given",
                    "prompt": "Pale porous sidewalks cost less to install initially than traditional dark asphalt.",
                    "options": ["TRUE", "FALSE", "NOT GIVEN"],
                    "answer": "FALSE",
                    "proving_sentence": "Although installation costs roughly eighteen percent more upfront...",
                    "explanation": "The passage states installation costs roughly 18% MORE upfront, contradicting 'cost less'.",
                },
                {
                    "id": "r2",
                    "type": "multiple_choice",
                    "prompt": "Why does porous concrete require regular sweeping?",
                    "options": [
                        "To keep its pale color bright for drivers",
                        "To stop fine dust from blocking drainage gaps",
                        "To reduce summer air conditioning bills",
                        "To prevent heavy vehicles from cracking the tiles",
                    ],
                    "answer": "To stop fine dust from blocking drainage gaps",
                    "proving_sentence": "However, planners caution that porous concrete loses effectiveness if fine construction dust clogs its gaps, requiring twice-yearly street sweeping to preserve drainage.",
                    "explanation": "Twice-yearly sweeping stops fine dust from clogging the gaps needed for drainage.",
                },
                {
                    "id": "r3",
                    "type": "short_answer",
                    "prompt": "Write NO MORE THAN TWO WORDS AND/OR A NUMBER: How much cooler can shaded pale walkways stay compared with adjacent streets (in degrees Celsius)?",
                    "answer": "6",
                    "accepted_variants": ["6", "6 degrees", "six"],
                    "proving_sentence": "...stayed up to 6 degrees Celsius cooler than adjacent traditional streets.",
                    "explanation": "Up to 6 (or 6 degrees) Celsius cooler is explicitly stated.",
                },
            ],
        },
        "listening": {
            "id": "diag_listen_1",
            "title": "University Study Pod Booking",
            "script": (
                "Librarian: Good morning, welcome to North Hall Study Commons. How can I help?\n"
                "Student: Hi, I need a quiet pod for two hours on Thursday afternoon to record a seminar rehearsal.\n"
                "Librarian: Sure. Our sound-insulated pods on Floor Three are free between 2:00 PM and 4:00 PM. "
                "Just bring your student ID card and note down the booking code GREEN-42.\n"
                "Student: Do they have an external USB microphone inside?\n"
                "Librarian: Not inside the pod itself, no, but you can borrow one from the Media Desk downstairs "
                "for free as long as you return it by 5:30 PM."
            ),
            "questions": [
                {
                    "id": "l1",
                    "type": "short_answer",
                    "prompt": "On which floor are the sound-insulated study pods located? (1–2 words/number)",
                    "answer": "3",
                    "accepted_variants": ["3", "three", "floor three", "floor 3", "third", "3rd"],
                    "proving_line": "Our sound-insulated pods on Floor Three are free between 2:00 PM and 4:00 PM.",
                    "explanation": "The librarian says 'Floor Three'.",
                },
                {
                    "id": "l2",
                    "type": "form_completion",
                    "prompt": "Complete the booking code: GREEN-____",
                    "answer": "42",
                    "accepted_variants": ["42", "green-42", "green 42"],
                    "proving_line": "...and note down the booking code GREEN-42.",
                    "explanation": "The missing number in the code is 42.",
                },
                {
                    "id": "l3",
                    "type": "multiple_choice",
                    "prompt": "Where must the student go to borrow a USB microphone?",
                    "options": [
                        "Floor Three Desk",
                        "North Hall Reception",
                        "Media Desk downstairs",
                        "IT Support Room",
                    ],
                    "answer": "Media Desk downstairs",
                    "proving_line": "...you can borrow one from the Media Desk downstairs for free...",
                    "explanation": "External USB microphones are borrowed from the Media Desk downstairs.",
                },
            ],
        },
        "writing": {
            "id": "diag_write_acad_1",
            "prompt": "Some people believe university students learn best in quiet libraries, while others prefer collaborative study cafes. Discuss why you think one environment is more effective for exam preparation.",
            "bangla_prompt": "কেউ মনে করেন শান্ত লাইব্রেরিতে পড়াশোনা সবচেয়ে ভালো হয়, আবার কেউ দলগত স্টাডি ক্যাফে পছন্দ করেন। পরীক্ষার প্রস্তুতির জন্য আপনার মতে কোনটি বেশি কার্যকর ও কেন লিখুন।",
            "min_words": 25,
            "recommended_words": 80,
        },
        "speaking": {
            "id": "diag_speak_1",
            "prompt": "Tell me about a practical skill you are improving right now, and explain how it will help you in your study or work.",
            "bangla_prompt": "এমন একটি দক্ষতার কথা বলুন যা আপনি এখন উন্নত করছেন এবং এটি আপনার পড়াশোনা বা কাজে কীভাবে সাহায্য করবে।",
            "min_words": 8,
            "recommended_words": 45,
        },
    },
    "ielts_general": {
        "exam_type": "ielts_general",
        "reading": {
            "id": "diag_read_gen_1",
            "title": "Community Bicycle Repair Workshop Notice",
            "passage": (
                "The Mirpur Neighborhood Cycle Club opens its weekend repair workshop every Saturday from "
                "9:00 AM to 1:00 PM behind the Central Park Tennis Courts. Volunteers provide free safety "
                "checks for brakes, chains, and tire pressure. Visitors must supply their own replacement "
                "inner tubes or brake pads if worn parts need changing. Families bringing children under "
                "sixteen are welcome, though a parent or guardian must sign the workshop safety sheet "
                "before tools are handed out."
            ),
            "questions": [
                {
                    "id": "r1",
                    "type": "true_false_not_given",
                    "prompt": "The workshop gives away free replacement inner tubes to visitors.",
                    "options": ["TRUE", "FALSE", "NOT GIVEN"],
                    "answer": "FALSE",
                    "proving_sentence": "Visitors must supply their own replacement inner tubes or brake pads if worn parts need changing.",
                    "explanation": "Visitors have to bring/supply their own replacement inner tubes.",
                },
                {
                    "id": "r2",
                    "type": "multiple_choice",
                    "prompt": "Where is the weekend bicycle workshop held?",
                    "options": [
                        "Inside Central Park Gate",
                        "Behind the Central Park Tennis Courts",
                        "Next to Mirpur Bus Station",
                        "At the Community Swimming Pool",
                    ],
                    "answer": "Behind the Central Park Tennis Courts",
                    "proving_sentence": "...every Saturday from 9:00 AM to 1:00 PM behind the Central Park Tennis Courts.",
                    "explanation": "The notice explicitly gives the location behind the Central Park Tennis Courts.",
                },
                {
                    "id": "r3",
                    "type": "short_answer",
                    "prompt": "Write NO MORE THAN TWO WORDS: Who must sign the safety sheet for visitors under sixteen?",
                    "answer": "parent or guardian",
                    "accepted_variants": ["parent", "guardian", "parent or guardian", "a parent", "parent/guardian"],
                    "proving_sentence": "...though a parent or guardian must sign the workshop safety sheet before tools are handed out.",
                    "explanation": "Either 'parent', 'guardian', or 'parent or guardian' is directly stated.",
                },
            ],
        },
        "listening": {
            "id": "diag_listen_gen_1",
            "title": "Neighborhood Parcel Locker Support Call",
            "script": (
                "Agent: Hello, QuickDrop Parcel Support. How can I assist you today?\n"
                "Caller: Hi, I tried opening Locker 19 at Banani Station, but my pickup PIN expired this morning.\n"
                "Agent: No problem. I can extend your pickup window by 48 hours at no extra charge. "
                "To verify your parcel, please confirm your surname and the last four digits of your phone.\n"
                "Caller: It's Chowdhury, and the digits are 7814.\n"
                "Agent: Great, I have refreshed your locker PIN. Check locker 19 before Wednesday at 6:00 PM."
            ),
            "questions": [
                {
                    "id": "l1",
                    "type": "short_answer",
                    "prompt": "Which locker number did the caller try to open?",
                    "answer": "19",
                    "accepted_variants": ["19", "locker 19", "nineteen"],
                    "proving_line": "I tried opening Locker 19 at Banani Station...",
                    "explanation": "Locker 19 is mentioned twice.",
                },
                {
                    "id": "l2",
                    "type": "form_completion",
                    "prompt": "Extra pickup extension granted: ____ hours",
                    "answer": "48",
                    "accepted_variants": ["48", "forty-eight", "48 hours"],
                    "proving_line": "I can extend your pickup window by 48 hours at no extra charge.",
                    "explanation": "The agent extends the pickup window by 48 hours.",
                },
                {
                    "id": "l3",
                    "type": "multiple_choice",
                    "prompt": "How much does extending the pickup window cost?",
                    "options": [
                        "50 BDT",
                        "100 BDT",
                        "Free (no extra charge)",
                        "Half the delivery fee",
                    ],
                    "answer": "Free (no extra charge)",
                    "proving_line": "...by 48 hours at no extra charge.",
                    "explanation": "'at no extra charge' means free.",
                },
            ],
        },
        "writing": {
            "id": "diag_write_gen_1",
            "prompt": "A friend from another city is visiting your neighborhood for a job interview next week. Write a short note suggesting where they should stay and how to travel comfortably.",
            "bangla_prompt": "অন্য শহর থেকে আপনার একজন বন্ধু চাকরির ইন্টারভিউয়ের জন্য আগামী সপ্তাহে আপনার এলাকায় আসছেন। কোথায় থাকবেন ও কীভাবে যাতায়াত করবেন তা জানিয়ে একটি সংক্ষিপ্ত পরামর্শ লিখুন।",
            "min_words": 25,
            "recommended_words": 80,
        },
        "speaking": {
            "id": "diag_speak_1",
            "prompt": "Tell me about a practical skill you are improving right now, and explain how it will help you in your study or work.",
            "bangla_prompt": "এমন একটি দক্ষতার কথা বলুন যা আপনি এখন উন্নত করছেন এবং এটি আপনার পড়াশোনা বা কাজে কীভাবে সাহায্য করবে।",
            "min_words": 8,
            "recommended_words": 45,
        },
    },
}


def get_diagnostic_package(exam_type: str = "ielts_academic", include_answers: bool = False) -> dict[str, Any]:
    """Return the 4-skill diagnostic test items for the chosen exam track."""
    normalized = exam_type if exam_type in _DIAGNOSTIC_PACKAGES else "ielts_academic"
    raw = _DIAGNOSTIC_PACKAGES[normalized]

    def _clean_questions(qs: list[dict[str, Any]]) -> list[dict[str, Any]]:
        cleaned = []
        for q in qs:
            if include_answers:
                cleaned.append(dict(q))
            else:
                item = {
                    k: v
                    for k, v in q.items()
                    if k not in ("answer", "accepted_variants", "proving_sentence", "proving_line", "explanation")
                }
                cleaned.append(item)
        return cleaned

    return {
        "exam_type": normalized,
        "reading": {
            "id": raw["reading"]["id"],
            "title": raw["reading"]["title"],
            "passage": raw["reading"]["passage"],
            "questions": _clean_questions(raw["reading"]["questions"]),
        },
        "listening": {
            "id": raw["listening"]["id"],
            "title": raw["listening"]["title"],
            "script": raw["listening"]["script"],
            "questions": _clean_questions(raw["listening"]["questions"]),
        },
        "writing": dict(raw["writing"]),
        "speaking": dict(raw["speaking"]),
    }


def _normalize_ans(val: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s-]", "", val.strip().lower())).strip()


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


def _is_nonsense_or_spam(text: str) -> bool:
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


_ACADEMIC_CONNECTORS = {
    "however", "therefore", "moreover", "furthermore", "consequently",
    "although", "whereas", "nevertheless", "despite", "additionally",
    "because", "since", "while", "firstly", "secondly", "overall", "meanwhile",
}


def _evaluate_objective_skill(
    skill: str,
    questions: list[dict[str, Any]],
    submitted: dict[str, str],
    exam_type: str,
) -> dict[str, Any]:
    answered_count = 0
    correct_count = 0
    item_feedback = []

    for q in questions:
        qid = q["id"]
        user_raw = (submitted.get(qid) or "").strip()
        if user_raw:
            answered_count += 1
        accepted = {_normalize_ans(q["answer"])}
        for var in q.get("accepted_variants", []):
            accepted.add(_normalize_ans(var))
        is_correct = bool(user_raw) and _normalize_ans(user_raw) in accepted
        if is_correct:
            correct_count += 1
        item_feedback.append({
            "question_id": qid,
            "user_answer": user_raw,
            "correct": is_correct,
            "expected_answer": q["answer"],
            "proof": q.get("proving_sentence") or q.get("proving_line", ""),
            "explanation": q["explanation"],
        })

    if answered_count == 0:
        return {
            "skill": skill,
            "sufficient_evidence": False,
            "band_low": None,
            "band_high": None,
            "range_label": "Not answered yet",
            "reason": f"No {skill} answers submitted. Answer the quick check to estimate your {skill} band range.",
            "weak_areas": [f"{skill}_unassessed"],
            "item_feedback": item_feedback,
            "is_ai_estimate": False,
        }

    if skill == "reading":
        weak_map = {
            "r1": "True/False/Not Given precision",
            "r2": "Identifying writer's reasoning & detail",
            "r3": "Scanning numbers under word-limit rules",
        }
    else:
        weak_map = {
            "l1": "Catching location details cleanly",
            "l2": "Form & code completion accuracy",
            "l3": "Distinguishing conditions in spoken dialogue",
        }

    weak_areas = [weak_map[f["question_id"]] for f in item_feedback if not f["correct"] and f["question_id"] in weak_map]
    conv = convert_raw_score_to_band(correct_count, len(questions), skill=skill, exam_type=exam_type)
    # 3-question mini diagnostic uses +/- 0.5 around approximate band, clipped strictly
    center = conv.approximate_band
    if correct_count == len(questions):
        center = 7.5
    elif correct_count == 0:
        center = 4.0
    low, high, label = format_band_range(center, half_width=0.5)

    return {
        "skill": skill,
        "sufficient_evidence": True,
        "correct": correct_count,
        "total": len(questions),
        "band_low": low,
        "band_high": high,
        "range_label": label,
        "reason": f"Approximate diagnostic score: {correct_count}/{len(questions)} correct ({conv.disclaimer}).",
        "weak_areas": weak_areas or ([f"{skill.title()} accuracy under time pressure"] if center < 7.0 else []),
        "item_feedback": item_feedback,
        "is_ai_estimate": False,
        "is_approximate": True,
    }


def _evaluate_writing_diagnostic(text: str) -> dict[str, Any]:
    clean = text.strip()
    words = re.findall(r"\b[a-zA-Z']+\b", clean.lower())
    word_count = len(words)

    if word_count < 25:
        return {
            "skill": "writing",
            "sufficient_evidence": False,
            "word_count": word_count,
            "band_low": None,
            "band_high": None,
            "range_label": "Too short to score",
            "reason": f"Only {word_count} words submitted. Write at least 25 words for an honest practice range.",
            "weak_areas": ["Developing reasons with full sentences (minimum 25 words for diagnostic)"],
            "is_ai_estimate": True,
        }

    if _is_nonsense_or_spam(clean):
        return {
            "skill": "writing",
            "sufficient_evidence": False,
            "word_count": word_count,
            "band_low": None,
            "band_high": None,
            "range_label": "Cannot score response",
            "reason": "Response contains repeated filler or unrecognizable words. Write real sentences answering the prompt.",
            "weak_areas": ["Relevant task response in clear English"],
            "is_ai_estimate": True,
        }

    unique_ratio = len(set(words)) / word_count
    avg_word_len = sum(len(w) for w in words) / word_count
    connectors = sum(1 for w in words if w in _ACADEMIC_CONNECTORS)
    sentences = [s.strip() for s in re.split(r"[.!?]+", clean) if s.strip()]
    avg_sentence_len = word_count / max(1, len(sentences))

    band = 4.5
    if word_count >= 55:
        band += 0.8
    elif word_count >= 35:
        band += 0.4
    if unique_ratio >= 0.65 and avg_word_len >= 4.5:
        band += 0.9
    elif unique_ratio >= 0.55:
        band += 0.5
    if connectors >= 2:
        band += 0.8
    elif connectors >= 1:
        band += 0.4
    if avg_sentence_len >= 13.0 and len(sentences) >= 3:
        band += 0.7
    elif avg_sentence_len >= 9.0:
        band += 0.3

    weak_areas = []
    if word_count < 60:
        weak_areas.append("Idea development and supporting examples")
    if connectors < 2:
        weak_areas.append("Cohesive linking words (however, therefore, because)")
    if avg_sentence_len < 12.0:
        weak_areas.append("Complex sentence variety (subordinate clauses)")
    if avg_word_len < 4.5 or unique_ratio < 0.58:
        weak_areas.append("Precise academic vocabulary range")

    low, high, label = format_band_range(round_to_ielts_band(band), half_width=0.5)
    return {
        "skill": "writing",
        "sufficient_evidence": True,
        "word_count": word_count,
        "band_low": low,
        "band_high": high,
        "range_label": label,
        "reason": f"AI practice estimate based on {word_count} words, cohesion markers ({connectors}), lexical diversity, and sentence structure.",
        "weak_areas": weak_areas or ["Fine-tuning Band 8+ lexical precision and argument nuance"],
        "is_ai_estimate": True,
    }


def _evaluate_speaking_diagnostic(transcript: str, duration_seconds: float = 25.0) -> dict[str, Any]:
    clean = transcript.strip()
    words = re.findall(r"\b[a-zA-Z']+\b", clean.lower())
    word_count = len(words)

    if word_count < 8:
        return {
            "skill": "speaking",
            "sufficient_evidence": False,
            "word_count": word_count,
            "pronunciation_scored": False,
            "band_low": None,
            "band_high": None,
            "range_label": "Too short to score",
            "reason": f"Only {word_count} spoken words captured. Speak at least 8 words for an honest estimate.",
            "weak_areas": ["Extending answers beyond a single phrase"],
            "is_ai_estimate": True,
        }

    if _is_nonsense_or_spam(clean):
        return {
            "skill": "speaking",
            "sufficient_evidence": False,
            "word_count": word_count,
            "pronunciation_scored": False,
            "band_low": None,
            "band_high": None,
            "range_label": "Cannot score response",
            "reason": "Speech sample contained unrecognizable or repetitive filler words.",
            "weak_areas": ["Clear relevant English phrasing"],
            "is_ai_estimate": True,
        }

    placement = evaluate_placement(clean, duration_seconds=duration_seconds)
    # Map CEFR score [1.0..4.0] plus lexical/fluency depth to IELTS speaking range [4.5..7.5]
    base_band = 4.0 + (placement.cefr_score - 1.0) * 1.1
    if word_count >= 45 and placement.vocabulary_variety >= 0.65:
        base_band += 0.5
    low, high, label = format_band_range(round_to_ielts_band(base_band), half_width=0.5)

    weak_areas = list(placement.recommendations[:2]) if base_band < 7.5 else ["Sustaining complex Part 3 arguments"]
    return {
        "skill": "speaking",
        "sufficient_evidence": True,
        "word_count": word_count,
        "wpm": placement.wpm,
        "pronunciation_scored": False,
        "band_low": low,
        "band_high": high,
        "range_label": label,
        "reason": (
            f"AI practice estimate (CEFR {placement.cefr_level}, {placement.wpm:.0f} WPM). "
            "Pronunciation not scored — estimate reflects fluency, vocabulary, and grammar range only."
        ),
        "weak_areas": weak_areas,
        "is_ai_estimate": True,
    }


def evaluate_four_skill_diagnostic(
    exam_type: str = "ielts_academic",
    reading_answers: Optional[dict[str, str]] = None,
    listening_answers: Optional[dict[str, str]] = None,
    writing_text: str = "",
    speaking_transcript: str = "",
    speaking_duration_seconds: float = 25.0,
) -> dict[str, Any]:
    """Run honest 4-skill diagnostic evaluation and return band ranges & weak priorities."""
    normalized_track = exam_type if exam_type in _DIAGNOSTIC_PACKAGES else "ielts_academic"
    pkg = _DIAGNOSTIC_PACKAGES[normalized_track]

    reading_res = _evaluate_objective_skill(
        "reading",
        pkg["reading"]["questions"],
        reading_answers or {},
        normalized_track,
    )
    listening_res = _evaluate_objective_skill(
        "listening",
        pkg["listening"]["questions"],
        listening_answers or {},
        normalized_track,
    )
    writing_res = _evaluate_writing_diagnostic(writing_text)
    speaking_res = _evaluate_speaking_diagnostic(speaking_transcript, duration_seconds=speaking_duration_seconds)

    skills = {
        "reading": reading_res,
        "listening": listening_res,
        "writing": writing_res,
        "speaking": speaking_res,
    }

    scored_mids: list[tuple[str, float]] = []
    for name, res in skills.items():
        if res["sufficient_evidence"] and res["band_low"] is not None and res["band_high"] is not None:
            mid = (res["band_low"] + res["band_high"]) / 2.0
            scored_mids.append((name, mid))

    if len(scored_mids) == 4:
        overall_mid = compute_overall_ielts_band(
            listening=dict(scored_mids)["listening"],
            reading=dict(scored_mids)["reading"],
            writing=dict(scored_mids)["writing"],
            speaking=dict(scored_mids)["speaking"],
        )
        o_low, o_high, o_label = format_band_range(overall_mid, half_width=0.5)
        overall_complete = True
        overall_note = "Estimated 4-skill diagnostic range (pronunciation excluded until provider connected)."
    elif len(scored_mids) >= 1:
        mean_partial = sum(m for _, m in scored_mids) / len(scored_mids)
        o_low, o_high, o_label = format_band_range(round_to_ielts_band(mean_partial), half_width=0.5)
        overall_complete = False
        overall_note = f"Partial practice estimate across {len(scored_mids)} of 4 skills. Complete all 4 for full range."
    else:
        o_low, o_high, o_label = None, None, "Insufficient evidence"
        overall_complete = False
        overall_note = "No skill had enough evidence to estimate a band range yet."

    # Rank weak skills ascending by midpoint, putting unassessed skills after weak assessed ones
    weak_assessed = [name for name, _ in sorted(scored_mids, key=lambda kv: kv[1])]
    unassessed = [name for name, res in skills.items() if not res["sufficient_evidence"]]
    weak_skills = weak_assessed + unassessed

    return {
        "exam_type": normalized_track,
        "overall_band_low": o_low,
        "overall_band_high": o_high,
        "overall_range_label": o_label,
        "overall_complete": overall_complete,
        "overall_note": overall_note,
        "is_ai_estimate": True,
        "pronunciation_scored": False,
        "weak_skills": weak_skills,
        "skills": skills,
    }
