"""
IELTS Speaking Engine (Parts 1, 2, 3), Learn vs. Mock Mode, Mic Check,
Read-Aloud Scripts, Custom Real-Situation Builder, and Honest 4-Criteria Reporting.

Rules enforced:
- Full Part 1 (familiar Qs), Part 2 (60s prep + up to 120s talk), Part 3 (analytical follow-ups).
- Learn mode provides hints / "Stuck?" sentence starters; Mock mode strictly forbids hints.
- 4 official criteria always included, with Pronunciation explicitly marked
  `scored: False` ("Pronunciation not scored") until a pronunciation provider is connected.
- Quotes exact phrases from user's own transcript, outputs 1-3 concrete fixes,
  a Band 8 sample rewrite, and attempt-vs-attempt comparison.
- Never fabricates scores for short (<15/25 words) or nonsense responses.
- Never imports `routes` or any AI provider name directly (`brain` is injected).
"""

import json
import math
import re
import struct
from typing import Any, Optional

from backend.engine.ielts.rubric_scoring import rubric_score
from backend.engine.ielts.text_checks import is_nonsense_or_spam
from backend.engine.ielts.band import format_band_range, round_to_ielts_band


# Original copyright-free IELTS Speaking sets (100% newly authored)
SPEAKING_SETS: list[dict[str, Any]] = [
    {
        "id": "spk_work_study_habits",
        "title": "Daily Focus & Study Habits",
        "theme": "Work, Study & Concentration",
        "bangla_summary": "পড়াশোনা, কাজ এবং দৈনন্দিন মনোযোগের অভ্যাস নিয়ে সম্পূর্ণ পার্ট ১–৩ অনুশীলন।",
        "part1": [
            "Do you prefer working or studying early in the morning or late at night?",
            "What kind of environment helps you concentrate without getting distracted?",
            "Do you use any paper notebooks or digital lists to plan your day?",
            "Has your daily routine changed much over the past two years?",
        ],
        "part2": {
            "topic": "Describe a skill or subject you found challenging at first but eventually improved at.",
            "bullets": [
                "what the skill or subject was",
                "why you found it difficult in the beginning",
                "what practical steps helped you improve",
                "and explain how you feel about your progress now.",
            ],
            "prep_seconds": 60,
            "talk_max_seconds": 120,
            "bangla_cue": "প্রথম দিকে কঠিন মনে হলেও পরে উন্নতি করেছেন এমন একটি দক্ষতার বর্ণনা দিন।",
        },
        "part3": [
            "Why do some adults struggle more than teenagers when learning technical skills?",
            "How effective are short daily practice sessions compared with weekend cramming?",
            "In what ways can teachers keep adult learners motivated after an initial setback?",
            "Do you think employers value self-taught practical skills as much as formal degrees?",
        ],
    },
    {
        "id": "spk_city_community",
        "title": "Neighborhoods & Urban Transport",
        "theme": "Cities, Community Spaces & Mobility",
        "bangla_summary": "শহরের যাতায়াত, এলাকা এবং স্থানীয় কমিউনিটি নিয়ে পার্ট ১–৩ অনুশীলন।",
        "part1": [
            "What do you appreciate most about the area where you live right now?",
            "Is public transport convenient in your neighborhood?",
            "Do neighbors in your building or street know each other well?",
            "Would you like to live in a quieter town or a busier city in the future?",
        ],
        "part2": {
            "topic": "Describe a public space in your city (such as a park, library, or market) that you enjoy visiting.",
            "bullets": [
                "where this place is located",
                "how often you go there and who you go with",
                "what activities people usually do there",
                "and explain why this place matters to the local community.",
            ],
            "prep_seconds": 60,
            "talk_max_seconds": 120,
            "bangla_cue": "আপনার শহরের পছন্দের কোনো পাবলিক জায়গা (পার্ক, লাইব্রেরি বা বাজার) নিয়ে বলুন।",
        },
        "part3": [
            "Why do rapidly growing cities often struggle to protect green public spaces?",
            "Should urban transport expansion prioritize buses and rail over private car lanes?",
            "How can shared libraries or community halls reduce social isolation among students and seniors?",
            "What trade-offs should city planners weigh between affordable housing and recreational parks?",
        ],
    },
    {
        "id": "spk_tech_communication",
        "title": "Digital Tools & Real Conversations",
        "theme": "Technology & Communication",
        "bangla_summary": "প্রযুক্তি ও বাস্তব যোগাযোগের পরিবর্তন নিয়ে আইইএলটিএস পার্ট ১–৩ সেট।",
        "part1": [
            "How many hours a day do you usually spend reading on a screen?",
            "Do you prefer sending voice messages or typing short texts?",
            "What is one app or tool you find genuinely useful for studying?",
            "Do you ever take breaks away from your phone on weekends?",
        ],
        "part2": {
            "topic": "Describe a memorable conversation you had with someone who changed your perspective.",
            "bullets": [
                "who you spoke with and where it happened",
                "what topic you were discussing",
                "what point the other person made",
                "and explain why it influenced your thinking afterward.",
            ],
            "prep_seconds": 60,
            "talk_max_seconds": 120,
            "bangla_cue": "আপনার দৃষ্টিভঙ্গি বদলে দেওয়া একটি স্মরণীয় কথোপকথনের বর্ণনা দিন।",
        },
        "part3": [
            "Has instant messaging made everyday communication clearer or more prone to misunderstandings?",
            "Why do difficult conversations still work better face to face than over text?",
            "How might automated translation tools affect motivation to learn foreign languages?",
            "Do workplaces benefit from limiting after-hours emails and chat messages?",
        ],
    },
    {
        "id": "spk_environment_food",
        "title": "Local Markets & Sustainable Choices",
        "theme": "Food, Habits & Environment",
        "bangla_summary": "স্থানীয় খাবার, বাজার ও পরিবেশবান্ধব অভ্যাস নিয়ে পার্ট ১–৩ অনুশীলন।",
        "part1": [
            "Do you prefer home-cooked meals or eating at neighborhood restaurants?",
            "Are traditional street markets popular in your hometown?",
            "Have your food habits changed since you started university or work?",
            "What small habit helps your household reduce waste?",
        ],
        "part2": {
            "topic": "Describe a practical change you or your family made to save energy or reduce waste.",
            "bullets": [
                "what the change was",
                "what motivated you to try it",
                "whether it was easy or inconvenient at first",
                "and explain what difference it has made over time.",
            ],
            "prep_seconds": 60,
            "talk_max_seconds": 120,
            "bangla_cue": "শক্তি সাশ্রয় বা বর্জ্য কমাতে পরিবারে নেওয়া কোনো বাস্তব পদক্ষেপের বর্ণনা দিন।",
        },
        "part3": [
            "Are individual recycling habits effective without stricter packaging rules for manufacturers?",
            "Why is locally grown produce sometimes more expensive than imported packaged goods?",
            "What role should schools and universities play in teaching practical sustainability?",
            "How can governments make reusable transport or clean power affordable for middle-income families?",
        ],
    },
    {
        "id": "spk_family_friends",
        "title": "Family, Friends & Relationships",
        "theme": "People, Relationships & Social Life",
        "bangla_summary": "পরিবার, বন্ধু ও সম্পর্ক নিয়ে পার্ট ১–৩ অনুশীলন।",
        "part1": [
            "Do you spend most of your free time with family or with friends?",
            "How often do you see your relatives who live in another city?",
            "What do you usually do when you meet your friends?",
            "Is it easy for you to make new friends?",
        ],
        "part2": {
            "topic": "Describe a person in your family who has had a strong influence on you.",
            "bullets": [
                "who this person is",
                "what kind of person he or she is",
                "what you have learned from this person",
                "and explain why this influence is important to you.",
            ],
            "prep_seconds": 60,
            "talk_max_seconds": 120,
            "bangla_cue": "আপনার পরিবারের এমন একজনের বর্ণনা দিন যিনি আপনাকে গভীরভাবে প্রভাবিত করেছেন।",
        },
        "part3": [
            "How have family relationships changed in your country over the last few decades?",
            "Do you think friends influence young people more than their parents do?",
            "Why do some people find it harder to keep friendships as they get older?",
            "What can communities do to help people who feel lonely?",
        ],
    },
    {
        "id": "spk_travel_places",
        "title": "Travel, Holidays & Local Places",
        "theme": "Travel, Tourism & Places",
        "bangla_summary": "ভ্রমণ, ছুটি ও পরিচিত জায়গা নিয়ে পার্ট ১–৩ অনুশীলন।",
        "part1": [
            "Do you like travelling to new places?",
            "What is the most interesting place near your home?",
            "Do you prefer to travel by bus, train or plane?",
            "What do you usually take with you on a long journey?",
        ],
        "part2": {
            "topic": "Describe a memorable trip you took with your family or friends.",
            "bullets": [
                "where you went and who you went with",
                "how you travelled there",
                "what you did during the trip",
                "and explain why the trip was memorable for you.",
            ],
            "prep_seconds": 60,
            "talk_max_seconds": 120,
            "bangla_cue": "পরিবার বা বন্ধুদের সঙ্গে করা কোনো স্মরণীয় ভ্রমণের বর্ণনা দিন।",
        },
        "part3": [
            "Why do more people travel for leisure today than in the past?",
            "What are the advantages and disadvantages of tourism for a small town?",
            "Do you think travelling abroad changes the way people think?",
            "How can tourists show more respect for local culture?",
        ],
    },
    {
        "id": "spk_health_sport",
        "title": "Health, Sport & Lifestyle",
        "theme": "Health, Exercise & Wellbeing",
        "bangla_summary": "স্বাস্থ্য, খেলাধুলা ও জীবনযাপন নিয়ে পার্ট ১–৩ অনুশীলন।",
        "part1": [
            "Do you do any sport or exercise regularly?",
            "What did you enjoy playing when you were a child?",
            "Do you try to eat healthy food?",
            "How do you usually relax after a stressful day?",
        ],
        "part2": {
            "topic": "Describe a time when you tried a new sport or physical activity.",
            "bullets": [
                "what the activity was",
                "why you decided to try it",
                "how you felt while you were doing it",
                "and explain whether you would do it again.",
            ],
            "prep_seconds": 60,
            "talk_max_seconds": 120,
            "bangla_cue": "নতুন কোনো খেলা বা শারীরিক কার্যকলাপ চেষ্টা করার একটি অভিজ্ঞতা বর্ণনা করুন।",
        },
        "part3": [
            "Why do many people find it difficult to exercise regularly?",
            "Should schools make physical education compulsory for all students?",
            "Do professional athletes deserve the high salaries they earn?",
            "How does mental health affect a person's physical health?",
        ],
    },
    {
        "id": "spk_media_culture",
        "title": "Media, Music & Culture",
        "theme": "Media, Entertainment & Traditions",
        "bangla_summary": "গণমাধ্যম, গান ও সংস্কৃতি নিয়ে পার্ট ১–৩ অনুশীলন।",
        "part1": [
            "What kind of music do you enjoy listening to?",
            "Do you prefer watching films at home or at a cinema?",
            "How do you usually get your news?",
            "Are there any festivals or traditions that are important in your family?",
        ],
        "part2": {
            "topic": "Describe a film, show or book that taught you something important.",
            "bullets": [
                "what it was and how you came across it",
                "what it was about",
                "what you learned from it",
                "and explain why you would recommend it to other people.",
            ],
            "prep_seconds": 60,
            "talk_max_seconds": 120,
            "bangla_cue": "যে সিনেমা, অনুষ্ঠান বা বই আপনাকে গুরুত্বপূর্ণ কিছু শিখিয়েছে তার বর্ণনা দিন।",
        },
        "part3": [
            "How has the way people consume news and entertainment changed with the internet?",
            "Do you think traditional customs will survive in the future?",
            "Should governments spend public money to support local music and art?",
            "Can films and books influence the way a society thinks?",
        ],
    },
]

