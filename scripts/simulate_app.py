"""
Twenty learners use the whole app, through its real API, and report what is wrong with it.

Each learner (scripts/sim/app_learners.json) has a level, reading speed, typing habits and a way of answering. For every learner:
  1. the 90-day journey, day by day, in order: open the class, read it (time at their reading speed), answer every question the way
     they would (right or wrong according to their level), read the explanations, move on to the next day;
  2. the practice sections: listening and reading tests, shadowing, vocabulary, full mocks;
  3. progress: XP, streak, mistakes list, notebook.
Everything is measured against what a person would expect. Problems are recorded as findings with a code, so that when the first
learner's problem is fixed we can see whether the second learner hits the same one or a new one.

    python scripts/simulate_app.py --only a01
    python scripts/simulate_app.py --only a01,a02 --base http://localhost:8000

Reports: scripts/sim/out/app/<id>.md and <id>.json.  Nothing here calls an AI: it is free and does not use the Groq quota.
"""

import argparse
import difflib
import glob
import json
import random
import re
import sys
import time
import uuid
from collections import Counter, defaultdict
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent / "sim"))
from lenses import LENSES  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "scripts" / "sim"
OUT = SIM / "out" / "app"
CONTENT = ROOT / "backend" / "content"
COURSE = "ielts_journey_v1"


