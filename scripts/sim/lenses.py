"""
What each learner pays attention to. A lens measures one thing from the real content, the real screens or the real API and reports a
finding if a learner who cares about it would be let down. Every lens states its evidence, so a finding can be checked and fixed.
"""

import json
import re
import statistics
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "app"
BACKEND = ROOT / "backend"


def _md_text(s: str) -> str:
    s = re.sub(r"[*_`#>|]", " ", s or "")
    return re.sub(r"\s+", " ", s).strip()


def _syllables(w: str) -> int:
    w = w.lower()
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and n > 1 and not w.endswith(("le", "ee")):
        n -= 1
    return max(1, n)


def fk_grade(text: str) -> float:
    """Flesch-Kincaid grade level (US school grade). A rough but standard measure of how hard English is to read."""
    sents = [s for s in re.split(r"[.!?]+\s", text) if len(s.split()) >= 3]
    ws = re.findall(r"[A-Za-z']+", text)
    if not sents or not ws:
        return 0.0
    return 0.39 * (len(ws) / len(sents)) + 11.8 * (sum(_syllables(w) for w in ws) / len(ws)) - 15.59


def _days(days: dict) -> list[dict]:
    return sorted(days.values(), key=lambda d: d["day"])


def _src(path: str) -> str:
    p = APP / path
    return p.read_text(encoding="utf-8") if p.exists() else ""


LEVEL_MAX_GRADE = {"A1": 4.0, "A2": 6.0, "B1": 8.5, "B2": 11.0, "C1": 14.0}


# ------------------------------------------------------------------ the lenses
def readability(L, days):
    """Is the lesson text easy enough for this level? (Beginners are lost by long sentences and long words.)"""
    cap = LEVEL_MAX_GRADE[L.p["level"]]
    rows = [(d["day"], fk_grade(_md_text(" ".join(b.get("body_md", "") for b in d["blocks"])))) for d in _days(days)]
    first = rows[:14]
    hard = [(day, round(g, 1)) for day, g in first if g > cap + 1.5]
    avg = statistics.mean(g for _, g in first)
    L.say(f"Readability of the first 14 days: average grade {avg:.1f}; this learner ({L.p['level']}) manages about grade {cap:.0f}.")
    if len(hard) >= 5:
        L.find("high" if L.p["level"] in ("A1", "A2") else "medium", "text_too_hard_for_level", "days 1-14",
               f"{len(hard)} of the first 14 classes are written above grade {cap + 1.5:.0f} (average {avg:.1f}); a {L.p['level']} learner cannot follow the explanations without Bangla. Hardest: {sorted(hard, key=lambda x: -x[1])[:4]}")


def taps_before_first_question(L, days):
    """How many screens does a learner click through before they do anything?"""
    taps = []
    for d in _days(days):
        plan = d.get("class_plan") or {}
        style = (d.get("explanations") or [{"blocks": d["blocks"]}])[0]
        pages = len(style.get("blocks", d["blocks"]))
        taps.append(1 + (1 if plan.get("warmup") else 0) + pages + (1 if plan.get("worked_example") else 0) + (1 if plan.get("guided") else 0) + (1 if plan.get("flashcards") else 0))
    med = statistics.median(taps)
    L.say(f"Screens to tap through before the first question: median {med:.0f} (max {max(taps)}).")
    skip = "Skip to practice" in _src("app/class/[topicId].tsx")  # a learner who does not want the lesson can go straight to the questions
    if L.p["patience"] in ("low", "very low") and med > 6 and not skip:
        L.find("high" if L.p["patience"] == "very low" else "medium", "too_many_taps_before_practice", "classes",
               f"A class makes the learner tap through {med:.0f} screens (up to {max(taps)}) before the first question; the first is a title page with nothing to do. Impatient learners leave before they practise anything")


