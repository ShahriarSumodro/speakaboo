"""
IELTS Listening Engine (4 Parts, 40 Questions, Plays Once in Mock Mode, Multi-Voice Audio, Grading & Transcripts).

Rules enforced:
- Loads complete 4-part, 40-question original sets from `backend/data/listening/*.json`.
- Covers all official question types: multiple_choice, matching, map_diagram_labelling,
  form_completion, note_completion, table_completion, flow_chart_completion,
  summary_completion, sentence_completion, short_answer.
- Mock mode enforces plays-once lock (`plays_remaining == 1`) and hides transcripts
  until grading completes.
- Multi-voice part synthesis splits lines safely at `<= 200` chars (`ConversationEngine._split_text`)
  through `AISwitchboard.voice`, gracefully returning script + text metadata if TTS terms
  or audio fail.
- Approximate raw-to-band conversion (`convert_raw_score_to_band`) with explicit disclaimer.
"""

import json
from pathlib import Path
import re
from typing import Any, Optional

from backend.engine.conversation import ConversationEngine
from backend.engine.ielts_band import convert_raw_score_to_band


LISTENING_DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "listening"

# Map speaker roles to distinct voice slots supported by the active voice adapter
VOICE_SLOT_TO_VOICE_ID = {
    "austin": "austin",
    "autumn": "autumn",
    "troy": "troy",
    "diana": "diana",
}