READ_ALOUD_SCRIPTS: list[dict[str, Any]] = [
    {
        "id": "ra_linking_1",
        "title": "Urban Trees & Shaded Walkways",
        "focus": "Sentence stress & natural thought groups",
        "text": (
            "Although concrete towers absorb intense heat during midday traffic, "
            "rows of mature street trees can cool surrounding sidewalks noticeably. "
            "As a result, neighborhood walking becomes safer for commuters and older residents alike."
        ),
        "stress_tips": [
            "Stress contrast markers: 'Although', 'intense heat', 'As a result'.",
            "Pause briefly after 'traffic,' and 'sidewalks noticeably.' for clear pacing.",
        ],
        "bangla_tip": "'Although' এবং 'As a result'-এর মতো সংযোগকারী শব্দে হালকা জোর দিন এবং কমাতে ছোট বিরতি নিন।",
    },
    {
        "id": "ra_linking_2",
        "title": "Public Libraries in the Digital Era",
        "focus": "Chunking long complex sentences",
        "text": (
            "Even though thousands of textbooks are available online today, "
            "quiet municipal libraries remain vital spaces where students focus without home distractions. "
            "Providing reliable power and high-speed research terminals turns a modest hall into an engine of opportunity."
        ),
        "stress_tips": [
            "Group 'where students focus / without home distractions' as one smooth breath.",
            "Emphasize 'vital spaces' and 'engine of opportunity'.",
        ],
        "bangla_tip": "বড় বাক্যকে ছোট ছোট অর্থবোধক অংশে ভাগ করে পড়ুন যাতে উচ্চারণ স্বাভাবিক থাকে।",
    },
]


