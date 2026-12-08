"""
Vocabulary & grammar drills (the Practice tab). Lessons live in the IELTS journey (`content/courses/ielts_journey_v1`).
1. Error-linked Grammar Path generated from the learner's own real `mistake_logs`.
2. 5-Word Vocabulary Loop (meaning, collocations, bilingual story, quiz, speaking/writing reuse check, SRS).
3. 6-step Pronunciation Ladder (hear difference -> word -> phrase -> stress -> sentence -> talk).
"""

import re
from typing import Any

from backend.models.user import MistakeLog


# ---------------------------------------------------------------------------
# 1. Grammar Path Linked to Learner's Own Logged Mistakes
# ---------------------------------------------------------------------------
_GRAMMAR_GUIDES: dict[str, dict[str, str]] = {
    "tense_agreement": {
        "title": "Past Narrative & Present Consistency",
        "rule": "Keep Part 2 storytelling consistently in simple past/past continuous when describing past events; use present simple for current habits.",
        "bangla_rule": "অতীতের ঘটনা বলার সময় সব ক্রিয়া Past Tense-এ রাখুন, আর বর্তমান অভ্যাস বোঝাতে Present Tense ব্যবহার করুন।",
        "fix_example": "Incorrect: 'Yesterday I go to the library and see my mentor.' -> Correct: 'Yesterday I went to the library and saw my mentor.'",
    },
    "article_usage": {
        "title": "Precision with Articles (a / an / the / zero article)",
        "rule": "Use 'the' when specifying a unique noun or chart category already introduced; drop articles before uncountable general concepts like 'traffic' or 'education'.",
        "bangla_rule": "অনির্দিষ্ট একবচন গণনাযোগ্য শব্দের আগে a/an, নির্দিষ্ট কিছুতে the, আর সাধারণ অবস্তুবাচক ধারণায় কোনো article নয়।",
        "fix_example": "Incorrect: 'The education improves the society.' -> Correct: 'Education improves society, especially through the local library.'",
    },
    "preposition": {
        "title": "Natural IELTS Preposition Collocations",
        "rule": "Pair key IELTS verbs/nouns with accurate prepositions: 'depend ON', 'focus ON', 'impact ON', 'at 6:45 AM', 'in 2025', 'on weekdays'.",
        "bangla_rule": "ক্রিয়া ও সময়ের সাথে সঠিক preposition ব্যবহার করুন (যেমন focus on, in 2025, on Monday)।",
        "fix_example": "Incorrect: 'We discussed about this problem on 2024.' -> Correct: 'We discussed this problem in 2024.'",
    },
    "complex_clauses": {
        "title": "Subordinating & Relative Clauses for Band 7–8+ Grammar",
        "rule": "Avoid stringing short sentences with 'and... and...'. Link ideas using 'although', 'whereas', 'which', and non-defining relative clauses.",
        "bangla_rule": "ছোট বাক্য বারবার 'and' দিয়ে না জুড়ে although, whereas, which ব্যবহার করে জটিল বাক্য তৈরি করুন।",
        "fix_example": "Weak: 'Rents rose. Families moved far.' -> Band 8: 'As central rents surged, working families relocated to outer suburbs.'",
    },
    "subject_verb_agreement": {
        "title": "Subject-Verb Agreement with Long Noun Phrases",
        "rule": "Match the verb to the head noun before prepositional phrases: 'The percentage of renewable rooftops HAS risen' (not 'have').",
        "bangla_rule": "'of'-এর আগের মূল Subject অনুযায়ী একবচন বা বহুবচন verb বসান।",
        "fix_example": "Incorrect: 'One of the biggest causes are traffic.' -> Correct: 'One of the biggest causes is traffic congestion.'",
    },
}