def bangla_help(L, days):
    ds = _days(days)
    with_bn = sum(1 for d in ds if sum(1 for b in d["blocks"] if b.get("body_bn")) >= max(1, len(d["blocks"]) // 2))
    L.say(f"Bangla explanation on at least half the lesson pages in {with_bn} of {len(ds)} classes.")
    if with_bn < len(ds) * 0.8:
        L.find("high", "bangla_help_missing", "lessons", f"Only {with_bn} of {len(ds)} classes have Bangla for most of the lesson; a learner who relies on Bangla loses the thread in the others")


def tone(L, days):
    """Words that make someone who failed before feel small."""
    # Only wording that talks DOWN to the learner. "easy to understand", "easy marks", "careless errors" are normal teaching language.
    bad = re.compile(r"\b(obviously|anyone can|you should (already )?know|silly|basic mistake|common sense|(this|that|it|it's|that's) (is |was )?(so |very |really |too )?(easy|simple|obvious)\b(?! to| for| marks)|wrong!)", re.I)
    hits = Counter()
    ex = {}
    for d in _days(days):
        texts = [b.get("body_md", "") for b in d["blocks"]] + [v.get("explanation", "") for g in d["question_groups"] for v in g["variants"]]
        for t in texts:
            for m in bad.finditer(t):
                hits[m.group(0).lower()] += 1
                ex.setdefault(m.group(0).lower(), (d["day"], t[max(0, m.start() - 30): m.end() + 30].replace("\n", " ")))
    total = sum(hits.values())
    L.say(f"Discouraging or dismissive wording in lessons and explanations: {total} places {dict(hits.most_common(5))}.")
    if total >= 5:
        L.find("medium", "dismissive_wording", "lessons and explanations", f"{total} places tell the learner something is 'easy', 'simple' or 'obvious' ({dict(hits.most_common(4))}); someone who just got it wrong reads that as 'you are stupid'. e.g. day {list(ex.values())[0][0]}: ...{list(ex.values())[0][1]}...")


def duplicates(L, days):
    """The same question twice. A generic stem ("Which sentence is accurate?") over different data is not a duplicate, and key words coming back
    at a checkpoint with a fresh definition is deliberate revision, so the key is the whole question: stem, passage, options and answer."""
    seen = Counter()
    for d in _days(days):
        for g in d["question_groups"]:
            if d["kind"] in ("checkpoint", "mixed") or g["id"].startswith(("recall", "mock")):
                continue  # revision questions come back on purpose
            for v in g["variants"]:
                key = re.sub(r"\W+", " ", " ".join([v["stem"], v.get("passage") or "", " ".join(sorted(v.get("options") or [])), v["answer"]]).lower()).strip()
                seen[key] += 1
    dup = sum(1 for n in seen.values() if n > 1)
    cards = Counter()
    for d in _days(days):
        for c in (d.get("class_plan") or {}).get("flashcards") or []:
            cards[c["front"].strip().lower()] += 1
    L.say(f"Exact duplicate questions: {dup}. Key words that come back on later days (revision): {sum(1 for n in cards.values() if n > 1)}.")
    if dup > 5:
        L.find("medium", "repeated_questions", "questions", f"{dup} questions appear twice, word for word, with the same passage and options")

def curriculum(L, days):
    ds = _days(days)
    by_skill = Counter(d["skill"] for d in ds)
    buckets = [statistics.mean(fk_grade(_md_text(" ".join(b.get("body_md", "") for b in d["blocks"]))) for d in ds[i:i + 15]) for i in range(0, 90, 15)]
    thin = [(d["day"], len(d["question_groups"])) for d in ds if len(d["question_groups"]) < 6]
    L.say(f"Classes per skill: {dict(by_skill)}. Reading grade by 15-day block: {[round(b, 1) for b in buckets]}. Classes with fewer than 6 question groups: {len(thin)}.")
    if buckets[-1] < buckets[0] - 0.3:
        L.find("medium", "no_difficulty_ramp", "curriculum", f"The reading level of the lessons does not rise over the 90 days (first block grade {buckets[0]:.1f}, last {buckets[-1]:.1f}), so a learner finishing day 90 has not been stretched")
    if len(thin) > 25:
        L.find("medium", "classes_with_few_questions", "curriculum", f"{len(thin)} of 90 classes have fewer than 6 question groups (e.g. days {[d for d, _ in thin[:6]]}): one practice screen per skill is thin for a class advertised at 40 minutes")


def mock_reuse(L, days):
    """Mocks within ONE track. (Academic and General Training share Listening and Speaking in the real exam, so those are shared by design.)"""
    mocks = L.call("GET", "/api/exams/mocks").json()["full_mocks"]
    tracks: dict[str, list] = {}
    for m in mocks:
        tracks.setdefault(m.get("exam_type", "?"), []).append(m)
    report = {t: {k: len({m[k] for m in ms if m.get(k)}) for k in ("listening_test_id", "reading_test_id", "speaking_set_id")} | {"mocks": len(ms)} for t, ms in tracks.items()}
    L.say(f"Full mocks per track and how many different parts they use: {report}.")
    for t, r in report.items():
        if r["mocks"] < 6:
            L.find("medium", "few_mocks_per_track", f"mocks ({t})", f"Only {r['mocks']} full mocks for the {t} track. The course sends the learner to mocks in the last two weeks, and then there is nothing left to take")
        if min(r["listening_test_id"], r["reading_test_id"], r["speaking_set_id"]) < r["mocks"]:
            L.find("high", "mocks_reuse_the_same_parts", f"mocks ({t})", f"The {r['mocks']} {t} mocks reuse the same parts: {r}")

def payload(L, days):
    r = L.http.get(f"/api/course/ielts_journey_v1/topics/{sorted(days.values(), key=lambda d: d['day'])[10]['id']}", headers=L.h)
    kb = len(r.content) / 1024
    ra = L.http.post("/api/ielts-listening/part-audio", headers=L.h, json={"test_id": "listen_set_1", "part_number": 1, "mode": "learn"})
    mb = len(ra.content) / 1048576 if ra.status_code == 200 else 0
    L.say(f"One class downloads {kb:.0f} KB; one listening part's audio is {mb:.1f} MB ({ra.status_code}).")
    if mb > 3 and "data" in L.p["device"]:
        L.find("medium", "audio_too_big_for_mobile_data", "listening", f"One listening part is {mb:.1f} MB of audio, a full test about {4 * mb:.0f} MB: a learner on a 1 GB monthly data plan spends a tenth of it on one test")
    if kb > 200:
        L.find("low", "class_download_large", "classes", f"One class downloads {kb:.0f} KB of text")


def accessibility(L, days):
    """Can a screen reader and a colour-blind learner use the learning screens?

    The shared Button, Chip and Input announce themselves; what needs care is a raw Pressable (a flip card, a checklist row, a step) with no
    role, and anything that shows right or wrong with colour alone."""
    files = ("app/class/[topicId].tsx", "src/features/QuestionCard.tsx", "app/practice/words.tsx", "app/practice/shadowing.tsx", "app/review.tsx", "app/(tabs)/_layout.tsx", "app/(tabs)/index.tsx")
    raw = bare = 0
    where = []
    for f in files:
        for chunk in _src(f).split("<Pressable")[1:]:
            raw += 1
            if "accessibilityRole" not in chunk[:700]:
                bare += 1
                where.append(f.split("/")[-1])
    L.say(f"Raw Pressables in the main learning screens: {raw}; without an accessibility role: {bare} {sorted(set(where))}.")
    if bare:
        L.find("high", "screen_reader_cannot_use_the_app", ", ".join(sorted(set(where))), f"{bare} of {raw} tappable areas have no accessibility role, so a screen reader does not know they can be tapped")
    dots = _src("app/class/[topicId].tsx")
    colour_only = "c.success : c.accent" in dots and "Feather name={correct[q.group_id] ? 'check' : 'x'}" not in dots
    if colour_only:
        L.find("medium", "colour_only_meaning", "progress dots", "The progress dots show right and wrong with green and orange only, with no tick or cross: invisible to colour-blind and low-vision learners")

def streak_freeze(L, days):
    earn = []
    for f in BACKEND.rglob("*.py"):
        if "tests" in f.parts:
            continue
        t = f.read_text(encoding="utf-8", errors="ignore")
        if "add_streak_freeze(" in t and "def add_streak_freeze" not in t.split("add_streak_freeze(")[0][-60:]:
            earn.append(f.name)
    L.say(f"Code that gives a learner a streak freeze: {sorted(set(earn)) or 'none'}.")
    if not [e for e in earn if e not in ("sqlite_repo.py",)]:
        L.find("medium", "streak_freeze_cannot_be_earned", "streak", "A streak freeze exists, but nothing in the app ever gives one to a learner: after a missed day (illness, exams, travel) the streak is simply lost, and that discourages people who miss days")


def onboarding_goal(L, days):
    src = _src("app/onboarding.tsx")
    if "Which IELTS" in src and not re.search(r"Everyday|everyday|interview|school|friend", src):
        if "ielts" not in L.p["goal"].lower() and "band" not in L.p["goal"].lower():
            L.find("high", "onboarding_assumes_ielts", "onboarding", f"The first screen asks 'Which IELTS?' and a target band, but this learner wants to: {L.p['goal']}. There is no everyday, school or job-interview goal, so the plan, the Practice tab and the wording all assume an exam")


def writing_not_kept(L, days):
    src = _src("app/class/[topicId].tsx")
    produce = src[src.find("function Produce"): src.find("function Recap")]
    kept = bool(re.search(r"api\.\w*(write|writing|evaluate|save)", produce, re.I))
    write_days = sum(1 for d in days.values() if (d.get("class_plan") or {}).get("produce", {}) and d["class_plan"]["produce"].get("mode") == "write")
    L.say(f"{write_days} classes end with a writing task; the writing is saved or marked: {kept}.")
    if not kept and write_days:
        L.find("high", "my_writing_is_not_marked_or_saved", "class: Your turn", f"{write_days} classes end with 'Your turn to write'. What the learner types is held only on the screen: it is not marked, not saved, and is gone when they leave. They can only tick a checklist and read a model answer. A learner who wants feedback on their writing never gets it from the course")


def everyday_track(L, days):
    exam_days = sum(1 for d in days.values() if re.search(r"ielts|band|examiner|task [12]|part [123]", json.dumps(d["title"]).lower() + " " + d["skill"]))
    L.say(f"The 90-day course is an IELTS course ({exam_days} of 90 class titles or skills mention the exam).")
    if "ielts" not in L.p["goal"].lower() and "band" not in L.p["goal"].lower() and exam_days > 30:
        L.find("high", "no_everyday_english_path", "journey", "The only 90-day course is an IELTS course. There is no everyday-English, school or job-interview path, so this learner would spend 90 days preparing for an exam they are not taking")


def words_screen(L, days):
    src = _src("app/practice/words.tsx")
    shows_meaning = "context_sentence" in src[src.find("Your deck"):]
    paged = "slice(" in src or "FlatList" in src or "search" in src.lower()
    L.say(f"Words screen: the deck list shows meanings: {shows_meaning}; it can be searched or paged: {paged}.")
    if not shows_meaning or not paged:
        L.find("medium", "word_deck_is_a_bare_list", "Words to review", "The saved-words deck is a flat list of every word with only its box number: no meaning, no search, no paging. After the 90 days it holds about 380 words, and the learner cannot look one up")


def finish_screen_rewards(L, days):
    src = _src("app/class/[topicId].tsx")
    shows = "xp_earned" in src or "XP" in src[src.find("function Recap"):]
    L.say(f"The class recap screen shows the XP earned and the words added: {shows}.")
    if not shows:
        L.find("medium", "finish_screen_shows_no_reward", "class: recap", "Finishing a class earns XP, a streak day and saves the class's words, but the recap screen says none of it: the reward is invisible")


def daily_review(L, days):
    src = (BACKEND / "routes" / "course.py").read_text(encoding="utf-8")
    has = "/review" in src
    L.say(f"The course has a daily review of earlier days: {has}.")
    if not has:
        L.find("high", "no_review_of_earlier_days", "journey", "Each class ends and is never seen again: there is no daily review of earlier days. A learner who finished day 10 will have forgotten much of day 3 by day 30. Spaced review is the one thing that makes the 90 days stick, and it uses material that already exists")


def explanations(L, days):
    """Does a wrong answer teach anything? Counted over the whole course, once."""
    thin = total = 0
    for d in _days(days):
        for g in d["question_groups"]:
            for v in g["variants"]:
                total += 1
                thin += len((v.get("explanation") or "").split()) < 6
    L.say(f"Answer explanations under six words: {thin} of {total}.")
    if thin > total * 0.25:
        L.find("high" if L.p["level"] in ("A1", "A2", "B1") else "medium", "explanations_too_thin", "answers",
               f"{thin} of {total} answer explanations are under six words (e.g. 'go -> went (irregular).'): a learner who got it wrong is told the answer but never why, and never why the other options were wrong")

LENSES = {
    "readability": readability, "taps": taps_before_first_question, "bangla": bangla_help, "tone": tone, "duplicates": duplicates,
    "curriculum": curriculum, "mock_reuse": mock_reuse, "payload": payload, "a11y": accessibility, "streak_freeze": streak_freeze,
    "onboarding": onboarding_goal, "writing_kept": writing_not_kept, "everyday": everyday_track, "words_screen": words_screen,
    "finish_rewards": finish_screen_rewards, "review": daily_review, "explanations": explanations,
}