def get_speaking_sets() -> list[dict[str, Any]]:
    """Return all data-driven 3-part IELTS Speaking sets."""
    return [dict(s) for s in SPEAKING_SETS]


def get_speaking_set(set_id: str) -> Optional[dict[str, Any]]:
    for s in SPEAKING_SETS:
        if s["id"] == set_id:
            return dict(s)
    return None


def get_stuck_hint(
    set_id: str,
    part: str,
    mode: str = "learn",
    bangla_help_enabled: bool = True,
) -> dict[str, Any]:
    """Provide 'Stuck?' scaffolding in Learn mode; strictly deny in Mock mode."""
    if mode.strip().lower() == "mock":
        return {
            "allowed": False,
            "reason": "Hints and sentence starters are disabled in Mock mode to mirror real IELTS exam conditions.",
        }

    s = get_speaking_set(set_id) or SPEAKING_SETS[0]
    p = part.strip().lower()
    if p == "part1":
        starters = [
            "Honestly, I lean toward ... mainly because ...",
            "Back when I started college, I used to ..., whereas now ...",
        ]
        collocations = ["set aside focused time", "stick to a steady routine", "cut down on distractions"]
        bangla = "সরাসরি উত্তর দিয়ে ১টি কারণ ও ১টি ছোট উদাহরণ যোগ করুন।"
    elif p == "part2":
        starters = [
            "I'd like to talk about ..., which initially felt quite overwhelming because ...",
            "The turning point for me was when I decided to ...",
            "Looking back, I feel genuinely proud because ...",
        ]
        collocations = ["steep learning curve", "consistent daily effort", "tangible progress", "lasting confidence"]
        bangla = f"কার্ডের ৪টি পয়েন্ট ক্রমানুসারে বলুন ({s['part2']['bangla_cue']})।"
    else:
        starters = [
            "That's an interesting shift — from a broader perspective, ...",
            "On one hand, ...; on the other hand, we also have to weigh ...",
        ]
        collocations = ["long-term trade-off", "practical accessibility", "sustainable policy"]
        bangla = "নিজের গল্পের বদলে সমাজ বা সবার দৃষ্টিকোণ থেকে কারণ ও ফলাফল তুলনা করুন।"

    return {
        "allowed": True,
        "set_id": s["id"],
        "part": p,
        "sentence_starters": starters,
        "band8_collocations": collocations,
        "bangla_tip": bangla if bangla_help_enabled else "",
    }


