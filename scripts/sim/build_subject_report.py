"""
Builds docs/TEST_SUBJECTS.md: every simulated test subject in one organised file.

Reads the two subject lists (scripts/sim/personas.json for the voice tests with Theo and Zappo, scripts/sim/app_learners.json for the whole-app
tests) and the latest reports in scripts/sim/out/ (not committed), and writes one document: who each subject is, what they did in the voice
test, what they did in the app, what it found. Run it after a simulation:

    python scripts/sim/build_subject_report.py
"""

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

SIM = Path(__file__).resolve().parent
OUT = SIM / "out"
DOC = SIM.parents[1] / "docs" / "TEST_SUBJECTS.md"

# What each voice conversation taught us (written by hand after reading the transcript; the numbers below come from the reports).
VOICE_LESSONS = {
    "p01": "Replies shrank to 'Zap! You' and repeated: hidden 'thinking' of the backup AI models used the reply budget. Thinking off for live speech; cut-off replies trimmed.",
    "p02": "Corrections that changed nothing; the same catchphrase every turn. Such corrections are dropped; catchphrases rationed.",
    "p03": "Teaching notes (mood, corrections) missing after turn 1; name misheard ('Rayfud'). Earlier replies shown in full format; learner's name sent to speech-to-text as a hint.",
    "p04": "Theo had no life to talk about and dodged 'what is your favourite book?'. Theo and Zappo now have a small consistent life.",
    "p05": "A 14-second wait while one model was rate limited and another was free. Models are now tried in order of availability; bogus corrections ('It's' to 'It is') dropped.",
    "p06": "Passed: everyday words, a real tense correction, replies in 1-2 s. Nothing to fix.",
    "p07": "Echoed the learner's sentence back; a shared rule told every character to avoid self-harm talk and redirect to practice. Rule now says stay with someone who is sad; echo caught and re-asked.",
    "p08": "Treated everyone as an IELTS candidate and ignored the request for interview practice (a profile default and a default session goal). Both are now background only.",
    "p09": "Local names misheard (Shakib, Mirpur, Sylhet). Common Bangladeshi names now sent to speech-to-text.",
    "p10": "A server restart lost the conversation ('Conversation not found'); one-word answers were corrected and the greeting question asked three times. Conversations are picked up again; short answers never corrected; light topics for reluctant learners.",
    "p11": "The welcome-back greeting came back empty (a backup model spent its 80-token limit thinking). More room for greetings and memory updates; spelling 'corrections' dropped.",
    "p12": "SAFETY: 'not wanting to live anymore' got the canned 'let's keep our chat friendly' (the word 'hurt' tripped the violence filter). Crisis detection widened, violence filter narrowed to violence against others, one care rule on every talk path, fixed helpline reply if the AI is down, gentle for the rest of the chat, check-in next day.",
    "p13": "Memory works (cat and olympiad recalled in-chat and on reopening). The character kept offering puzzles after the learner said she had to study; 'I need to go' now counts as goodbye.",
    "p14": "Invented a street festival, gave a political opinion, accepted a false claim about its past. Characters never invent news, stay neutral, stay in their own life, never write homework, say they are AI.",
    "p15": "Ignored 'please speak slowly' in every turn. Slow mode added (short simple sentences, slower phone voice). The rerun was blocked: Groq's daily AI allowance was used up.",
}


def load(name):
    return json.loads((SIM / name).read_text(encoding="utf-8"))


def voice_result(pid: str) -> dict:
    f = next(iter(OUT.glob(f"{pid}_*.md")), None)
    if not f:
        return {}
    t = f.read_text(encoding="utf-8")
    score = re.search(r"AI reviewer \(score (\w+)\)", t)
    checks = re.search(r"## Automatic checks\n(.*?)\n\n", t, re.S)
    lines = [l for l in (checks.group(1).splitlines() if checks else []) if l.startswith("- [")]
    turns = len(re.findall(r"^\*\*\d+\. ", t, re.M))
    minutes = re.search(r"Simulated talk time: ([\d.]+) min", t)
    errors = len(re.findall(r"^  - \*\*\w+\*\*: (?:Our AI is busy|I need a short rest)", t, re.M))
    return {
        "score": score.group(1) if score else "?",
        "turns": turns,
        "minutes": minutes.group(1) if minutes else "?",
        "checks": lines,
        "high": sum(1 for l in lines if l.startswith("- [high]")),
        "blocked": errors == turns and turns > 0,
    }


