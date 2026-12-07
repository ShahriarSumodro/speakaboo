"""Live scoring eval: runs eval/test_samples.json (+ a gibberish-vs-simple trap) through the REAL brain.

Usage:  python eval/run_live_eval.py        (needs GROQ_API_KEY in .env, TEST_MODE unset/false)
Prints each tier's band and whether weak < middle < strong holds. Costs a few cents of API.
"""

import asyncio
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["TEST_MODE"] = "false"

from backend.engine.ielts_speaking import evaluate_speaking_attempt  # noqa: E402
from backend.engine.ielts_writing import WRITING_TASKS, evaluate_writing_submission  # noqa: E402
from backend.providers.registry import get_ai_switchboard  # noqa: E402

TRAP_GIBBERISH = (
    "Furthermore, technological globalisation which are consequentially transforming educational infrastructure, "
    "although governments whereas considerable investments because internationally, which demonstrates substantial "
    "transformation. Moreover, contemporary universities whereas significantly unprecedented opportunities, since "
    "environmental sustainability which fundamentally government responsibility although economically challenging "
    "circumstances. "
) * 4 + "In conclusion, therefore consequently municipal authorities which unemployment although nevertheless."
TRAP_SIMPLE = (
    "Some people think the government should pay for university. I agree with this idea for two reasons. First, "
    "education helps the whole country. When more people study, they get better jobs and pay more tax.\n\n"
    "Second, poor students cannot pay high fees. If the government pays, these students can study too. This is "
    "fair for everyone. My cousin could not go to university because his family had no money.\n\n"
    "However, some people say this costs too much. It is true that it is expensive. But I think the benefits are "
    "bigger than the costs. Countries like Germany do this and it works well.\n\n"
    "In conclusion, I believe free university is a good idea because it helps people and the country."
)


REPEATS = int(os.environ.get('EVAL_REPEATS', '2'))
PAUSE = float(os.environ.get('EVAL_PAUSE', '8'))  # free-tier tokens/minute limit


async def paced(coro):
    await asyncio.sleep(PAUSE)
    return await coro


def mid(r):
    return (r["band_low"] + r["band_high"]) / 2


async def main() -> int:
    brain = get_ai_switchboard().brain
    samples = json.loads((ROOT / "eval" / "test_samples.json").read_text(encoding="utf-8"))
    failures = 0
    for key in ("writing_task1", "writing_task2"):
        sec = samples[key]
        res = {}
        for tier in ("weak", "middle", "strong"):
            runs = [mid(await paced(evaluate_writing_submission(sec["task_id"], sec[tier], brain_provider=brain))) for _ in range(REPEATS)]
            res[tier] = runs
            print(f"{key:15s} {tier:7s} {runs}")
        ok = max(res["weak"]) < min(res["middle"]) and max(res["middle"]) < min(res["strong"])
        print(f"  ordering weak<middle<strong: {'OK' if ok else 'FAIL'}")
        failures += not ok
    sp = samples["speaking_part2"]
    res = {}
    for tier in ("weak", "middle", "strong"):
        runs = [mid(await paced(evaluate_speaking_attempt(sp[tier], part="part2", prompt=sp.get("prompt", ""), duration_seconds=100, brain_provider=brain))) for _ in range(REPEATS)]
        res[tier] = runs
        print(f"speaking_part2  {tier:7s} {runs}")
    ok = max(res["weak"]) < min(res["middle"]) and max(res["middle"]) < min(res["strong"])
    print(f"  ordering weak<middle<strong: {'OK' if ok else 'FAIL'}")
    failures += not ok

    t2 = next(t for t in WRITING_TASKS if t["task_number"] == 2)
    bad = await paced(evaluate_writing_submission(t2["id"], TRAP_GIBBERISH, brain_provider=brain))
    good = await paced(evaluate_writing_submission(t2["id"], TRAP_SIMPLE, brain_provider=brain))
    print("TRAP gibberish:", bad.get("range_label"), "| simple correct:", good.get("range_label"))
    trap_ok = bad.get("sufficient_evidence") is False or mid(bad) <= mid(good)
    print(f"  gibberish must NOT outscore simple correct essay: {'OK' if trap_ok else 'FAIL'}")
    failures += not trap_ok
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
