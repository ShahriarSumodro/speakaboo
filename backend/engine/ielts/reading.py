"""
IELTS Reading Engine (Academic & General Training, 40 Questions, 60 Minutes).

Supports all 14 official IELTS Reading question types:
TFNG, YNNG, matching headings, matching information, matching features,
matching sentence endings, multiple choice, summary/note/table/flow-chart/
sentence/diagram-label completion, and short answer.
Every graded item links to the exact proving sentence in the passage.
"""

import json
from pathlib import Path
import re
from typing import Any, Optional

from backend.engine.ielts.band import convert_raw_score_to_band


READING_DATA_DIR = Path(__file__).resolve().parents[2] / "content" / "practice" / "reading"


def list_reading_tests(exam_type: Optional[str] = None) -> list[dict[str, Any]]:
    """List Academic & General 40-question Reading papers."""
    if not READING_DATA_DIR.exists():
        return []
    out = []
    for path in sorted(READING_DATA_DIR.glob("read_*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        ex = data.get("exam_type", "ielts_academic")
        if exam_type:
            want_gen = "general" in exam_type.lower()
            is_gen = "general" in ex.lower()
            if want_gen != is_gen:
                continue
        total_q = sum(len(p.get("questions", [])) for p in data.get("passages", []))
        out.append({
            "id": data["id"],
            "exam_type": ex,
            "title": data["title"],
            "bangla_title": data.get("bangla_title", ""),
            "duration_minutes": int(data.get("duration_minutes", 60)),
            "passages_count": len(data.get("passages", [])),
            "question_count": total_q,
        })
    return out


def load_reading_test(test_id: str, include_answers: bool = False) -> Optional[dict[str, Any]]:
    """Load one complete 3-passage/section, 40-question Reading test."""
    path = READING_DATA_DIR / f"{test_id}.json"
    if not path.exists():
        return None
    raw = json.loads(path.read_text(encoding="utf-8"))

    passages_out = []
    for p in raw.get("passages", []):
        qs_out = []
        for q in p.get("questions", []):
            item = {
                "id": q["id"],
                "number": q["number"],
                "type": q["type"],
                "prompt": q["prompt"],
                "options": q.get("options", []),
            }
            if include_answers:
                item["answer"] = q["answer"]
                item["proving_sentence"] = q.get("proving_sentence", "")
                item["explanation"] = q.get("explanation", "")
            qs_out.append(item)

        passages_out.append({
            "id": p["id"],
            "passage_number": p["passage_number"],
            "title": p["title"],
            "paragraphs": p.get("paragraphs", []),
            "questions": qs_out,
        })

    return {
        "id": raw["id"],
        "exam_type": raw.get("exam_type", "ielts_academic"),
        "title": raw["title"],
        "bangla_title": raw.get("bangla_title", ""),
        "duration_minutes": int(raw.get("duration_minutes", 60)),
        "passages": passages_out,
    }


def _norm_reading_answer(val: str) -> str:
    cleaned = val.strip().lower()
    cleaned = re.sub(r"[^\w\s:%.-]", "", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def grade_reading_submission(test_id: str, answers: dict[str, str]) -> dict[str, Any]:
    """Grade up to 40 Reading questions and return approximate Academic/General band + proving sentences."""
    path = READING_DATA_DIR / f"{test_id}.json"
    if not path.exists():
        raise ValueError(f"Unknown reading test: {test_id}")
    raw = json.loads(path.read_text(encoding="utf-8"))
    exam_type = raw.get("exam_type", "ielts_academic")

    total = 0
    correct = 0
    by_type: dict[str, dict[str, int]] = {}
    results = []

    for p in raw.get("passages", []):
        for q in p.get("questions", []):
            total += 1
            qid = q["id"]
            qtype = q["type"]
            by_type.setdefault(qtype, {"correct": 0, "total": 0})
            by_type[qtype]["total"] += 1

            user_ans = (answers.get(qid) or "").strip()
            accepted = {_norm_reading_answer(str(q["answer"]))}
            for var in q.get("accepted_variants", []):
                accepted.add(_norm_reading_answer(str(var)))

            is_ok = bool(user_ans) and _norm_reading_answer(user_ans) in accepted
            if is_ok:
                correct += 1
                by_type[qtype]["correct"] += 1

            results.append({
                "id": qid,
                "number": q["number"],
                "passage_id": p["id"],
                "passage_number": p["passage_number"],
                "type": qtype,
                "prompt": q["prompt"],
                "user_answer": user_ans,
                "expected_answer": q["answer"],
                "correct": is_ok,
                "proving_sentence": q.get("proving_sentence", ""),
                "explanation": q.get("explanation", ""),
            })

    conv = convert_raw_score_to_band(correct, max(1, total), skill="reading", exam_type=exam_type)
    return {
        "test_id": test_id,
        "exam_type": exam_type,
        "title": raw["title"],
        "correct_count": correct,
        "total_questions": total,
        "approximate_band": conv.approximate_band,
        "band_low": conv.band_low,
        "band_high": conv.band_high,
        "range_label": conv.range_label,
        "is_approximate": True,
        "disclaimer": conv.disclaimer,
        "by_question_type": by_type,
        "question_results": results,
    }
