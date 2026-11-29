"""
P4-01: Automated Content Loop Audit across every authored IELTS item in Speakaboo.

Verifies Section 2 Hard Rules & Section 6 Content Loop:
1. Originality: zero copyrighted publisher strings or sitcom/Dwight leftovers.
2. Answer uniqueness & provability: every Listening (160 Qs) and Reading (320 Qs)
   question has a single clear answer key, unique question ID, distinct options
   when MCQ, and verifiable evidence words inside its script/passage.
3. Natural English + genuine Bangla help across Book, Writing, Speaking & Characters.
4. Honesty: zero AI-written items falsely stamped 'teacher_checked'.
"""

import json
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from backend.engine.characters import list_characters
from backend.engine.ielts_book import BOOK_LESSONS, PRONUNCIATION_LADDER, VOCAB_LOOPS
from backend.engine.ielts_reading import grade_reading_submission
from backend.engine.ielts_listening import grade_listening_submission
from backend.engine.ielts_speaking import READ_ALOUD_SCRIPTS, SPEAKING_SETS
from backend.engine.ielts_writing import WRITING_TASKS

DATA_ROOT = Path(__file__).resolve().parent.parent / "data"
FORBIDDEN_COPY = ("cambridge ielts", "barron's", "collins cobuild", "official ielts practice", "dwight schrute", "rule_farmer")
BANGLA_RE = re.compile(r"[\u0980-\u09FF]")


def _assert_original(text: str, ctx: str) -> None:
    low = text.lower()
    for term in FORBIDDEN_COPY:
        assert term not in low, f"Forbidden copyright/placeholder '{term}' found in {ctx}"


def _token_overlap(snippet: str, haystack: str) -> float:
    s_toks = set(re.findall(r"[a-z0-9]{3,}", snippet.lower()))
    h_toks = set(re.findall(r"[a-z0-9]{3,}", haystack.lower()))
    if not s_toks:
        return 1.0
    return len(s_toks & h_toks) / len(s_toks)


def test_p4_01_content_loop_audit_listening_papers():
    paths = sorted((DATA_ROOT / "listening").glob("listen_set_*.json"))
    assert len(paths) >= 4
    total_q = 0
    for path in paths:
        paper = json.loads(path.read_text(encoding="utf-8"))
        assert BANGLA_RE.search(paper.get("bangla_title", "")), f"{path.name} missing Bangla title"
        assert paper.get("review_status", "ai_checked") != "teacher_checked"

        parts = paper.get("parts", [])
        assert len(parts) == 4
        seen_ids = set()
        for part in parts:
            script_text = " ".join(seg["line"] for seg in part.get("segments", []))
            _assert_original(script_text, f"{path.name} part {part['part_number']}")
            for q in part.get("questions", []):
                total_q += 1
                assert q["id"] not in seen_ids
                seen_ids.add(q["id"])
                assert str(q["answer"]).strip(), f"Empty answer in {q['id']}"
                _assert_original(q["prompt"], q["id"])
                opts = q.get("options", [])
                if opts:
                    assert len(opts) == len(set(opts)), f"Duplicate options in {q['id']}"
                proving = q.get("proving_line", "")
                assert len(proving.strip()) >= 10, f"Missing proving_line in {q['id']}"
                assert _token_overlap(proving, script_text) >= 0.75, f"Proving line mismatch in {q['id']}"

        # Also prove perfect submission grades strictly to Band 9.0
        perfect_ans = {q["id"]: str(q["answer"]) for part in parts for q in part["questions"]}
        rep = grade_listening_submission(paper["id"], perfect_ans)
        assert rep["correct_count"] == 40
        assert rep["approximate_band"] == 9.0

    assert total_q == 160