def build_real_situation_practice(
    situation: str,
    goal: str = "",
    bangla_help_enabled: bool = True,
) -> dict[str, Any]:
    """Build custom speaking prompts for the learner's own real-life situation."""
    clean_sit = situation.strip()
    if not clean_sit:
        clean_sit = "University admissions or job interview in English"
    clean_goal = goal.strip() or "Sound calm, structured, and natural under follow-up questions"

    return {
        "situation": clean_sit,
        "goal": clean_goal,
        "bangla_tip": (
            f"'{clean_sit}' পরিস্থিতির জন্য ছোট ও স্পষ্ট বাক্যে মূল পয়েন্ট দিয়ে শুরু করুন এবং উদাহরণ দিন।"
            if bangla_help_enabled
            else ""
        ),
        "prompts": [
            f"Walk me through your background and why you are preparing for: {clean_sit}.",
            f"Suppose the listener asks an unexpected question during '{clean_sit}'. How would you respond calmly and clearly?",
            "Give a 60-second concise summary of what makes you well prepared for this exact situation.",
        ],
        "useful_phrases": [
            "To give you a concrete example from my experience...",
            "What I find most relevant in this context is...",
            "Let me clarify that point briefly...",
        ],
    }


def analyze_mic_level(pcm16_bytes: bytes = b"", client_rms_db: Optional[float] = None) -> dict[str, Any]:
    """Analyze mic audio bytes (16-bit PCM mono) or client RMS dBFS for volume & background noise."""
    db: Optional[float] = None
    peak_ratio: float = 0.0

    if pcm16_bytes and len(pcm16_bytes) >= 4:
        sample_count = len(pcm16_bytes) // 2
        samples = struct.unpack(f"<{sample_count}h", pcm16_bytes[: sample_count * 2])
        if samples:
            peak = max(abs(x) for x in samples)
            peak_ratio = round(peak / 32768.0, 3)
            rms = math.sqrt(sum(x * x for x in samples) / len(samples))
            db = round(20.0 * math.log10(max(rms, 1.0) / 32768.0), 1)
    elif client_rms_db is not None:
        db = round(float(client_rms_db), 1)

    if db is None:
        return {
            "status": "no_audio",
            "measured_db": None,
            "message": "No microphone audio received yet. Record 2–3 seconds in your room to test.",
            "ready": False,
        }

    if db < -48.0:
        status = "too_quiet"
        msg = "Microphone input is very quiet. Hold the phone 15–20 cm from your mouth or check mic permission."
        ready = False
    elif peak_ratio >= 0.96 or db > -3.0:
        status = "clipping_or_loud"
        msg = "Audio is peaking or room noise is very loud. Move slightly farther from the mic or find a quieter corner."
        ready = False
    elif -14.0 < db <= -3.0:
        status = "noisy_background"
        msg = "Room sounds fairly loud. Speak clearly and try reducing fan or street noise if possible."
        ready = True
    else:
        status = "good"
        msg = "Mic level looks clear and balanced for IELTS Speaking practice."
        ready = True

    return {
        "status": status,
        "measured_db": db,
        "peak_ratio": peak_ratio,
        "message": msg,
        "ready": ready,
    }


