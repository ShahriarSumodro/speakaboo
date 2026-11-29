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

from backend.engine.diagnostic import _is_nonsense_or_spam
from backend.engine.ielts_band import format_band_range, round_to_ielts_band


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

    if _is_nonsense_or_spam(clean):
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

    # Heuristic baseline signals (also ensures eval consistency across 3 repeats)
    sentences = [s.strip() for s in re.split(r"[.!?]+", clean) if s.strip()]
    avg_sentence_len = word_count / max(1, len(sentences))
    unique_ratio = len(set(words)) / word_count
    avg_word_len = sum(len(w) for w in words) / word_count
    lower_clean = clean.lower()
    marker_hits = sum(1 for m in _DISCOURSE_MARKERS if m in lower_clean)
    dur_min = max(0.2, duration_seconds / 60.0)
    wpm = round(word_count / dur_min, 1)

    # 1. Fluency & Coherence
    fc_score = 4.6
    if word_count >= (120 if part_norm == "part2" else 55):
        fc_score += 1.6
    elif word_count >= (80 if part_norm == "part2" else 35):
        fc_score += 1.0
    elif word_count >= (45 if part_norm == "part2" else 20):
        fc_score += 0.5
    if marker_hits >= 4:
        fc_score += 1.5
    elif marker_hits >= 2:
        fc_score += 0.8
    elif marker_hits >= 1:
        fc_score += 0.4
    if 85 <= wpm <= 165:
        fc_score += 0.7
    fc_band = round_to_ielts_band(fc_score)

    # 2. Lexical Resource
    lr_score = 4.5
    if unique_ratio >= 0.68 and avg_word_len >= 5.0:
        lr_score += 2.3
    elif unique_ratio >= 0.62 and avg_word_len >= 4.6:
        lr_score += 1.6
    elif unique_ratio >= 0.54 and avg_word_len >= 4.2:
        lr_score += 0.9
    elif unique_ratio >= 0.45:
        lr_score += 0.4
    if marker_hits >= 3:
        lr_score += 0.8
    elif marker_hits >= 1:
        lr_score += 0.3
    if word_count >= 110:
        lr_score += 0.6
    lr_band = round_to_ielts_band(lr_score)

    # 3. Grammatical Range & Accuracy
    gr_score = 4.6
    if avg_sentence_len >= 16.0 and len(sentences) >= 4:
        gr_score += 2.2
    elif avg_sentence_len >= 13.0 and len(sentences) >= 2:
        gr_score += 1.4
    elif avg_sentence_len >= 9.5:
        gr_score += 0.8
    elif avg_sentence_len >= 7.0:
        gr_score += 0.4
    subordinators = sum(1 for w in words if w in {"which", "although", "whereas", "because", "while", "since", "unless", "whenever", "though"})
    if subordinators >= 3:
        gr_score += 1.3
    elif subordinators == 2:
        gr_score += 0.8
    elif subordinators == 1:
        gr_score += 0.4
    gr_band = round_to_ielts_band(gr_score)

    # Overall mean over the 3 scored criteria (pronunciation strictly excluded!)
    overall_center = round_to_ielts_band((fc_band + lr_band + gr_band) / 3.0)
    low, high, range_label = format_band_range(overall_center, half_width=0.5)
    quotes = _extract_user_quotes(clean, max_quotes=3)

    # Deterministic fallback fixes + Band 8 rewrite (upgraded by brain_provider if live)
    fixes = []
    if marker_hits < 2:
        fixes.append({
            "quote": quotes[0] if quotes else clean[:60],
            "issue": "Add clearer linking words (e.g., 'mainly because', 'on top of that', 'looking back').",
            "improved": f"Honestly, {quotes[0] if quotes else 'this matters'} mainly because it built steady habits over time.",
        })
    if avg_word_len < 4.5 or unique_ratio < 0.60:
        fixes.append({
            "quote": quotes[-1] if quotes else clean[:60],
            "issue": "Replace repeated simple words with natural Band 8 collocations.",
            "improved": "Use precise expressions like 'practical turning point', 'consistent routine', or 'tangible progress'.",
        })
    if avg_sentence_len < 12.0:
        fixes.append({
            "quote": quotes[0] if quotes else clean[:60],
            "issue": "Combine short separate clauses with 'which' or 'although'.",
            "improved": "Try linking a main idea with its result using ', which gradually helped me feel far more confident.'",
        })
    if not fixes:
        fixes.append({
            "quote": quotes[0] if quotes else clean[:60],
            "issue": "Add one concrete real-world detail or time contrast to lift toward Band 8.5.",
            "improved": "Include a brief past-vs-present contrast (e.g., 'Whereas earlier I hesitated..., nowadays I can...').",
        })
    fixes = fixes[:3]

    band8_sample = (
        f"Looking at the question ({prompt or 'this topic'}), one clear approach is to combine steady daily effort "
        "with honest self-review. Initially, I found staying consistent challenging because distractions kept breaking "
        "my focus; however, once I scheduled short timed sessions, my accuracy improved noticeably. Looking back, "
        "that simple adjustment proved to be a turning point in my confidence."
    )

    # Enrich fixes & Band 8 rewrite using brain_provider when connected (never throws on empty mock output)
    if brain_provider is not None:
        try:
            sys_p = (
                "You are an IELTS Speaking coach. Return ONLY valid JSON with keys: "
                "'fixes' (list of 1 to 3 objects with quote, issue, improved) and "
                "'band8_sample' (string ~75-110 words directly answering the prompt while staying faithful to the student's topic)."
            )
            usr_p = f"Part: {part_norm}\nPrompt: {prompt}\nStudent transcript: {clean}"
            raw_ai = await brain_provider.generate_response(
                system_prompt=sys_p,
                messages=[{"role": "user", "content": usr_p}],
                max_tokens=450,
            )
            cleaned_json = raw_ai.strip()
            if "```json" in cleaned_json:
                cleaned_json = cleaned_json.split("```json", 1)[1].split("```", 1)[0].strip()
            elif "```" in cleaned_json:
                cleaned_json = cleaned_json.split("```", 1)[1].split("```", 1)[0].strip()
            parsed = json.loads(cleaned_json)
            if isinstance(parsed.get("fixes"), list) and parsed["fixes"]:
                valid_fixes = [
                    {
                        "quote": str(f.get("quote", quotes[0] if quotes else "")),
                        "issue": str(f.get("issue", "")),
                        "improved": str(f.get("improved", "")),
                    }
                    for f in parsed["fixes"][:3]
                    if f.get("issue")
                ]
                if valid_fixes:
                    fixes = valid_fixes
            if isinstance(parsed.get("band8_sample"), str) and len(parsed["band8_sample"].split()) >= 35:
                band8_sample = parsed["band8_sample"].strip()
        except Exception:
            # Deterministic coach rewrite already prepared cleanly above
            pass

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
        "criteria": {
            "fluency_and_coherence": {
                "scored": True,
                "band": fc_band,
                "range_label": format_band_range(fc_band, 0.5)[2],
                "evidence": quotes[:2],
                "note": f"Detected {marker_hits} discourse connectors across {len(sentences)} turns/sentences.",
            },
            "lexical_resource": {
                "scored": True,
                "band": lr_band,
                "range_label": format_band_range(lr_band, 0.5)[2],
                "evidence": quotes[:1],
                "note": f"Lexical variety ratio {unique_ratio:.2f} (avg word length {avg_word_len:.1f} chars).",
            },
            "grammatical_range_and_accuracy": {
                "scored": True,
                "band": gr_band,
                "range_label": format_band_range(gr_band, 0.5)[2],
                "evidence": quotes[-1:] if quotes else [],
                "note": f"Average clause/sentence span {avg_sentence_len:.1f} words ({subordinators} complex subordinators).",
            },
            "pronunciation": {
                "scored": False,
                "band": None,
                "range_label": "Not scored",
                "evidence": [],
                "note": "Pronunciation not scored — excluded until a pronunciation scoring provider is connected.",
            },
        },
        "fixes": fixes,
        "band8_sample": band8_sample,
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