def words(s: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9']+", s or "")


# ---------------------------------------------------------------- static content facts (same for every learner)
_days: dict[str, dict] = {}


def load_days() -> dict[str, dict]:
    if not _days:
        for f in sorted(glob.glob(str(CONTENT / "courses" / COURSE / "topics" / "day-*.json"))):
            d = json.load(open(f, encoding="utf-8"))
            _days[d["id"]] = d
    return _days


def text_of(x) -> str:
    return json.dumps(x, ensure_ascii=False) if not isinstance(x, str) else x


def day_facts(d: dict) -> dict:
    """What a learner has to read, say and write in one class, counted from the content itself."""
    plan = d.get("class_plan") or {}
    read_words = len(words(" ".join(b.get("body_md", "") for b in d.get("blocks", []))))
    plan_words = len(words(text_of({k: v for k, v in plan.items() if k not in ("flashcards", "notebook")})))
    q_words = 0
    for g in d.get("question_groups", []):
        v = g["variants"][0]
        q_words += len(words(v.get("stem", "") + " " + v.get("passage", "") + " " + " ".join(v.get("options", []))))
    produce = plan.get("produce") or {}
    return {
        "read_words": read_words, "plan_words": plan_words, "question_words": q_words,
        "groups": len(d.get("question_groups", [])), "flashcards": len(plan.get("flashcards") or []),
        "guided": len(plan.get("guided") or []), "produce_mode": produce.get("mode"), "produce_min_words": produce.get("min_words") or 0,
        "estimated": d.get("estimated_minutes", 0), "styles": len(d.get("explanations") or []) + 1,
        "has_bn_title": bool(d.get("title_bn")), "bn_in_blocks": sum(1 for b in d.get("blocks", []) if b.get("body_bn")),
        "blocks": len(d.get("blocks", [])), "kind": d.get("kind"), "skill": d.get("skill"), "day": d.get("day"), "title": d.get("title"),
    }


def variant_answer(topic_id: str, group_id: str, variant_id: str) -> tuple[str, list[str], str]:
    d = load_days()[topic_id]
    g = next(g for g in d["question_groups"] if g["id"] == group_id)
    v = next(v for v in g["variants"] if v["id"] == variant_id)
    return v["answer"], v.get("accepted", []), g["type"]


# ---------------------------------------------------------------- how a learner behaves
def p_correct(p: dict, facts: dict, attempt_no: int) -> float:
    base = p["ability"]
    if facts["kind"] == "checkpoint":
        base -= 0.05  # checkpoints mix older material
    if attempt_no > 1:
        base += 0.18  # they have read the explanation
    return max(0.05, min(0.98, base))


def typed(p: dict, answer: str) -> str:
    """How this learner types a correct fill-in answer."""
    style = p["typing"]
    if style == "careful":
        return answer
    if style == "fast":
        return answer.lower().rstrip(".")
    out = answer  # sloppy: capital letters, a full stop, spaces, or no apostrophes
    r = random.random()
    if r < 0.3:
        out = out.upper()
    elif r < 0.55:
        out = out + "."
    elif r < 0.7:
        out = "  " + out + " "
    elif r < 0.85:
        out = out.replace("'", "")
    return out


def wrong_answer(group_type: str, options: list[str], answer: str) -> str:
    if options:
        others = [o for o in options if o.strip().lower() != answer.strip().lower()]
        return random.choice(others) if others else answer
    return random.choice(["not sure", "I do not know", "the", "yes", "water"])


def choose(p: dict, group_type: str, options: list[str], answer: str, facts: dict, attempt_no: int) -> tuple[str, bool]:
    """(what they answer, whether they knew it). Gamers answer without reading."""
    if p["strategy"] == "first_option" and options:
        return options[0], False
    if p["strategy"] == "longest_option" and options and group_type == "mcq":
        return max(options, key=len), False
    knew = random.random() < p_correct(p, facts, attempt_no)
    if knew:
        return (typed(p, answer) if not options else answer), True
    return wrong_answer(group_type, options, answer), False


# ---------------------------------------------------------------- a learner's run
class Learner:
    def __init__(self, p: dict, base: str, seed: int):
        self.p = p
        self.http = httpx.Client(base_url=base, timeout=60)
        self.findings: list[dict] = []
        self.metrics: dict = defaultdict(float)
        self.log: list[str] = []
        self.latency: dict[str, list[float]] = defaultdict(list)
        random.seed(seed)
        a = self.http.post("/api/auth/device", json={"device_id": f"sim-{p['id']}-{uuid.uuid4().hex[:6]}"}).json()
        self.uid = a["user_id"]
        self.h = {"Authorization": f"Bearer {a['token']}"}

    # -- plumbing
    def call(self, method: str, path: str, tag: str = "", **kw):
        t = time.time()
        for attempt in range(8):  # the dev server restarts whenever a content file is saved: wait for it, as a phone would
            try:
                r = self.http.request(method, path, headers=self.h, **kw)
                break
            except httpx.TransportError:
                if attempt == 7:
                    raise
                time.sleep(3)
        self.latency[tag or path.split("?")[0].split("/")[2] if path.count("/") >= 2 else path].append(time.time() - t)
        if r.status_code >= 500:
            self.find("high", "server_error", path, f"{method} {path} -> {r.status_code} {r.text[:120]}")
        return r

    def find(self, severity: str, code: str, where: str, text: str, evidence: str = ""):
        self.findings.append({"severity": severity, "code": code, "where": where, "text": text, "evidence": evidence})

    def say(self, line: str):
        self.log.append(line)

    # -- 1. the journey
    def journey(self):
        p = self.p
        j = self.call("GET", f"/api/course/{COURSE}/journey").json()
        days = j["days"]
        self.say(f"Journey: {len(days)} days, {j['free_days']} free, has_pass={j['has_pass']}")
        total_real = total_est = 0.0
        right = asked = 0
        gamer_right = gamer_asked = 0
        stems_seen: dict[tuple, int] = {}
        all_stems_per_group: dict[tuple, set] = defaultdict(set)
        short_days, long_days, xp0 = [], [], self.progress().get("xp", 0)
        done_days = 0
        for dinfo in days:
            topic_id = dinfo["topic_id"]
            if topic_id not in load_days():
                self.find("high", "day_not_written", f"day {dinfo['day']}", f"Day {dinfo['day']} is listed but not written yet")
                continue
            r = self.call("GET", f"/api/course/{COURSE}/topics/{topic_id}", tag="course_topic")
            if r.status_code != 200:
                self.find("high", "day_cannot_open", f"day {dinfo['day']}", f"Day {dinfo['day']} did not open: {r.status_code} {r.text[:100]}")
                if r.status_code in (402, 403):
                    break
                continue
            t = r.json()
            facts = day_facts(load_days()[topic_id])
            # time: read the class, do the questions, write the produce task, minus nothing
            read_min = (facts["read_words"] + facts["plan_words"]) / p["wpm"]
            qa_min = facts["groups"] * p["sec_per_q"] / 60 + facts["question_words"] / p["wpm"]
            write_min = facts["produce_min_words"] / (18 if p["typing"] != "fast" else 30) if facts["produce_mode"] == "write" else (1.5 if facts["produce_mode"] else 0)
            real = read_min + qa_min + write_min + facts["flashcards"] * 0.15
            total_real += real
            total_est += facts["estimated"]
            if real < 0.5 * facts["estimated"]:
                short_days.append((dinfo["day"], round(real), facts["estimated"]))
            if real > 1.5 * max(p["minutes_per_day"], 10):
                long_days.append((dinfo["day"], round(real), p["minutes_per_day"]))
            # structure of the class itself
            if not t.get("class_plan"):
                self.find("medium", "class_without_plan", f"day {dinfo['day']}", "The class has no class plan (warm-up, practice, task)")
            if not facts["has_bn_title"]:
                self.find("low", "no_bangla_title", f"day {dinfo['day']}", "No Bangla title")
            # answer every question the way this learner would
            for q in t["questions"]:
                gid, v = q["group_id"], q["variant"]
                key = (topic_id, gid)
                answer_key, accepted, gtype = variant_answer(topic_id, gid, v["id"])
                all_stems_per_group[key].add(v["stem"])
                opts = v["options"]
                given, knew = choose(p, gtype, opts, answer_key, facts, 1)
                r = self.call("POST", "/api/course/answer", tag="course_answer", json={"course_id": COURSE, "topic_id": topic_id, "group_id": gid, "variant_id": v["id"], "answer": given, "style": t.get("style", "")})
                if r.status_code != 200:
                    self.find("high", "answer_rejected", f"day {dinfo['day']} {gid}", f"Answer refused: {r.status_code} {r.text[:100]}")
                    continue
                res = r.json()
                asked += 1
                right += res["correct"]
                if p["strategy"] != "honest":
                    gamer_asked += 1
                    gamer_right += res["correct"]
                if knew and not res["correct"]:
                    self.find("high", "correct_answer_marked_wrong", f"day {dinfo['day']} {gid}", f"A correct answer was marked wrong: typed {given!r}, key {res['correct_answer']!r}", evidence=f"{gtype}")
                if not knew and res["correct"] and p["strategy"] == "honest":
                    self.metrics["lucky"] += 1
                if not res["correct"]:
                    # a learner reads the explanation and has another go at the same class later: try again once
                    given2, knew2 = choose(p, gtype, opts, answer_key, facts, 2)
                    r2 = self.call("POST", "/api/course/answer", tag="course_answer", json={"course_id": COURSE, "topic_id": topic_id, "group_id": gid, "variant_id": v["id"], "answer": given2, "style": t.get("style", "")})
                    if r2.status_code == 200:
                        self.metrics["retries"] += 1
            # alternative spellings of a fill-in answer must be accepted (British and American, hyphens, numbers)
            for g in load_days()[topic_id]["question_groups"]:
                if g["type"] == "fill":
                    for var in g["variants"]:
                        for alt in alternatives(var["answer"], var.get("accepted", [])):
                            self.metrics["alts_tested"] += 1
                            rr = self.call("POST", "/api/course/answer", tag="course_answer", json={"course_id": COURSE, "topic_id": topic_id, "group_id": g["id"], "variant_id": var["id"], "answer": alt})
                            if rr.status_code == 200 and not rr.json()["correct"]:
                                self.find("medium", "valid_alternative_rejected", f"day {dinfo['day']} {g['id']}", f"A reasonable way to write the answer is marked wrong: {alt!r} (key {var['answer']!r})")
            jr = self.call("GET", f"/api/course/{COURSE}/journey").json()
            if jr["done_count"] > done_days:
                done_days = jr["done_count"]
            else:
                self.find("medium", "day_not_completing", f"day {dinfo['day']}", f"After answering every question on day {dinfo['day']} the journey did not count it as done")
                break
        self.metrics.update({"asked": asked, "right": right, "real_minutes_total": total_real, "advertised_minutes_total": total_est, "days_done": done_days})
        self.say(f"Answered {asked} questions, {right} right ({100 * right // max(asked, 1)}%).")
        self.say(f"Honest time to finish the 90 days at this learner's pace: {total_real / 60:.1f} h; the app advertises {total_est / 60:.1f} h.")
        if total_real < 0.6 * total_est and p["wpm"] <= 170:  # the advertised time is for a typical B1 learner; a fast reader is expected to be quicker
            self.find("high", "advertised_time_too_long", "journey", f"The app advertises {total_est / 60:.0f} h of classes but this learner finished everything in about {total_real / 60:.0f} h ({100 * total_real / total_est:.0f}%): the classes are shorter than they claim")
        if short_days and p["wpm"] <= 170:  # the advertised time is for a typical B1 reader
            self.find("medium", "class_shorter_than_advertised", "journey", f"{len(short_days)} classes take under half their advertised time (day, real min, advertised): {short_days[:6]}")
        if long_days:
            self.find("medium", "class_longer_than_my_time", "journey", f"{len(long_days)} classes are longer than {p['minutes_per_day']} min x1.5 (day, real, mine): {long_days[:6]}")
        if p["strategy"] != "honest" and gamer_asked:
            pct = 100 * gamer_right / gamer_asked
            self.say(f"Answering by '{p['strategy']}' without reading scored {pct:.0f}% on {gamer_asked} questions (chance is about 25-33%).")
            if pct > 45:
                self.find("high", "answers_can_be_guessed", "journey", f"Answering by '{p['strategy']}' without reading scores {pct:.0f}% on {gamer_asked} questions, far above chance")
        repeats = [(k, len(s)) for k, s in all_stems_per_group.items() if len(s) <= 1]
        self.metrics["groups_with_one_stem_seen"] = len(repeats)
        xp1 = self.progress().get("xp", 0)
        self.say(f"XP before {xp0} and after the whole course {xp1}.")
        if asked > 100 and xp1 - xp0 < 100:
            self.find("high", "course_gives_no_xp", "progress", f"After {asked} answered questions and {done_days} finished days the learner earned {xp1 - xp0} XP and the streak is {self.progress().get('current_streak')}: finishing classes does not reward anything")
        if self.progress().get("current_streak", 0) == 0 and done_days:
            self.find("medium", "course_does_not_count_for_streak", "progress", "Finishing days does not start or extend the streak")

    def progress(self) -> dict:
        r = self.call("GET", f"/api/learning/progress/{self.uid}")
        return r.json() if r.status_code == 200 else {}

    # -- 2. practice sections
    def practice(self):
        p = self.p
        # listening and reading
        for kind, listing, key in (("listening", "/api/ielts-listening/tests", "listen"), ("reading", "/api/ielts-reading/tests", "read")):
            tests = self.call("GET", listing).json()["tests"]
            self.say(f"{kind.title()}: {len(tests)} full tests exist.")
            if len(tests) < 6:
                self.find("medium", f"few_{kind}_tests", kind, f"Only {len(tests)} {kind} tests in the whole app: a learner doing one a week runs out in {len(tests)} weeks")
            for t in tests[:3]:
                keyed = load_test_keys(kind, t["id"])
                if not keyed:
                    continue
                answers, knew = {}, 0
                for qid, (ans, qtype, opts) in keyed.items():
                    given, k = choose(p, "mcq" if opts else "fill", opts, ans, {"kind": "lesson"}, 1)
                    answers[qid] = given if not (not opts and k) else typed(p, ans)
                    knew += k
                r = self.call("POST", f"/api/ielts-{kind}/grade", tag=f"{kind}_grade", json={"test_id": t["id"], "mode": "learn", "answers": answers})
                if r.status_code != 200:
                    self.find("high", f"{kind}_grade_failed", t["id"], f"{r.status_code} {r.text[:100]}")
                    continue
                rep = r.json()["report"]
                self.metrics[f"{kind}_{t['id']}_correct"] = rep["correct_count"]
                self.say(f"{kind.title()} {t['id']}: {rep['correct_count']}/{rep['total_questions']} -> band {rep['approximate_band']}")
                self.metrics.setdefault("calibration", []).append((p["ability"], kind, rep["correct_count"], rep["total_questions"], rep["approximate_band"]))
                if rep["correct_count"] < knew - 2:
                    self.find("high", f"{kind}_correct_marked_wrong", t["id"], f"The learner knew {knew} answers but only {rep['correct_count']} were marked right: some correct typed answers are rejected")
        # shadowing
        scripts = self.call("GET", "/api/learning/shadowing").json()
        self.say(f"Shadowing: {len(scripts)} scripts.")
        if len(scripts) < 10:
            self.find("high", "few_shadowing_scripts", "shadowing", f"Only {len(scripts)} shadowing scripts in the whole app: a daily learner meets the same text every few days")
        xp_before = self.progress().get("xp", 0)
        scores = []
        for s in scripts:
            for rep in range(1, 5):  # a keen learner repeats a script until it is good
                heard = degrade(s["target_text"], p["ability"] + 0.1 * rep)
                dur = len(words(s["target_text"])) / (p["wpm"] / 60.0) * 0.9
                r = self.call("POST", "/api/learning/shadowing/evaluate", json={"user_id": self.uid, "script_id": s["id"], "transcript": heard, "duration_seconds": round(dur, 1)})
                if r.status_code != 200:
                    self.find("high", "shadowing_failed", s["id"], f"{r.status_code} {r.text[:100]}")
                    continue
                e = r.json()
                scores.append(e["overall_score"])
        xp_gain = self.progress().get("xp", 0) - xp_before
        self.say(f"Shadowing: {len(scores)} attempts, scores {min(scores) if scores else '-'}-{max(scores) if scores else '-'}, XP gained {xp_gain}.")
        if scores and len(scripts) and xp_gain / max(len(scores), 1) > 40 and p["strategy"] != "honest":
            self.find("medium", "xp_can_be_farmed", "shadowing", f"Repeating the same shadowing scripts gives about {xp_gain / len(scores):.0f} XP per attempt without limit ({xp_gain} XP from {len(scores)} attempts)")
        # vocabulary
        self.check_flashcards_reach_vocabulary()
        cat = self.call("GET", "/api/book/catalog").json()
        loops = cat.get("vocab_loops", [])
        self.say(f"Vocabulary: {len(loops)} word sets, {sum(len(l['words']) for l in loops)} words.")
        loop_words = sum(len(l["words"]) for l in loops)
        if loop_words < 60:
            self.find("medium", "few_word_loops", "vocabulary drills", f"The Vocabulary drills (word loops) have only {len(loops)} sets and {loop_words} words in all; the class flashcards (about 380 words) now feed Words to review, but this separate drill runs out in minutes")
        for l in loops[:1]:
            for w in l["words"][:6]:
                r = self.call("POST", f"/api/learning/vocabulary/{self.uid}", json={"word_or_phrase": w["word"], "context_sentence": w.get("example", "")})
                if r.status_code not in (200, 201):
                    self.find("medium", "cannot_save_word", "vocabulary", f"Could not save a word: {r.status_code} {r.text[:100]}")
        due = self.call("GET", f"/api/learning/vocabulary/{self.uid}/due").json()
        self.say(f"Vocabulary words saved and due today: {len(due)}.")
        # mocks
        mocks = self.call("GET", "/api/exams/mocks").json()["full_mocks"]
        self.say(f"Full mocks: {len(mocks)}.")
        if len(mocks) < 4:
            self.find("medium", "few_full_mocks", "mocks", f"Only {len(mocks)} full mock exams; day 85-90 of the course send the learner to mocks, and then there is nothing else")
        sp = self.call("GET", "/api/ielts-speaking/sets").json()["sets"]
        wt = self.call("GET", "/api/ielts-writing/tasks").json()["tasks"]
        self.say(f"Speaking sets: {len(sp)}; writing tasks: {len(wt)}.")
        if len(sp) < 6:
            self.find("high", "few_speaking_sets", "speaking", f"Only {len(sp)} IELTS speaking sets to practise with")
        if len(wt) < 10:
            self.find("medium", "few_writing_tasks", "writing", f"Only {len(wt)} writing tasks")
        mist = self.call("GET", f"/api/exams/mistakes/{self.uid}").json()
        self.say(f"Mistakes list after the whole course: {mist.get('count')} items.")
        if self.metrics["asked"] and self.metrics["asked"] - self.metrics["right"] > 20 and mist.get("count", 0) == 0:
            self.find("high", "course_mistakes_not_kept", "mistakes", f"The learner got {int(self.metrics['asked'] - self.metrics['right'])} course questions wrong, but the Mistakes list is empty: wrong answers in the 90 days are not kept for revision")

    def check_flashcards_reach_vocabulary(self):
        """Black-box: after the whole course, do the words from the classes' flashcards appear in the learner's own word list?"""
        r = self.call("GET", f"/api/learning/vocabulary/{self.uid}")
        mine = {w["word_or_phrase"].strip().lower() for w in (r.json() if r.status_code == 200 else [])}
        cards = {c["front"].strip().lower() for d in load_days().values() for c in ((d.get("class_plan") or {}).get("flashcards") or [])}
        self.say(f"Flashcard words in the 90 classes: {len(cards)}; of them in the learner's own word list after finishing: {len(mine & cards)}.")
        if len(cards) > 50 and len(mine & cards) < len(cards) * 0.2:
            self.find("high", "class_flashcards_not_in_vocabulary", "vocabulary", f"The classes teach {len(cards)} flashcard words, but after finishing the course only {len(mine & cards)} are in the learner's word list or spaced-repetition review: revising the 90 days has to be done by hand")


# ---------------------------------------------------------------- helpers
# Common British/American pairs: only a key that contains one of these has a second correct spelling.
SPELLING_PAIRS = [("colour", "color"), ("centre", "center"), ("organise", "organize"), ("recognise", "recognize"), ("behaviour", "behavior"),
                  ("favourite", "favorite"), ("neighbour", "neighbor"), ("programme", "program"), ("travelling", "traveling"), ("grey", "gray"),
                  ("realise", "realize"), ("analyse", "analyze"), ("labour", "labor"), ("honour", "honor"), ("metre", "meter"), ("theatre", "theater")]


def alternatives(answer: str, accepted: list[str]) -> list[str]:
    """Other correct ways to write a fill-in answer that the key does not list: the other English spelling, or a hyphenated word written
    with a space. (Not "the X" for "X": that would change the answer.)"""
    out = set()
    low = answer.lower()
    for uk, us in SPELLING_PAIRS:
        for a, b in ((uk, us), (us, uk)):
            if re.search(rf"\b{a}", low):
                out.add(re.sub(rf"\b{a}", b, low))
    if "-" in answer:
        out.add(answer.replace("-", " "))
    known = {x.strip().lower() for x in [answer, *accepted]}
    return [x for x in out if x.strip().lower() not in known][:3]

def degrade(text: str, ability: float) -> str:
    """What a learner at this level manages to say of the sentence: they drop or change some words."""
    ws = text.split()
    keep = max(0.25, min(1.0, ability + 0.25))
    out = []
    for w in ws:
        if random.random() < keep:
            out.append(w)
        elif random.random() < 0.3:
            out.append(random.choice(["uh", "the", "and"]))
    return " ".join(out)


_keys: dict[str, dict] = {}


def load_test_keys(kind: str, test_id: str) -> dict[str, tuple[str, str, list]]:
    if test_id in _keys:
        return _keys[test_id]
    f = CONTENT / "practice" / ("listening" if kind == "listening" else "reading") / f"{test_id}.json"
    if not f.exists():
        return {}
    d = json.load(open(f, encoding="utf-8"))
    out = {}
    containers = d.get("parts") or d.get("passages") or []
    for c in containers:
        for q in c.get("questions", []):
            out[q["id"]] = (str(q.get("answer", "")), q.get("type", ""), q.get("options") or [])
    _keys[test_id] = out
    return out


def wait_for_server(base: str):
    for _ in range(40):
        try:
            if httpx.get(base + "/api/avatar/time", timeout=5).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(2)
    raise SystemExit("the backend is not answering on " + base)


def write_report(p: dict, L: Learner):
    OUT.mkdir(parents=True, exist_ok=True)
    by_code: dict[str, list[dict]] = defaultdict(list)
    for f in L.findings:
        by_code[f["code"]].append(f)
    lines = [f"# {p['id']} {p['name']} ({p['level']}): {p['goal']}", "", f"Cares about: {p['cares']}. Device: {p['device']}.", "", "## What happened", *[f"- {x}" for x in L.log], "", "## Findings (grouped)"]
    for code, fs in sorted(by_code.items(), key=lambda kv: ({"high": 0, "medium": 1, "low": 2}[kv[1][0]["severity"]], -len(kv[1]))):
        lines.append(f"- **[{fs[0]['severity']}] {code}** x{len(fs)}: {fs[0]['text']}" + (f"  (e.g. {fs[1]['where']}: {fs[1]['text'][:100]})" if len(fs) > 1 else f"  ({fs[0]['where']})"))
    lat = {k: round(sum(v) / len(v) * 1000) for k, v in L.latency.items() if v}
    lines += ["", f"Average response time (ms): {lat}"]
    (OUT / f"{p['id']}.md").write_text("\n".join(lines), encoding="utf-8")
    cal = [list(x) for x in L.metrics.get("calibration", [])] if isinstance(L.metrics.get("calibration"), list) else []
    (OUT / f"{p['id']}.json").write_text(json.dumps({"persona": p, "findings": L.findings, "log": L.log, "metrics": {k: v for k, v in L.metrics.items() if k != "calibration"}, "calibration": cal, "latency_ms": lat}, ensure_ascii=False, indent=1), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--base", default="http://localhost:8000")
    args = ap.parse_args()
    learners = json.loads((SIM / "app_learners.json").read_text(encoding="utf-8"))
    if args.only:
        keys = [k.strip() for k in args.only.split(",")]
        learners = [x for x in learners if x["id"] in keys]
    wait_for_server(args.base)
    for i, p in enumerate(learners):
        print(f"--- {p['id']} {p['name']} ({p['level']})", flush=True)
        L = Learner(p, args.base, seed=1000 + int(p["id"][1:]))
        t = time.time()
        L.journey()
        L.practice()
        for name in ["explanations", *p.get("lenses", [])]:
            LENSES[name](L, load_days())
        write_report(p, L)
        highs = sum(1 for f in L.findings if f["severity"] == "high")
        print(f"    {len(L.findings)} findings ({highs} high) in {time.time() - t:.0f}s: {sorted(Counter(f['code'] for f in L.findings).items(), key=lambda kv: -kv[1])[:8]}", flush=True)


if __name__ == "__main__":
    main()