_DISCOURSE_MARKERS = {
    "honestly", "actually", "furthermore", "however", "although", "because",
    "therefore", "especially", "for example", "for instance", "on the other hand",
    "in addition", "meanwhile", "personally", "consequently", "ultimately",
}


def _extract_user_quotes(transcript: str, max_quotes: int = 3) -> list[str]:
    """Pull up to 3 verbatim snippets from the learner's own words as concrete evidence."""
    sentences = [s.strip() for s in re.split(r"[.!?]+", transcript.strip()) if s.strip()]
    quotes = []
    for sent in sentences[:max_quotes]:
        words = sent.split()
        snippet = " ".join(words[:14]) + ("..." if len(words) > 14 else "")
        quotes.append(snippet)
    return quotes


async def evaluate_speaking_attempt(
    transcript: str,
    part: str = "part2",
    prompt: str = "",
    duration_seconds: float = 60.0,
    brain_provider: Any = None,
) -> dict[str, Any]:
    """Evaluate a learner's IELTS Speaking response across all 4 official criteria.

    Pronunciation is ALWAYS marked `scored=False` until a real pronunciation
    scoring provider is wired in the AI Plug Room.
    """
    clean = transcript.strip()
    words = re.findall(r"\b[a-zA-Z']+\b", clean.lower())
    word_count = len(words)
    part_norm = part.strip().lower()
    min_words = 25 if part_norm in ("part2", "full") else 15

    if word_count < min_words:
        return {
            "sufficient_evidence": False,
            "word_count": word_count,
            "duration_seconds": duration_seconds,
            "band_low": None,
            "band_high": None,
            "range_label": "Too short to score",
            "reason": (
                f"Only {word_count} words recorded for {part_norm}. "
                f"Speak at least {min_words} words so we can evaluate fluency, vocabulary, and grammar honestly."
            ),
            "is_ai_estimate": True,
            "pronunciation_scored": False,
            "criteria": {
                "fluency_and_coherence": {"scored": False, "range_label": "Not enough speech", "evidence": [], "note": "Extend your answer with reasons and examples."},
                "lexical_resource": {"scored": False, "range_label": "Not enough speech", "evidence": [], "note": "Too short to judge vocabulary range."},
                "grammatical_range_and_accuracy": {"scored": False, "range_label": "Not enough speech", "evidence": [], "note": "Too short to judge sentence structures."},
                "pronunciation": {
                    "scored": False,
                    "range_label": "Not scored",
                    "evidence": [],
                    "note": "Pronunciation not scored — estimate excludes pronunciation until a provider is connected.",
                },
            },
            "fixes": [],
            "band8_sample": "",
        }

    if is_nonsense_or_spam(clean):
        return {
            "sufficient_evidence": False,
            "word_count": word_count,
            "duration_seconds": duration_seconds,
            "band_low": None,
            "band_high": None,
            "range_label": "Cannot score response",
            "reason": "The transcript contains repetitive filler or unintelligible text instead of real English sentences.",
            "is_ai_estimate": True,
            "pronunciation_scored": False,
            "criteria": {
                "fluency_and_coherence": {"scored": False, "range_label": "Cannot score", "evidence": [], "note": "Speak naturally in complete English sentences."},
                "lexical_resource": {"scored": False, "range_label": "Cannot score", "evidence": [], "note": "Meaningful words required."},
                "grammatical_range_and_accuracy": {"scored": False, "range_label": "Cannot score", "evidence": [], "note": "Meaningful sentences required."},
                "pronunciation": {
                    "scored": False,
                    "range_label": "Not scored",
                    "evidence": [],
                    "note": "Pronunciation not scored — no pronunciation provider connected.",
                },
            },
            "fixes": [],
            "band8_sample": "",
        }

    dur_min = max(0.2, duration_seconds / 60.0)
    wpm = round(word_count / dur_min, 1)

    criteria_keys = ["fluency_and_coherence", "lexical_resource", "grammatical_range_and_accuracy"]
    marked = await rubric_score(
        brain_provider,
        skill="speaking",
        task_prompt=f"IELTS Speaking {part_norm}. Question/cue card: {prompt or '(free topic)'}\n"
        f"Spoken for {duration_seconds:.0f} seconds ({wpm:.0f} words per minute).",
        learner_text=clean,
        criteria_keys=criteria_keys,
        fix_original_key="quote",
        want_band8=True,
        max_tokens=1100,
    )
    crit = marked["criteria"]

    # Overall mean over the 3 scored criteria (pronunciation strictly excluded!)
    overall_center = round_to_ielts_band(sum(c["band"] for c in crit.values()) / 3.0)
    low, high, range_label = format_band_range(overall_center, half_width=0.5)

    criteria_out: dict[str, Any] = {}
    for key, c in crit.items():
        criteria_out[key] = {
            "scored": True,
            "band": c["band"],
            "range_label": format_band_range(c["band"], 0.5)[2],
            "evidence": c["evidence"],
            "note": c["note"],
        }
    criteria_out["pronunciation"] = {
        "scored": False,
        "band": None,
        "range_label": "Not scored",
        "evidence": [],
        "note": "Pronunciation not scored — excluded until a pronunciation scoring provider is connected.",
    }

    return {
        "sufficient_evidence": True,
        "word_count": word_count,
        "duration_seconds": duration_seconds,
        "wpm": wpm,
        "band_low": low,
        "band_high": high,
        "range_label": range_label,
        "overall_mid": overall_center,
        "is_ai_estimate": True,
        "pronunciation_scored": False,
        "reason": (
            f"AI practice estimate ({word_count} words, {wpm:.0f} WPM). "
            "Pronunciation not scored — range reflects Fluency & Coherence, Lexical Resource, and Grammar only."
        ),
        "criteria": criteria_out,
        "fixes": marked["fixes"],
        "band8_sample": marked["band8_sample"],
        "can_retry": True,
    }


def compare_speaking_attempts(
    current: dict[str, Any],
    previous: Optional[dict[str, Any]],
) -> Optional[dict[str, Any]]:
    """Compare current speaking attempt with the learner's previous attempt on the same task."""
    if not previous:
        return None
    curr_mid = current.get("overall_mid")
    prev_mid = previous.get("overall_mid")
    if curr_mid is None or prev_mid is None:
        return None
    delta_band = round(float(curr_mid) - float(prev_mid), 1)
    delta_words = int(current.get("word_count", 0)) - int(previous.get("word_count", 0))
    trend = "improved" if delta_band > 0 else ("steady" if delta_band == 0 else "slightly_lower")
    return {
        "previous_range": previous.get("range_label", ""),
        "current_range": current.get("range_label", ""),
        "band_delta": delta_band,
        "word_count_delta": delta_words,
        "trend": trend,
        "summary": (
            f"Changed from {previous.get('range_label')} to {current.get('range_label')} "
            f"({delta_words:+d} words)."
        ),
    }