def build_user_grammar_path(mistakes: list[MistakeLog], bangla_help_enabled: bool = True) -> dict[str, Any]:
    """Generate personalized grammar modules directly from the user's logged mistake history."""
    if not mistakes:
        # Honest empty personalization: clearly states no user mistakes logged yet, shows starter foundation
        defaults = [_GRAMMAR_GUIDES["complex_clauses"], _GRAMMAR_GUIDES["article_usage"], _GRAMMAR_GUIDES["tense_agreement"]]
        return {
            "personalized": False,
            "note": "No personal speaking/writing errors logged yet. Complete a practice turn to personalize this path.",
            "modules": [
                {
                    "category": key,
                    "title": item["title"],
                    "rule": item["rule"],
                    "bangla_rule": item["bangla_rule"] if bangla_help_enabled else "",
                    "fix_example": item["fix_example"],
                    "your_recent_slips": [],
                    "occurrences": 0,
                }
                for key, item in zip(["complex_clauses", "article_usage", "tense_agreement"], defaults)
            ],
        }

    grouped: dict[str, list[MistakeLog]] = {}
    for m in mistakes:
        cat = (m.category or "complex_clauses").strip().lower().replace(" ", "_")
        grouped.setdefault(cat, []).append(m)

    modules = []
    for cat, logs in sorted(grouped.items(), key=lambda kv: sum(l.count for l in kv[1]), reverse=True):
        guide = _GRAMMAR_GUIDES.get(cat)
        if not guide:
            # Match substrings cleanly
            for g_key, g_val in _GRAMMAR_GUIDES.items():
                if g_key.split("_")[0] in cat or "tense" in cat or "verb" in cat or "grammar" in cat:
                    guide = g_val
                    break
        if not guide:
            guide = {
                "title": f"Precision Drill: {cat.replace('_', ' ').title()}",
                "rule": "Review your recurring phrasing pattern and compare your original sentence against the corrected form aloud.",
                "bangla_rule": "আপনার নিজের আগের ভুল বাক্যটি সঠিক বাক্যের সাথে মিলিয়ে উচ্চারণ করে অনুশীলন করুন।",
                "fix_example": f"'{logs[0].original}' -> '{logs[0].better}'",
            }
        total_occ = sum(l.count for l in logs)
        modules.append({
            "category": cat,
            "title": guide["title"],
            "rule": guide["rule"],
            "bangla_rule": guide["bangla_rule"] if bangla_help_enabled else "",
            "fix_example": guide["fix_example"],
            "occurrences": total_occ,
            "your_recent_slips": [
                {"original": l.original, "better": l.better, "count": l.count}
                for l in logs[:3]
            ],
        })

    return {
        "personalized": True,
        "note": f"Built directly from {len(mistakes)} logged personal error pattern(s).",
        "modules": modules,
    }


