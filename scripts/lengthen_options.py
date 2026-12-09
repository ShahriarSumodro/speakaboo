"""
Fixes multiple-choice questions where the correct answer is clearly the longest option (a learner who picks the longest option without
reading scores ~56%). The AI rewrites only the WRONG options so they are about as long and as detailed as the right one; the right
answer, the stem and the order of options are never touched. A rewrite is kept only if a second, blind AI pass (which does not see the
key) still picks the original answer.

    python scripts/lengthen_options.py --days 10,11 --dry-run     # show what it would change
    python scripts/lengthen_options.py --all                      # every flagged class, writes the files

Uses the Groq quota (about 3 calls per class); stops cleanly when the quota is out and can simply be run again later.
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
from backend.engine.course.answer_key_check import VERIFY_SYSTEM, _ask  # noqa: E402
from backend.providers.groq_llm import GroqLlmProvider  # noqa: E402
sys.path.insert(0, str(ROOT / "scripts"))
from course_patch import write_changes  # noqa: E402

TOPICS = ROOT / "backend" / "content" / "courses" / "ielts_journey_v1" / "topics"

REWRITE_SYSTEM = """You improve multiple-choice questions for English learners. In each question the correct option is much longer than the
wrong ones, so test-takers can guess it without reading. Rewrite ONLY the wrong options so each is about as long and as detailed as the
correct one (within 20% of its length), in the same style, grammatical, plausible, and still CLEARLY WRONG for the question. Never change
the correct option, the question, or the number or order of the options. Return ONLY JSON:
{"items": [{"n": 1, "options": ["...", "...", "...", "..."]}]}  (each list is the full set of options in the original order)"""


def flagged(variant: dict) -> bool:
    opts = variant["options"]
    if len(opts) < 3 or variant["answer"] not in opts:
        return False
    lengths = sorted(len(o) for o in opts)
    return len(variant["answer"]) == lengths[-1] and len(variant["answer"]) >= 1.25 * lengths[-2]


def valid_rewrite(old: dict, new_opts: list) -> bool:
    if not isinstance(new_opts, list) or len(new_opts) != len(old["options"]) or not all(isinstance(o, str) and o.strip() for o in new_opts):
        return False
    pos = old["options"].index(old["answer"])
    if new_opts[pos] != old["answer"]:
        return False  # the right answer must be untouched, in place
    wrong = [o for i, o in enumerate(new_opts) if i != pos]
    if len(set(w.strip().lower() for w in wrong)) != len(wrong) or any(w.strip().lower() == old["answer"].strip().lower() for w in wrong):
        return False
    return max(len(w) for w in wrong) >= 0.8 * len(old["answer"]) and max(len(w) for w in wrong) <= 1.3 * len(old["answer"])


async def process_day(brain, path: Path, write: bool) -> tuple[int, int]:
    raw = path.read_bytes().decode("utf-8")
    crlf = "\r\n" in raw
    day = json.loads(raw)
    original = json.loads(raw)
    first = applied_total = 0
    for attempt in range(3):  # each round gives different rewrites; the blind check rejects the ones that became ambiguous
        todo = [(g, v) for g in day["question_groups"] if g["type"] == "mcq" for v in g["variants"] if flagged(v)]
        if not todo:
            break
        first = first or len(todo)
        applied_total += await _round(brain, day, todo)
        if attempt < 2:
            await asyncio.sleep(8)
    if applied_total and write and not write_changes(path, raw, original, day):
        print(f"   {path.name}: could not patch the file safely; left unchanged", flush=True)
        return first, 0
    return first, applied_total


async def _round(brain, day: dict, todo: list) -> int:
    prompt = "\n\n".join(f"{n}. Question: {v['stem']}\nOptions: {json.dumps(v['options'], ensure_ascii=False)}\nCorrect option: {json.dumps(v['answer'], ensure_ascii=False)}" for n, (g, v) in enumerate(todo, 1))
    data = await _ask(brain, REWRITE_SYSTEM, prompt, max_tokens=3000)
    proposals = {int(i["n"]): i["options"] for i in data.get("items", []) if "n" in i and "options" in i}
    candidates = {n: proposals[n] for n, (g, v) in enumerate(todo, 1) if n in proposals and valid_rewrite(v, proposals[n])}
    if not candidates:
        return 0
    # blind check: answer the rewritten questions without the key
    lines = []
    for n in candidates:
        g, v = todo[n - 1]
        passage = f"Passage: {v.get('passage') or ''} | (recording) {v.get('audio_script') or ''}\n" if (v.get("passage") or v.get("audio_script")) else ""
        lines.append(f"{n}. {passage}Question: {v['stem']}\nOptions: {json.dumps(candidates[n], ensure_ascii=False)}")
    blind = await _ask(brain, VERIFY_SYSTEM, "\n\n".join(lines), max_tokens=1500)
    answers = {str(k): str(a).strip().lower() for k, a in blind.get("answers", {}).items()}
    applied = 0
    for n, new_opts in candidates.items():
        g, v = todo[n - 1]
        if answers.get(str(n), "") == v["answer"].strip().lower():
            v["options"] = new_opts
            applied += 1
    return applied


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
    total_flagged = total_fixed = 0
    for f in files:
        try:
            n, fixed = await with_quota_waits(lambda: process_day(brain, f, write=not args.dry_run), f.name)
        except Exception as e:  # noqa: BLE001 - stop cleanly (the daily free quota is used up); run again later
            print(f"stopped at {f.name}: {type(e).__name__}: {str(e)[:160]}")
            break
        if n:
            print(f"{f.name}: {n} flagged, {fixed} rewritten and confirmed by the blind check", flush=True)
        total_flagged += n
        total_fixed += fixed
        if n:
            await asyncio.sleep(12)  # stay inside the per-minute token budget
    print(f"flagged {total_flagged}, fixed {total_fixed}" + (" (dry run: nothing written)" if args.dry_run else ""))


if __name__ == "__main__":
    asyncio.run(main())