def test_p4_01_content_loop_audit_reading_papers():
    acad_paths = sorted((DATA_ROOT / "reading").glob("read_acad_*.json"))
    gen_paths = sorted((DATA_ROOT / "reading").glob("read_gen_*.json"))
    assert len(acad_paths) >= 4
    assert len(gen_paths) >= 4

    total_q = 0
    for path in acad_paths + gen_paths:
        paper = json.loads(path.read_text(encoding="utf-8"))
        assert BANGLA_RE.search(paper.get("bangla_title", "")), f"{path.name} missing Bangla title"
        assert paper.get("review_status", "ai_checked") != "teacher_checked"

        passages = paper.get("passages", [])
        assert len(passages) == 3
        seen_ids = set()
        for p in passages:
            passage_text = " ".join(p.get("paragraphs", []))
            _assert_original(passage_text, f"{path.name} P{p['passage_number']}")
            for q in p.get("questions", []):
                total_q += 1
                assert q["id"] not in seen_ids
                seen_ids.add(q["id"])
                assert str(q["answer"]).strip(), f"Empty answer in {q['id']}"
                _assert_original(q["prompt"], q["id"])
                opts = q.get("options", [])
                if opts:
                    assert len(opts) == len(set(opts)), f"Duplicate options in {q['id']}"
                proving = q.get("proving_sentence", "")
                assert len(proving.strip()) >= 10, f"Missing proving_sentence in {q['id']}"
                assert _token_overlap(proving, passage_text) >= 0.70, f"Proving sentence mismatch in {q['id']}"

        perfect_ans = {q["id"]: str(q["answer"]) for p in passages for q in p["questions"]}
        rep = grade_reading_submission(paper["id"], perfect_ans)
        assert rep["correct_count"] == 40
        assert rep["approximate_band"] == 9.0

    assert total_q == 320


def test_p4_01_content_loop_audit_writing_speaking_book_and_characters():
    acad_t1 = [t for t in WRITING_TASKS if t["exam_type"] == "ielts_academic" and t["task_number"] == 1]
    gen_t1 = [t for t in WRITING_TASKS if t["exam_type"] == "ielts_general" and t["task_number"] == 1]
    acad_t2 = [t for t in WRITING_TASKS if t["exam_type"] == "ielts_academic" and t["task_number"] == 2]
    gen_t2 = [t for t in WRITING_TASKS if t["exam_type"] == "ielts_general" and t["task_number"] == 2]
    assert len(acad_t1) >= 4
    assert len(gen_t1) >= 4
    assert len(acad_t2) >= 4
    assert len(gen_t2) >= 4

    for t in WRITING_TASKS:
        _assert_original(t["prompt"] + " " + t["band8_sample"], t["id"])
        assert BANGLA_RE.search(t["bangla_hint"]), f"{t['id']} missing Bangla hint"
        assert len(t["band8_sample"].split()) >= t["min_words"], (
            f"{t['id']} band8_sample below IELTS min_words ({len(t['band8_sample'].split())} < {t['min_words']})"
        )

    assert len(SPEAKING_SETS) >= 4
    for s in SPEAKING_SETS:
        _assert_original(s["part2"]["topic"], s["id"])
        assert BANGLA_RE.search(s["bangla_summary"])
        assert len(s["part1"]) >= 4 and len(s["part3"]) >= 4

    for ra in READ_ALOUD_SCRIPTS:
        _assert_original(ra["text"], ra["id"])
        assert BANGLA_RE.search(ra["bangla_tip"])

    for lesson in BOOK_LESSONS:
        assert lesson.get("review_status") != "teacher_checked"
        assert BANGLA_RE.search(lesson["bangla_summary"])
        assert len(lesson["strategy"]) >= 2

    for loop in VOCAB_LOOPS:
        assert len(loop["words"]) == 5
        assert BANGLA_RE.search(loop["story_bn"])
        for w in loop["words"]:
            assert BANGLA_RE.search(w["meaning_bn"])

    assert len(PRONUNCIATION_LADDER) == 6

    for ch in list_characters(include_mascot=True):
        _assert_original(ch.persona_prompt + " " + ch.description, ch.id)
        assert BANGLA_RE.search(ch.bangla_greeting)
        assert "can make mistakes" in ch.ai_disclaimer.lower()