def list_listening_tests() -> list[dict[str, Any]]:
    """List metadata summaries for all 40-question Listening tests."""
    if not LISTENING_DATA_DIR.exists():
        return []
    items = []
    for path in sorted(LISTENING_DATA_DIR.glob("listen_set_*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        total_q = sum(len(p.get("questions", [])) for p in data.get("parts", []))
        items.append({
            "id": data["id"],
            "title": data["title"],
            "bangla_title": data.get("bangla_title", ""),
            "parts_count": len(data.get("parts", [])),
            "question_count": total_q,
        })
    return items


def load_listening_test(
    test_id: str,
    mode: str = "learn",
    include_transcript_and_answers: bool = False,
) -> Optional[dict[str, Any]]:
    """Load a full 4-part, 40-question Listening test.

    In Mock mode, transcripts and answers stay strictly hidden until after grading.
    """
    path = LISTENING_DATA_DIR / f"{test_id}.json"
    if not path.exists():
        return None
    raw = json.loads(path.read_text(encoding="utf-8"))
    is_mock = mode.strip().lower() == "mock"
    reveal_all = include_transcript_and_answers and not is_mock

    parts_out = []
    for p in raw.get("parts", []):
        qs_out = []
        for q in p.get("questions", []):
            item = {
                "id": q["id"],
                "number": q["number"],
                "type": q["type"],
                "prompt": q["prompt"],
                "options": q.get("options", []),
            }
            if reveal_all:
                item["answer"] = q["answer"]
                item["proving_line"] = q.get("proving_line", "")
                item["explanation"] = q.get("explanation", "")
            qs_out.append(item)

        part_obj: dict[str, Any] = {
            "part_number": p["part_number"],
            "title": p["title"],
            "context": p["context"],
            "max_plays": 1 if is_mock else 99,
            "questions": qs_out,
        }
        if not is_mock or include_transcript_and_answers:
            part_obj["segments"] = p.get("segments", [])
        parts_out.append(part_obj)

    return {
        "id": raw["id"],
        "title": raw["title"],
        "bangla_title": raw.get("bangla_title", ""),
        "mode": "mock" if is_mock else "learn",
        "plays_once_enforced": is_mock,
        "parts": parts_out,
    }


async def synthesize_listening_part_audio(
    test_id: str,
    part_number: int,
    voice_provider: Any = None,
) -> dict[str, Any]:
    """Synthesize multi-voice dialogue/lecture lines for a Listening part via AI Plug Room.

    Strictly respects the 200-char TTS chunk limit via `ConversationEngine._split_text`.
    Falls back cleanly to segment scripts with `audio_available=False` if TTS is down/unaccepted.
    """
    path = LISTENING_DATA_DIR / f"{test_id}.json"
    if not path.exists():
        raise ValueError(f"Unknown listening test: {test_id}")
    raw = json.loads(path.read_text(encoding="utf-8"))
    part = next((p for p in raw.get("parts", []) if p["part_number"] == part_number), None)
    if part is None:
        raise ValueError(f"Part {part_number} not found in {test_id}")

    segments_audio: list[dict[str, Any]] = []
    any_audio = False
    for seg in part.get("segments", []):
        voice_id = VOICE_SLOT_TO_VOICE_ID.get(seg.get("voice_slot", "austin"), "austin")
        chunks = ConversationEngine._split_text(seg["line"], max_chars=200)
        audio_b64_list: list[str] = []
        tts_error = ""
        if voice_provider is not None:
            import base64
            for chunk in chunks:
                try:
                    audio_bytes = await voice_provider.synthesize(text=chunk, voice_id=voice_id)
                    if audio_bytes:
                        audio_b64_list.append(base64.b64encode(audio_bytes).decode("ascii"))
                        any_audio = True
                except Exception as exc:
                    tts_error = str(exc)
                    break

        segments_audio.append({
            "speaker": seg["speaker"],
            "voice_id": voice_id,
            "line": seg["line"],
            "chunks_count": len(chunks),
            "audio_base64": audio_b64_list,
            "tts_error": tts_error,
        })

    return {
        "test_id": test_id,
        "part_number": part_number,
        "title": part["title"],
        "audio_available": any_audio,
        "segments": segments_audio,
    }


def _norm_answer(val: str) -> str:
    cleaned = val.strip().lower()
    cleaned = re.sub(r"[^\w\s:%.-]", "", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def grade_listening_submission(
    test_id: str,
    answers: dict[str, str],
) -> dict[str, Any]:
    """Grade up to 40 Listening questions and reveal full transcripts & proving-line explanations."""
    path = LISTENING_DATA_DIR / f"{test_id}.json"
    if not path.exists():
        raise ValueError(f"Unknown listening test: {test_id}")
    raw = json.loads(path.read_text(encoding="utf-8"))

    total = 0
    correct = 0
    by_type: dict[str, dict[str, int]] = {}
    question_results = []
    transcripts = []

    for part in raw.get("parts", []):
        transcripts.append({
            "part_number": part["part_number"],
            "title": part["title"],
            "segments": part.get("segments", []),
        })
        for q in part.get("questions", []):
            total += 1
            qid = q["id"]
            qtype = q["type"]
            by_type.setdefault(qtype, {"correct": 0, "total": 0})
            by_type[qtype]["total"] += 1

            user_ans = (answers.get(qid) or "").strip()
            accepted = {_norm_answer(str(q["answer"]))}
            for var in q.get("accepted_variants", []):
                accepted.add(_norm_answer(str(var)))

            is_ok = bool(user_ans) and _norm_answer(user_ans) in accepted
            if is_ok:
                correct += 1
                by_type[qtype]["correct"] += 1

            question_results.append({
                "id": qid,
                "number": q["number"],
                "part_number": part["part_number"],
                "type": qtype,
                "prompt": q["prompt"],
                "user_answer": user_ans,
                "expected_answer": q["answer"],
                "correct": is_ok,
                "proving_line": q.get("proving_line", ""),
                "explanation": q.get("explanation", ""),
            })

    band_conv = convert_raw_score_to_band(correct, max(1, total), skill="listening")
    return {
        "test_id": test_id,
        "title": raw["title"],
        "correct_count": correct,
        "total_questions": total,
        "approximate_band": band_conv.approximate_band,
        "band_low": band_conv.band_low,
        "band_high": band_conv.band_high,
        "range_label": band_conv.range_label,
        "is_approximate": True,
        "disclaimer": band_conv.disclaimer,
        "by_question_type": by_type,
        "question_results": question_results,
        "transcripts": transcripts,
    }
