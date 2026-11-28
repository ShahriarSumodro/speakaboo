"""
Speakaboo "Book" Engine:
1. Full 7-step Lessons for every IELTS skill & question type
   (lesson, strategy, worked_example, weak_vs_strong, guided_practice, timed_test, review).
2. Error-linked Grammar Path generated from the learner's own real `mistake_logs`.
3. 5-Word Vocabulary Loop (meaning, collocations, bilingual story, quiz, speaking/writing reuse check, SRS).
4. 6-step Pronunciation Ladder (hear difference -> word -> phrase -> stress -> sentence -> talk).
"""

import re
from typing import Any, Optional

from backend.models.user import MistakeLog


# ---------------------------------------------------------------------------
# 1. Book Lessons across all 4 Skills & Official Question Types
# ---------------------------------------------------------------------------
BOOK_LESSONS: list[dict[str, Any]] = [
    {
        "id": "book_read_tfng",
        "skill": "reading",
        "question_type": "True / False / Not Given & Yes / No / Not Given",
        "title": "Distinguishing FALSE vs. NOT GIVEN Without Guessing",
        "bangla_summary": "তথ্য সরাসরি বিপরীত হলে FALSE/NO, আর প্যাসেজে অনুপস্থিত থাকলে NOT GIVEN বাছাই করার কৌশল।",
        "review_status": "ai_checked",
        "lesson": (
            "TRUE means the passage explicitly agrees with every claim in the statement. "
            "FALSE (or NO for writer opinion) means a proving sentence directly contradicts the statement. "
            "NOT GIVEN means the passage lacks enough evidence to confirm or contradict the exact comparison or claim."
        ),
        "strategy": [
            "Underline qualifying words first: 'all', 'only', 'cheaper', 'before 2015'.",
            "Locate keywords in order through the passage.",
            "Write down the opposite of the statement — if the passage matches that opposite, choose FALSE/NO; if nothing addresses the detail, choose NOT GIVEN.",
        ],
        "worked_example": {
            "passage_snippet": "Municipal buses run every ten minutes on weekdays, though Sunday schedules start an hour later at 7:00 AM.",
            "statement": "Sunday buses follow the exact same timetable as weekday services.",
            "answer": "FALSE",
            "explanation": "Weekday and Sunday timetables differ because Sunday starts an hour later.",
        },
        "weak_vs_strong": {
            "weak": "Answering NOT GIVEN whenever words look paraphrased, or choosing FALSE simply because a word looks unfamiliar.",
            "strong": "Checking whether the passage states the direct opposite (FALSE) vs. stays silent on that exact comparison (NOT GIVEN).",
            "why_better": "Prevents falling into common Band 6 synonym traps.",
        },
        "guided_practice": {
            "passage": "Solar lanterns cut kerosene smoke in 80% of surveyed riverside homes, yet school attendance stayed unchanged.",
            "question": "Solar lanterns doubled secondary school attendance across the river district.",
            "options": ["TRUE", "FALSE", "NOT GIVEN"],
            "answer": "FALSE",
            "hint": "Look closely at the word 'unchanged' vs. 'doubled'.",
            "explanation": "Attendance 'stayed unchanged', directly contradicting 'doubled'.",
        },
        "timed_test": {
            "time_limit_seconds": 90,
            "questions": [
                {
                    "id": "tf_1",
                    "prompt": "Passage: 'Entry passes cost 100 Taka for residents; weekend music concerts inside require separate wristbands.' Statement: Residents enter weekend concerts free with an ordinary entry pass.",
                    "options": ["TRUE", "FALSE", "NOT GIVEN"],
                    "answer": "FALSE",
                    "explanation": "Concerts require separate wristbands, so ordinary entry passes do not cover them.",
                },
                {
                    "id": "tf_2",
                    "prompt": "Passage: 'Entry passes cost 100 Taka for residents.' Statement: Over half of residents buy annual family memberships instead.",
                    "options": ["TRUE", "FALSE", "NOT GIVEN"],
                    "answer": "NOT GIVEN",
                    "explanation": "Annual family memberships are never mentioned.",
                },
            ],
        },
        "review_checklist": [
            "Did I check quantifier traps ('all', 'more', 'never')?",
            "Can I underline one proving sentence for every FALSE answer?",
        ],
    },
    {
        "id": "book_read_headings_matching",
        "skill": "reading",
        "question_type": "Matching Headings, Information, Features & Sentence Endings",
        "title": "Finding Main Purpose vs. Specific Details Quickly",
        "bangla_summary": "প্যারাগ্রাফের মূল ভাব (Heading) এবং নির্দিষ্ট তথ্য বা ব্যক্তির বৈশিষ্ট্য দ্রুত মেলানোর পদ্ধতি।",
        "review_status": "ai_checked",
        "lesson": (
            "Matching Headings tests the overall paragraph purpose — read first and last sentences plus contrast transitions ('However', 'Yet'). "
            "Matching Information & Features asks where one specific detail, number, or researcher opinion sits. "
            "Matching Sentence Endings must match BOTH grammar and meaning."
        ),
        "strategy": [
            "Skim a paragraph in 30 seconds and summarize its point in 4 words before looking at headings.",
            "Cross out used headings as you go, and watch out for vivid words in headings that only match one minor detail inside a paragraph.",
        ],
        "worked_example": {
            "passage_snippet": "Paragraph B: Although concrete seawalls hold high waves back initially, rising repair bills each cyclone prompted engineers to test living mangrove belts along outer mudflats.",
            "statement": "Choose best heading for Paragraph B:",
            "answer": "Why escalating upkeep pushed a shift toward natural barriers",
            "explanation": "Rising seawall repair bills drove the shift to mangrove belts.",
        },
        "weak_vs_strong": {
            "weak": "Picking a heading just because it shares one eye-catching noun ('cyclone' or 'mudflats').",
            "strong": "Confirming the heading covers the paragraph's controlling verb and overall direction.",
            "why_better": "Avoids distractor headings copied from a single minor clause.",
        },
        "guided_practice": {
            "passage": "Dr. Alam doubted glass recycling would pay back truck fuel until crushed bottle sand replaced expensive imported river quartz in tile factories.",
            "question": "What flipped the economics of glass recycling?",
            "options": [
                "Factory bottle sand replaced imported quartz",
                "Fuel prices dropped to zero",
                "Export bans raised jar costs",
            ],
            "answer": "Factory bottle sand replaced imported quartz",
            "hint": "Look after the contrast marker 'until'.",
            "explanation": "Crushed bottle sand replaced expensive imported quartz.",
        },
        "timed_test": {
            "time_limit_seconds": 90,
            "questions": [
                {
                    "id": "mh_1",
                    "prompt": "Complete sentence grammatically & logically: 'Urban bike lanes fail to lift ridership unless...'",
                    "options": [
                        "painted strips remain shielded by physical curbs",
                        "bicycle bells cost extra",
                        "buses park permanently inside bike lanes",
                    ],
                    "answer": "painted strips remain shielded by physical curbs",
                    "explanation": "Logical and grammatical completion.",
                },
            ],
        },
        "review_checklist": [
            "Did my selected heading summarize the whole paragraph rather than one example?",
            "Did every sentence ending match both tense/number grammar and passage logic?",
        ],
    },
    {
        "id": "book_listen_distractors",
        "skill": "listening",
        "question_type": "All Completion Types, Map Labelling, MCQ & Matching",
        "title": "Spotting Self-Corrections, Number Traps & Map Anchors",
        "bangla_summary": "স্পিকারের 'Wait, actually...' ধরনের সংশোধন ও ম্যাপের দিকনির্দেশ (left, opposite, beside) ধরার কৌশল।",
        "review_status": "ai_checked",
        "lesson": (
            "IELTS Listening speakers frequently state an option first, then correct themselves using 'Oh wait', 'Actually', or 'Normally X, but this Friday Y'. "
            "In Completion questions, strictly count NO MORE THAN TWO WORDS AND/OR A NUMBER. In Map Labelling, keep your finger anchored on the named entrance."
        ),
        "strategy": [
            "Predict the exact part of speech needed in blanks (noun, price, time, day).",
            "Never switch off after the first answer — wait 3 seconds in case the speaker revises a date, number, or fee.",
        ],
        "worked_example": {
            "passage_snippet": "Clerk: Room 204 holds twenty seats — sorry, they moved the seminar across to Lab 312 because of projector maintenance.",
            "statement": "Where will the seminar take place?",
            "answer": "Lab 312",
            "explanation": "Room 204 was replaced by Lab 312.",
        },
        "weak_vs_strong": {
            "weak": "Writing 'Room 204' immediately and missing 'sorry, they moved...'",
            "strong": "Jotting a tiny arrow when speakers self-correct and copying the final confirmed detail.",
            "why_better": "Protects Part 1 and Part 3 scores from classic distractor switches.",
        },
        "guided_practice": {
            "passage": "Agent: Standard fee is 900 Taka, though early morning pass holders pay 650 Taka.",
            "question": "How much does an early morning pass holder pay (in Taka)?",
            "options": ["900", "650", "250"],
            "answer": "650",
            "hint": "Check the specific condition 'early morning pass holder'.",
            "explanation": "Early morning pass holders pay 650 Taka.",
        },
        "timed_test": {
            "time_limit_seconds": 60,
            "questions": [
                {
                    "id": "ld_1",
                    "prompt": "Transcript: 'Turn right at the Fountain; directly opposite the Cafe sits Bicycle Shed B.' Map label opposite the Cafe:",
                    "options": ["Fountain", "Bicycle Shed B", "Main Gate"],
                    "answer": "Bicycle Shed B",
                    "explanation": "'Directly opposite the Cafe sits Bicycle Shed B.'",
                },
            ],
        },
        "review_checklist": [
            "Did every gap-fill obey the exact word & number limit?",
            "Did I wait through self-correction phrases before locking my answer?",
        ],
    },
    {
        "id": "book_writing_structure",
        "skill": "writing",
        "question_type": "Academic Task 1, General Letters & Task 2 Essays",
        "title": "Band 8 Paragraph Blueprints & Task 2 Double-Weighting",
        "bangla_summary": "টাস্ক ১-এর স্পষ্ট Overview ও টাস্ক ২-এর শক্তিশালী প্যারাগ্রাফ কাঠামো (টাস্ক ২-এর নম্বর দ্বিগুণ)।",
        "review_status": "ai_checked",
        "lesson": (
            "Task 2 essays count twice as much as Task 1. An Academic Task 1 report needs a clear Overview paragraph summarizing overall trends/differences without copying every tiny digit; "
            "a General Letter must hit every bullet cleanly in the right tone; and every Task 2 body paragraph needs Topic Sentence -> Reason -> Concrete Example -> Mini-link."
        ),
        "strategy": [
            "Spend 3 minutes outlining before typing a word; protect 40 minutes for Task 2 (250+ words) and 20 minutes for Task 1 (150+ words).",
            "Write a clear 2-sentence Overview immediately after paraphrasing the Task 1 prompt.",
        ],
        "worked_example": {
            "passage_snippet": "Chart data: Solar share grew from 5% to 62% in Cox's South, while Khulna climbed steadily from 12% to 38%.",
            "statement": "Strong Band 8 Overview sentence:",
            "answer": "Overall, renewable power expanded across all towns, with Cox's South surging fastest to overtake every neighbor.",
            "explanation": "Synthesizes big-picture trend and ranking change without number spam.",
        },
        "weak_vs_strong": {
            "weak": "Listing 'In 2010 it was 5%, in 2015 it was 19%...' with zero Overview or comparison words.",
            "strong": "Giving a big-picture Overview plus selective comparisons ('surpassed', 'nearly twelvefold higher', 'comparatively modest').",
            "why_better": "Task Achievement Band 8 requires clear overviews and selective key comparisons.",
        },
        "guided_practice": {
            "passage": "General Letter prompt to a landlord: request a kitchen pipe fix gently but clearly.",
            "question": "Which closing suits a polite semi-formal letter to a landlord you know?",
            "options": ["Yours sincerely,", "Hey buddy, cheers!", "To whom it may concern,"],
            "answer": "Yours sincerely,",
            "hint": "Semi-formal letters addressed by name close with 'Yours sincerely,' or 'Best regards,'.",
            "explanation": "'Yours sincerely,' fits a polite landlord letter.",
        },
        "timed_test": {
            "time_limit_seconds": 90,
            "questions": [
                {
                    "id": "wr_1",
                    "prompt": "Which sentence shows strong Band 8 Task 2 cohesion & complex grammar?",
                    "options": [
                        "Traffic is very bad. People are late. Buses help.",
                        "Although expanding inner-city roads temporarily eases bottlenecks, reliable rapid transit reduces private car dependency far more sustainably.",
                        "I totally think buses are very good things for people.",
                    ],
                    "answer": "Although expanding inner-city roads temporarily eases bottlenecks, reliable rapid transit reduces private car dependency far more sustainably.",
                    "explanation": "Uses concession ('Although...'), academic collocations, and precise comparison.",
                },
            ],
        },
        "review_checklist": [
            "Did I meet 150 words (Task 1) and 250 words (Task 2)?",
            "Does every Task 1 include a clear Overview and every Task 2 state a consistent position?",
        ],
    },
    {
        "id": "book_speaking_fluency",
        "skill": "speaking",
        "question_type": "Part 1 (Direct+Reason), Part 2 Cue Cards & Part 3 Analysis",
        "title": "Extending Answers Naturally Without Memorized Scripts",
        "bangla_summary": "মুখস্থ উত্তর ছাড়াই স্বাভাবিক সংযোগ শব্দ ও ব্যক্তিগত উদাহরণ দিয়ে পার্ট ১–৩ উত্তর দীর্ঘ করার কৌশল।",
        "review_status": "ai_checked",
        "lesson": (
            "Examiners immediately spot memorized scripts, which lowers Coherence & Pronunciation scores. "
            "Use the 3-step natural frame instead: (1) Direct answer, (2) Reason or past contrast, (3) Brief real detail. "
            "During Part 2's 1-minute prep, jot 6–8 noun/verb triggers across the bullets — never full sentences."
        ),
        "strategy": [
            "In Part 1, aim for 3–4 natural sentences per question.",
            "In Part 3, step away from 'I/me' and compare 'younger graduates vs. older workers' or 'short-term vs. long-term impact'.",
        ],
        "worked_example": {
            "passage_snippet": "Part 1 Question: Do you prefer mornings or evenings for studying?",
            "statement": "Compare Weak vs Band 8 natural response:",
            "answer": "Definitely early mornings, mainly because the neighborhood stays quiet before 8 AM, so I absorb reading passages twice as quickly compared with late evenings.",
            "explanation": "Direct answer + clear reason + natural comparison.",
        },
        "weak_vs_strong": {
            "weak": "'Morning. Yes, morning is good.' (stops after 5 words).",
            "strong": "'Honestly, mornings work far better for me, partly because street traffic is quiet then and I stay much sharper before noon.'",
            "why_better": "Shows natural discourse flow, subordinating clause ('because'), and clear vocabulary.",
        },
        "guided_practice": {
            "passage": "Part 3 Question: Why do cities struggle to protect green parks?",
            "question": "Which opener sounds best for IELTS Part 3?",
            "options": [
                "My favorite park is near my aunt's house.",
                "One key tension is rising land prices, which pressure councils to favor apartments over shared greenery.",
                "Yes, green parks are very green and nice.",
            ],
            "answer": "One key tension is rising land prices, which pressure councils to favor apartments over shared greenery.",
            "hint": "Part 3 rewards abstract societal causes rather than personal preferences.",
            "explanation": "Addresses broader urban policy & trade-offs.",
        },
        "timed_test": {
            "time_limit_seconds": 60,
            "questions": [
                {
                    "id": "sp_1",
                    "prompt": "In IELTS Part 2, how should you use the 1-minute preparation notepad?",
                    "options": [
                        "Write out full word-for-word paragraphs",
                        "Jot brief trigger keywords covering all card prompts + one short past detail",
                        "Leave the card blank and stare at the clock",
                    ],
                    "answer": "Jot brief trigger keywords covering all card prompts + one short past detail",
                    "explanation": "Keywords keep delivery natural and avoid reading robotic sentences.",
                },
            ],
        },
        "review_checklist": [
            "Did I speak smoothly without long silent pauses hunting for memorized phrases?",
            "In Part 3, did I discuss broader groups and causes rather than only myself?",
        ],
    },
]


# ---------------------------------------------------------------------------
# 2. Grammar Path Linked to Learner's Own Logged Mistakes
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
# 3. Five-Word Vocabulary Loop (Meaning, Collocations, Bilingual Story, Quiz, Reuse)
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
# 4. Six-Step Pronunciation Ladder (Hear Difference -> Word -> Phrase -> Stress -> Sentence -> Talk)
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


def get_book_catalog(
    skill: Optional[str] = None,
    bangla_help_enabled: bool = True,
) -> dict[str, Any]:
    """Return structured Book lessons across all skills, Vocab Loops, and 6-step Pronunciation Ladder."""
    lessons = [
        {
            **l,
            "bangla_summary": l["bangla_summary"] if bangla_help_enabled else "",
        }
        for l in BOOK_LESSONS
        if not skill or l["skill"] == skill.strip().lower()
    ]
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
        "lessons": lessons,
        "vocab_loops": loops,
        "pronunciation_ladder": ladder,
    }