# ---------------------------------------------------------------------------
# 2. Five-Word Vocabulary Loop (Meaning, Collocations, Bilingual Story, Quiz, Reuse)
# ---------------------------------------------------------------------------
VOCAB_LOOPS: list[dict[str, Any]] = [
    {
        "id": "vloop_urban_resilience",
        "title": "Set 1: Resilient Cities & Daily Habits",
        "bangla_title": "সেট ১: টেকসই শহর ও দৈনন্দিন অভ্যাস",
        "words": [
            {
                "word": "mitigate",
                "phonetic": "/ˈmɪt.ɪ.ɡeɪt/",
                "meaning_en": "to make something harmful or unpleasant less severe",
                "meaning_bn": "তীব্রতা বা ক্ষতি কমানো",
                "collocations": ["mitigate flood risk", "mitigate traffic stress"],
                "example": "Shaded bus shelters help mitigate extreme midday heat.",
            },
            {
                "word": "tangible",
                "phonetic": "/ˈtæn.dʒə.bəl/",
                "meaning_en": "clear, real, and noticeable in practice",
                "meaning_bn": "বাস্তবসম্মত ও স্পষ্টভাবে অনুভূত",
                "collocations": ["tangible progress", "tangible savings"],
                "example": "Ten daily minutes of timed speaking delivered tangible progress.",
            },
            {
                "word": "feasible",
                "phonetic": "/ˈfiː.zə.bəl/",
                "meaning_en": "practical and possible to achieve smoothly",
                "meaning_bn": "বাস্তবায়নযোগ্য ও যুক্তিসংগত",
                "collocations": ["economically feasible", "a feasible timetable"],
                "example": "Staggered office hours offer a feasible way to ease congestion.",
            },
            {
                "word": "deteriorate",
                "phonetic": "/dɪˈtɪə.ri.ə.reɪt/",
                "meaning_en": "to become steadily worse in condition or quality",
                "meaning_bn": "অবস্থা আরও খারাপ হওয়া",
                "collocations": ["deteriorate rapidly", "air quality deteriorates"],
                "example": "Without drainage maintenance, road surfaces deteriorate within two monsoons.",
            },
            {
                "word": "pragmatic",
                "phonetic": "/præɡˈmæt.ɪk/",
                "meaning_en": "focused on practical results rather than abstract theory",
                "meaning_bn": "বাস্তববাদী ও কার্যকর",
                "collocations": ["a pragmatic compromise", "take a pragmatic view"],
                "example": "Extending lab hours on Saturday proved a pragmatic compromise.",
            },
        ],
        "story_en": (
            "During heavy summer rains, unpaved side roads used to deteriorate within weeks. "
            "Instead of chasing costly flyovers, council engineers chose a pragmatic compromise: "
            "widening leafy drainage strips seemed economically feasible and quickly brought tangible relief. "
            "Neighborhoods immediately saw how simple stone channels could mitigate standing street water."
        ),
        "story_bn": (
            "গ্রীষ্মের ভারী বর্ষায় কাঁচা পাশের রাস্তাগুলো কয়েক সপ্তাহের মধ্যেই নষ্ট (deteriorate) হয়ে যেত। "
            "ব্যয়বহুল ফ্লাইওভারের বদলে প্রকৌশলীরা একটি বাস্তববাদী (pragmatic) সমাধান বেছে নিলেন: "
            "গাছপালাসমৃদ্ধ নালা প্রশস্ত করা অর্থনৈতিকভাবে বাস্তবায়নযোগ্য (feasible) মনে হলো এবং দ্রুত দৃশ্যমান (tangible) স্বস্তি আনল। "
            "পাড়ার মানুষ দেখল সাধারণ পাথরের নালা কীভাবে জলাবদ্ধতা কমাতে (mitigate) পারে।"
        ),
        "quiz": [
            {
                "id": "vq1",
                "prompt": "Which word means 'practical and possible to carry out cleanly'?",
                "options": ["feasible", "deteriorate", "tangible"],
                "answer": "feasible",
            },
            {
                "id": "vq2",
                "prompt": "Complete: 'Tree shade helps ________ intense urban afternoon heat.'",
                "options": ["mitigate", "deteriorate", "pragmatic"],
                "answer": "mitigate",
            },
            {
                "id": "vq3",
                "prompt": "If road surfaces worsen every rainy season without upkeep, they ________.",
                "options": ["deteriorate", "feasible", "mitigate"],
                "answer": "deteriorate",
            },
        ],
        "reuse_prompt": "Write or speak 2–3 connected sentences about a challenge in your city or study routine reusing at least 2 of these words: mitigate, tangible, feasible, deteriorate, pragmatic.",
    },
    {
        "id": "vloop_learning_growth",
        "title": "Set 2: Study Habits & Analytical Reasoning",
        "bangla_title": "সেট ২: পড়াশোনার অভ্যাস ও বিশ্লেষণাত্মক চিন্তা",
        "words": [
            {
                "word": "consistent",
                "phonetic": "/kənˈsɪs.tənt/",
                "meaning_en": "acting or improving steadily in the same way over time",
                "meaning_bn": "ধারাবাহিক ও নিয়মিত",
                "collocations": ["consistent daily habit", "consistent accuracy"],
                "example": "Consistent 25-minute reading practice outperforms weekend cramming.",
            },
            {
                "word": "disparity",
                "phonetic": "/dɪˈspær.ə.ti/",
                "meaning_en": "a noticeable unfair difference between two groups",
                "meaning_bn": "স্পষ্ট বৈষম্য বা পার্থক্য",
                "collocations": ["narrow the disparity", "wage disparity"],
                "example": "Free village libraries help narrow the digital disparity.",
            },
            {
                "word": "scarcity",
                "phonetic": "/ˈskeə.sə.ti/",
                "meaning_en": "shortage or limited availability of a resource",
                "meaning_bn": "স্বল্পতা বা ঘাটতি",
                "collocations": ["land scarcity", "water scarcity"],
                "example": "Inner-city land scarcity forces planners to favor mid-rise buildings.",
            },
            {
                "word": "incentive",
                "phonetic": "/ɪnˈsen.tɪv/",
                "meaning_en": "something motivating a person or organization to act",
                "meaning_bn": "উৎসাহ বা প্রণোদনা",
                "collocations": ["financial incentive", "create an incentive"],
                "example": "Printing credits provide a strong incentive for library volunteers.",
            },
            {
                "word": "overlook",
                "phonetic": "/ˌəʊ.vəˈlʊk/",
                "meaning_en": "to fail to notice an important detail or fact",
                "meaning_bn": "গুরুত্বপূর্ণ কোনো দিক এড়িয়ে যাওয়া বা খেয়াল না করা",
                "collocations": ["easily overlooked", "overlook a key detail"],
                "example": "Students often overlook plural endings during timed checks.",
            },
        ],
        "story_en": (
            "Learners frequently overlook the value of quiet community centers in small towns. "
            "Where book scarcity creates a glaring educational disparity, solar reading kiosks offer "
            "a powerful incentive to build consistent study habits after school hours."
        ),
        "story_bn": (
            "শিক্ষার্থীরা অনেক সময় ছোট শহরের পাঠাগারের গুরুত্ব খেয়াল করে না (overlook)। "
            "যেখানে বইয়ের ঘাটতি (scarcity) একটি স্পষ্ট বৈষম্য (disparity) তৈরি করে, সেখানে সোলার রিডিং ডেস্ক "
            "স্কুলের পর নিয়মিত (consistent) পড়াশোনার অভ্যাস গড়তে দারুণ উৎসাহ (incentive) জোগায়।"
        ),
        "quiz": [
            {
                "id": "vq4",
                "prompt": "If candidates accidentally ignore qualifying words like 'only', they ________ key evidence.",
                "options": ["overlook", "incentive", "scarcity"],
                "answer": "overlook",
            },
            {
                "id": "vq5",
                "prompt": "Which noun means 'unfair difference between groups'?",
                "options": ["disparity", "consistent", "incentive"],
                "answer": "disparity",
            },
        ],
        "reuse_prompt": "Write or speak 2 sentences about education reusing at least 2 words from: consistent, disparity, scarcity, incentive, overlook.",
    },
]