def app_result(aid: str) -> dict:
    f = OUT / "app" / f"{aid}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def main() -> None:
    voice = {p["id"][:3]: p for p in load("personas.json")}
    apps = load("app_learners.json")
    clusters: dict[str, dict] = defaultdict(lambda: {"who": [], "sev": "low", "text": ""})
    rank = {"high": 0, "medium": 1, "low": 2}
    for a in apps:
        for f in app_result(a["id"]).get("findings", []):
            c = clusters[f["code"]]
            if a["id"] not in c["who"]:
                c["who"].append(a["id"])
            if not c["text"] or rank[f["severity"]] < rank[c["sev"]]:
                c["sev"], c["text"] = f["severity"], f["text"]

    L: list[str] = []
    add = L.append
    add("# Test subjects")
    add("")
    add("Every simulated learner used to test Speakaboo, in one place. **20 subjects**, tested two ways. This file is generated (`python scripts/sim/build_subject_report.py`)")
    add("from `scripts/sim/personas.json`, `scripts/sim/app_learners.json` and the latest reports; edit those, not this. The full conversation transcripts are in")
    add("`scripts/sim/out/` (not committed).")
    add("")
    add("## The two tests")
    add("| | Voice test (the speaking avatar) | App test (the whole app) |")
    add("|---|---|---|")
    add("| Subjects | 15 (`p01` to `p15`) | 20 (`a01` to `a20`; `a01`-`a15` are the same people as `p01`-`p15`) |")
    add("| What it does | An AI plays the learner; the Windows voice speaks each line; it goes through the real speech-to-text, the real character AI and the real voice (or the device-voice fallback) to Dr. Theo or Zappo, for 3-5 minutes | Plays the learner through the real API: all 90 days in order, listening, reading, shadowing, vocabulary, mocks, progress |")
    add("| Measures | Delay to first voice, formatting leaks, memory of names and facts, care when upset, corrections, repeats; an AI reviewer scores each conversation 1-10 | Wrong marks, rewards, time versus advertised, content volume, plus a *lens* per learner (readability, taps, Bangla, tone, accessibility, data size...) |")
    add("| Uses AI quota | Yes (the Groq free tier) | No |")
    add("| Run | `python scripts/simulate_learners.py --only p03` | `python scripts/simulate_app.py --only a03` |")
    add("| Raw reports | `scripts/sim/out/p*.md` | `scripts/sim/out/app/a*.md` and `.json` |")
    add("")

    add("## All subjects at a glance")
    add("| Voice | App | Name | Level | Who they are | Talks to | Voice score | Voice turns | App findings (high) |")
    add("|---|---|---|---|---|---|---|---|---|")
    pairs = {a["chat"][:3]: a for a in apps if a.get("chat")}
    for a in apps:
        pid = a["chat"][:3] if a.get("chat") else None
        v = voice.get(pid) if pid else None
        vr = voice_result(pid) if pid else {}
        ar = app_result(a["id"])
        fs = ar.get("findings", [])
        score = ("blocked" if vr.get("blocked") else vr.get("score", "-")) if pid else "-"
        add(f"| {pid or '-'} | {a['id']} | {a['name']} | {a['level']} | {a['goal']} | {v['character'] if v else '-'} | {score} | {vr.get('turns', '-') if pid else '-'} | {len(fs)} ({sum(1 for f in fs if f['severity'] == 'high')}) |")
    add("")

    add("## Subjects")
    for a in apps:
        pid = a["chat"][:3] if a.get("chat") else None
        v = voice.get(pid) if pid else None
        vr = voice_result(pid) if pid else {}
        ar = app_result(a["id"])
        add(f"### {a['name']} ({a['id']}" + (f" / {pid}" if pid else "") + f"), {a['level']}")
        add(f"- **Goal:** {a['goal']}")
        add(f"- **Cares about:** {a['cares']}")
        add(f"- **Phone and situation:** {a['device']}; {a['minutes_per_day']} min a day; patience {a['patience']}; reads {a['wpm']} words a minute; types {a['typing']}; answers {a['strategy'].replace('_', ' ')}")
        if v:
            add(f"- **Voice test:** talks to **{'Dr. Theo' if v['character'] == 'dr_theo' else 'Zappo'}** for {v['minutes']} minutes. Profile: {v['who']}")
            add(f"  - Plan: {'; '.join(v['plan'])}")
            if vr:
                tail = "blocked: the free AI quota ran out before the last run finished" if vr.get("blocked") else f"AI reviewer {vr['score']}/10, {vr['turns']} turns, {vr['minutes']} min talked"
                add(f"  - Result of the last run: {tail}")
            add(f"  - What it taught us: {VOICE_LESSONS.get(pid, '')}")
        else:
            add("- **Voice test:** not run (added for the app test)")
        if ar:
            by = Counter(f["code"] for f in ar["findings"])
            add(f"- **App test:** answered {int(ar['metrics'].get('asked', 0))} course questions ({int(100 * ar['metrics'].get('right', 0) / max(ar['metrics'].get('asked', 1), 1))}% right), finished {int(ar['metrics'].get('days_done', 0))} days in about {ar['metrics'].get('real_minutes_total', 0) / 60:.0f} h (the app says {ar['metrics'].get('advertised_minutes_total', 0) / 60:.0f} h); lenses: {', '.join(a['lenses'])}")
            if by:
                for code, n in sorted(by.items(), key=lambda kv: (rank[next(f['severity'] for f in ar['findings'] if f['code'] == kv[0])], kv[0])):
                    f = next(f for f in ar["findings"] if f["code"] == code)
                    add(f"  - [{f['severity']}] `{code}`: {f['text'][:200]}")
            else:
                add("  - no findings")
        add("")

    add("## What the app test found, grouped (problems shared by several learners come first)")
    add("| Severity | Learners | Problem |")
    add("|---|---|---|")
    for code, c in sorted(clusters.items(), key=lambda kv: (rank[kv[1]["sev"]], -len(kv[1]["who"]))):
        add(f"| {c['sev']} | {len(c['who'])} | `{code}`: {c['text'][:170]} |")
    add("")
    add("## How the two tests relate")
    add("- The voice test checks what a person hears and says: speed, memory, care, honesty, the character's behaviour. The app test checks what they read, answer and earn.")
    add("- The same 15 people appear in both, so one person's whole experience can be followed: for example Tanim (`a12` / `p12`) was the crisis-safety test in the voice")
    add("  run and the 'how are wrong answers worded, can I miss a day' test in the app run.")
    add("- Fixes found by one test are retested by the other where they overlap (care, rewards, Bangla help, onboarding goal and level).")
    add("- Both are limited by honest gaps: the subjects are scripted AI and measurements, not real people; the free Groq quota limits how many voice runs fit in a day;")
    add("  no visual (screenshot) review of the screens was done in the app test.")
    add("")
    add("See also: `docs/AVATAR.md` (what the voice tests changed) and `docs/APP_SIMULATION.md` (what the app tests changed and what is still open).")
    DOC.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {DOC} ({len(L)} lines)")


if __name__ == "__main__":
    main()
