"""
Gives short explanations a real explanation. 1,116 of the 1,758 answer explanations in the 90-day course are under six words
("go -> went (irregular)."), which tells a learner who just got it wrong WHAT the answer is but not WHY.

The AI sees the question, the options and the correct answer, and writes 1-2 plain sentences (B1 English): why the answer is right
and, for multiple choice, why the most tempting wrong option is wrong. It never changes the question, the options or the answer.
A new explanation is kept only if it passes simple checks (length, one paragraph, mentions the answer for fill-in questions).

    python scripts/enrich_explanations.py --days 6,12 --dry-run     # show what it would write
    python scripts/enrich_explanations.py --all                     # every class, writes the files

Do not run it at the same time as scripts/lengthen_options.py (both edit the same files). Uses the Groq quota; stops cleanly when
it runs out and can be run again, it only touches explanations that are still thin.
"""

import argparse
import asyncio
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.config import load_settings  # noqa: E402
from backend.engine.course.answer_key_check import _ask  # noqa: E402
from backend.engine.answer_norm import normalize_answer  # noqa: E402
from backend.providers.groq_llm import GroqLlmProvider  # noqa: E402
sys.path.insert(0, str(ROOT / "scripts"))
from course_patch import write_changes  # noqa: E402

TOPICS = ROOT / "backend" / "content" / "courses" / "ielts_journey_v1" / "topics"
THIN_WORDS = 6
BATCH = 10

SYSTEM = """You write the explanation a learner reads right after answering an English-exam practice question (IELTS). The learner is a
Bangladeshi student at about B1 level. For each question you get the question, the options, the correct answer and the current very
short explanation. Write a better one: 1 or 2 short sentences (15 to 40 words), plain English, that say WHY the correct answer is right
and, for multiple choice, why the most tempting wrong option is wrong. Keep what the old explanation says. Do not change or question the
answer. Do not use markdown, lists or quotation of the whole question. Be kind: never say the question is easy or obvious.
Return ONLY JSON: {"items": [{"n": 1, "explanation": "..."}]}"""


def straight_quotes(text: str) -> str:
    """The course writes quotation marks as plain single quotes ('for instance'): keep that style."""
    return text.replace('\u201c', "'").replace('\u201d', "'").replace('\u2018', "'").replace('\u2019', "'")


def thin(v: dict) -> bool:
    return len((v.get("explanation") or "").split()) < THIN_WORDS


def acceptable(v: dict, qtype: str, text: str) -> bool:
    if not isinstance(text, str) or "\n" in text.strip():
        return False
    n = len(text.split())
    if not (10 <= n <= 55) or text.strip()[-1] not in ".!?)":
        return False
    if re.search(r"\b(easy|obvious|obviously|simple question|silly)\b", text, re.I):
        return False
    if qtype == "fill" and normalize_answer(v["answer"]) not in normalize_answer(text):
        return False  # for a fill-in the explanation must show the answer
    return text.strip().lower() != (v.get("explanation") or "").strip().lower()


async def process_day(brain, path: Path, write: bool, show: int) -> tuple[int, int]:
    raw = path.read_bytes().decode("utf-8")
    crlf = "\r\n" in raw
    day = json.loads(raw)
    original = json.loads(raw)
    todo = [(g, v) for g in day["question_groups"] for v in g["variants"] if thin(v)]
    if not todo:
        return 0, 0
    done = 0
    for start in range(0, len(todo), BATCH):
        chunk = todo[start:start + BATCH]
        lines = []
        for n, (g, v) in enumerate(chunk, 1):
            opts = f"\nOptions: {json.dumps(v['options'], ensure_ascii=False)}" if v.get("options") else ""
            src = f"\nPassage: {v['passage']}" if v.get("passage") else ""
            lines.append(f"{n}. Type: {g['type']}{src}\nQuestion: {v['stem']}{opts}\nCorrect answer: {v['answer']}\nCurrent explanation: {v.get('explanation', '')}")
        data = await _ask(brain, SYSTEM, "\n\n".join(lines), max_tokens=2500)
        by_n = {int(i["n"]): i.get("explanation", "") for i in data.get("items", []) if "n" in i}
        for n, (g, v) in enumerate(chunk, 1):
            new = straight_quotes((by_n.get(n) or "").strip())
            if acceptable(v, g["type"], new):
                if show > done and not write:
                    print(f"   [{path.name[:18]} {g['id']}/{v['id']}] {v.get('explanation')!r}\n      -> {new}")
                v["explanation"] = new
                done += 1
        await asyncio.sleep(6)
    if done and write and not write_changes(path, raw, original, day):
        print(f"   {path.name}: could not patch the file safely; left unchanged", flush=True)
        return len(todo), 0
    return len(todo), done


async def with_quota_waits(make, name: str, max_wait_s: int = 1800):
    """Run one class; if every model is rate limited for a few minutes, wait that long and try again (stop if it needs more than half an hour)."""
    from backend.providers.base import RateLimitError

    for _ in range(12):
        try:
            return await make()
        except RateLimitError as e:
            wait = float(getattr(e, 'retry_after', 0) or 60)
            if wait > max_wait_s:
                raise
            print(f"   {name}: out of free quota for {wait:.0f}s, waiting", flush=True)
            await asyncio.sleep(wait + 5)
    raise RuntimeError('still rate limited after many waits')


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", default="")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    key = load_settings().llm.api_key
    brain = GroqLlmProvider(key, model="openai/gpt-oss-120b", fallback_models=["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"])
    files = sorted(TOPICS.glob("day-*.json"))
    if args.days:
        want = {int(x) for x in args.days.split(",")}
        files = [f for f in files if int(re.match(r"day-(\d+)", f.name).group(1)) in want]
    thin_total = fixed_total = 0
    for f in files:
        try:
            n, fixed = await with_quota_waits(lambda: process_day(brain, f, write=not args.dry_run, show=4), f.name)
        except Exception as e:  # noqa: BLE001 - stop cleanly (the daily free quota is used up); run again later
            print(f"stopped at {f.name}: {type(e).__name__}: {str(e)[:160]}")
            break
        if n:
            print(f"{f.name}: {n} thin, {fixed} rewritten", flush=True)
        thin_total += n
        fixed_total += fixed
    print(f"thin {thin_total}, rewritten {fixed_total}" + (" (dry run: nothing written)" if args.dry_run else ""))


if __name__ == "__main__":
    asyncio.run(main())