def verify_vocab_reuse(loop_id: str, text: str) -> dict[str, Any]:
    """Check whether the learner reused target vocabulary in genuine contextual sentences."""
    loop = next((v for v in VOCAB_LOOPS if v["id"] == loop_id), VOCAB_LOOPS[0])
    target_words = [w["word"].lower() for w in loop["words"]]
    clean = text.strip()
    tokens = re.findall(r"\b[a-zA-Z']+\b", clean.lower())

    # Guard against stuffing bare word lists without sentence context
    sentences = [s.strip() for s in re.split(r"[.!?]+", clean) if len(s.split()) >= 5]
    matched = [w for w in target_words if w in tokens]

    if len(tokens) < 10 or not sentences:
        return {
            "passed": False,
            "reused_words": matched,
            "feedback": "Write at least one full grammatical sentence (10+ words) reusing 2 or more target words naturally.",
        }

    if len(matched) < 2:
        return {
            "passed": False,
            "reused_words": matched,
            "feedback": f"Found {len(matched)} target word(s). Try weaving at least 2 words naturally into your sentences.",
        }

    return {
        "passed": True,
        "reused_words": matched,
        "feedback": f"Great active reuse! You used {', '.join(matched)} in natural context — added to your Leitner SRS deck.",
    }


# ---------------------------------------------------------------------------
# 3. Six-Step Pronunciation Ladder (Hear Difference -> Word -> Phrase -> Stress -> Sentence -> Talk)
# ---------------------------------------------------------------------------
PRONUNCIATION_LADDER: list[dict[str, Any]] = [
    {
        "step_number": 1,
        "stage_key": "hear_difference",
        "title": "1. Hear the Difference (Minimal Pairs)",
        "bangla_tip": "দুটো কাছাকাছি ধ্বনির পার্থক্য স্পষ্টভাবে শুনুন ও বলুন (যেমন /v/ vs /w/ বা দীর্ঘ /iː/ vs ছোট /ɪ/)।",
        "practice_items": [
            {"pair": "vest / west", "cue": "Upper teeth touch lower lip lightly for 'vest'; round lips with zero teeth touch for 'west'."},
            {"pair": "live / leave", "cue": "Keep 'live' short and relaxed (/ɪ/); stretch 'leave' slightly longer (/iː/)."},
            {"pair": "thin / tin", "cue": "Let air pass gently between tongue tip and upper teeth for 'th' (/θ/)."},
        ],
    },
    {
        "step_number": 2,
        "stage_key": "word",
        "title": "2. Target Words & Syllable Stress",
        "bangla_tip": "কোন সিলেবলে জোর (বড় অক্ষরে চিহ্নিত) পড়ে তা খেয়াল করে শব্দ বলুন।",
        "practice_items": [
            {"word": "en-VI-ron-ment", "cue": "Stress second syllable sharply; keep final '-ment' light."},
            {"word": "eco-NOM-ic", "cue": "Stress lands on the syllable right before '-ic'."},
            {"word": "de-TER-i-o-rate", "cue": "Main beat on 'TER'."},
        ],
    },
    {
        "step_number": 3,
        "stage_key": "phrase",
        "title": "3. Connected Word Phrases (Linking)",
        "bangla_tip": "দুটো শব্দের মাঝে ভেঙে না গিয়ে একসাথে মসৃণভাবে উচ্চারণ করুন।",
        "practice_items": [
            {"phrase": "an_important_example", "cue": "Link 'n' smoothly onto 'important' and 't' gently onto 'example'."},
            {"phrase": "cut_down_on", "cue": "Blend 'cut' + 'down' without inserting an extra vowel."},
        ],
    },
    {
        "step_number": 4,
        "stage_key": "stress",
        "title": "4. Contrast & Focus Stress",
        "bangla_tip": "গুরুত্বপূর্ণ তুলনা বা মূল তথ্যে স্বর উঁচু ও স্পষ্ট রাখুন।",
        "practice_items": [
            {"sentence": "NOT every bus runs on SUNDAYS — only EXPRESS lines.", "cue": "Lift pitch slightly on 'NOT', 'SUNDAYS', and 'EXPRESS'."},
        ],
    },
    {
        "step_number": 5,
        "stage_key": "sentence",
        "title": "5. Full Rhythm Sentence Reading",
        "bangla_tip": "একটানা তাড়াহুড়ো না করে অর্থবোধক বিরতি (/) দিয়ে পুরো বাক্য বলুন।",
        "practice_items": [
            {"sentence": "Although construction dust lowers reflectance, / gentle washing in November / restores ninety-five percent of performance.", "cue": "Pause cleanly at '/' markers."},
        ],
    },
    {
        "step_number": 6,
        "stage_key": "talk",
        "title": "6. Connected 30-Second Mini-Talk",
        "bangla_tip": "আগের ধাপগুলোর স্ট্রেস ও লিংকিং ধরে রেখে ৩০ সেকেন্ড একটি প্রশ্নের উত্তর দিন।",
        "practice_items": [
            {"prompt": "Explain one environmental improvement your town needs, clearly stressing contrast words.", "cue": "Target words: mitigate, feasible, although."},
        ],
        "honest_note": "Note: Automated phoneme pronunciation scoring is not yet connected; self-listen using voice playback.",
    },
]


def get_book_catalog(bangla_help_enabled: bool = True) -> dict[str, Any]:
    """Return the 5-word Vocab Loops and the 6-step Pronunciation Ladder."""
    loops = [
        {
            **v,
            "bangla_title": v["bangla_title"] if bangla_help_enabled else "",
            "story_bn": v["story_bn"] if bangla_help_enabled else "",
            "words": [
                {
                    **w,
                    "meaning_bn": w["meaning_bn"] if bangla_help_enabled else "",
                }
                for w in v["words"]
            ],
        }
        for v in VOCAB_LOOPS
    ]
    ladder = [
        {
            **step,
            "bangla_tip": step["bangla_tip"] if bangla_help_enabled else "",
        }
        for step in PRONUNCIATION_LADDER
    ]
    return {
        "vocab_loops": loops,
        "pronunciation_ladder": ladder,
    }
