"""
P4-02: Scoring Honesty Loop Evaluation Test Suite (`eval/`).

Implements Section 7 checks:
1. Run weak, middle, and strong original answers 3 times each on Writing T1,
   Writing T2, and Speaking Part 2.
2. Assert every repeated run stays consistent within <= 0.5 band spread.
3. Assert monotonic calibration: weak < middle < strong band scores.
4. Assert short, empty, gibberish, and prompt-copied submissions are honestly
   refused (`sufficient_evidence is False`, `band_low is None`).
"""

import asyncio
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from backend.engine.ielts_speaking import evaluate_speaking_attempt
from backend.engine.ielts_writing import evaluate_writing_submission
from backend.providers.registry import get_ai_switchboard

EVAL_PATH = Path(__file__).resolve().parent.parent.parent / "eval" / "test_samples.json"


def _load_eval_samples() -> dict:
    return json.loads(EVAL_PATH.read_text(encoding="utf-8"))


def _mid_band(report: dict) -> float:
    assert report.get("sufficient_evidence") is True, f"Unexpected refusal: {report}"
    return (float(report["band_low"]) + float(report["band_high"])) / 2.0


def test_p4_02_writing_task1_and_task2_consistency_and_ordering():
    samples = _load_eval_samples()
    brain = get_ai_switchboard().brain

    async def _run():
        for section_key in ("writing_task1", "writing_task2"):
            sec = samples[section_key]
            mids: dict[str, list[float]] = {}
            for tier in ("weak", "middle", "strong"):
                runs = []
                for _ in range(3):
                    rep = await evaluate_writing_submission(
                        task_id=sec["task_id"],
                        essay_text=sec[tier],
                        brain_provider=brain,
                    )
                    runs.append(_mid_band(rep))
                spread = max(runs) - min(runs)
                assert spread <= 0.5, f"{section_key}/{tier} unstable across 3 runs: {runs}"
                mids[tier] = runs

            assert max(mids["weak"]) < min(mids["middle"]), f"{section_key} weak >= middle: {mids}"
            assert max(mids["middle"]) < min(mids["strong"]), f"{section_key} middle >= strong: {mids}"

    asyncio.run(_run())


def test_p4_02_speaking_consistency_ordering_and_honest_pronunciation():
    samples = _load_eval_samples()
    brain = get_ai_switchboard().brain
    sec = samples["speaking_part2"]

    async def _run():
        mids: dict[str, list[float]] = {}
        for tier, dur in (("weak", 18.0), ("middle", 45.0), ("strong", 75.0)):
            runs = []
            for _ in range(3):
                rep = await evaluate_speaking_attempt(
                    transcript=sec[tier],
                    part="part2",
                    prompt=sec["prompt"],
                    duration_seconds=dur,
                    brain_provider=brain,
                )
                assert rep["criteria"]["pronunciation"]["scored"] is False
                runs.append(_mid_band(rep))
            spread = max(runs) - min(runs)
            assert spread <= 0.5, f"speaking/{tier} unstable across 3 runs: {runs}"
            mids[tier] = runs

        assert max(mids["weak"]) < min(mids["middle"]), f"speaking weak >= middle: {mids}"
        assert max(mids["middle"]) < min(mids["strong"]), f"speaking middle >= strong: {mids}"

    asyncio.run(_run())


def test_p4_02_adversarial_inputs_honestly_refused():
    samples = _load_eval_samples()
    adv = samples["adversarial"]
    brain = get_ai_switchboard().brain

    async def _run():
        for txt in (adv["empty"], adv["too_short_speaking"]):
            sp = await evaluate_speaking_attempt(transcript=txt, part="part2", duration_seconds=10.0, brain_provider=brain)
            assert sp["sufficient_evidence"] is False
            assert sp["band_low"] is None

        for txt in (adv["empty"], adv["too_short_writing"], adv["gibberish_writing"], adv["copied_prompt_writing"]):
            wr = await evaluate_writing_submission(task_id="wt2_urban_housing_parks", essay_text=txt, brain_provider=brain)
            assert wr["sufficient_evidence"] is False
            assert wr["band_low"] is None

    asyncio.run(_run())
