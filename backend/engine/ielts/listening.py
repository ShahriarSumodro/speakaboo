"""
IELTS Listening Engine (4 Parts, 40 Questions, Plays Once in Mock Mode, Multi-Voice Audio, Grading & Transcripts).

Rules enforced:
- Loads complete 4-part, 40-question original sets from `backend/content/practice/listening/*.json`.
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
import os
from pathlib import Path
import re
import struct
from typing import Any, Optional

from backend.engine.talk.conversation import ConversationEngine
from backend.engine.ielts.band import convert_raw_score_to_band


LISTENING_DATA_DIR = Path(__file__).resolve().parents[2] / "content" / "practice" / "listening"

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


def listening_audio_dir() -> Path:
    """Where finished Listening WAV files live (override with LISTENING_AUDIO_DIR)."""
    override = os.environ.get("LISTENING_AUDIO_DIR")
    return Path(override) if override else Path(__file__).resolve().parents[2] / "audio" / "listening"


def listening_audio_path(test_id: str, part_number: int) -> Path:
    if not re.fullmatch(r"[a-z0-9_\-]+", test_id):
        raise ValueError(f"Invalid listening test id: {test_id}")
    return listening_audio_dir() / f"{test_id}_part{int(part_number)}.wav"


def _parse_wav(data: bytes) -> tuple[tuple[int, int, int], bytes]:
    """Return ((channels, rate, bits), pcm). Tolerates streaming headers whose sizes are 0xFFFFFFFF."""
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise ValueError("TTS did not return a WAV file")
    pos, fmt = 12, None
    while pos + 8 <= len(data):
        cid, size = data[pos : pos + 4], struct.unpack("<I", data[pos + 4 : pos + 8])[0]
        body = pos + 8
        if cid == b"fmt ":
            channels, rate = struct.unpack("<HI", data[body + 2 : body + 8])
            bits = struct.unpack("<H", data[body + 14 : body + 16])[0]
            fmt = (channels, rate, bits)
        elif cid == b"data":
            if fmt is None:
                raise ValueError("WAV data chunk before fmt chunk")
            end = len(data) if size == 0xFFFFFFFF or body + size > len(data) else body + size
            return fmt, data[body:end]
        pos = body + size + (size & 1)
    raise ValueError("WAV has no data chunk")


def _join_wavs(parts: list[bytes], gap_seconds: float = 0.6) -> bytes:
    fmt0: Optional[tuple[int, int, int]] = None
    pcm_all = bytearray()
    for raw in parts:
        fmt, pcm = _parse_wav(raw)
        if fmt0 is None:
            fmt0 = fmt
        elif fmt != fmt0:
            raise ValueError(f"Inconsistent WAV formats: {fmt0} vs {fmt}")
        pcm_all += pcm
        channels, rate, bits = fmt
        pcm_all += b"\x00" * (int(rate * gap_seconds) * channels * bits // 8)
    assert fmt0 is not None
    channels, rate, bits = fmt0
    header = b"RIFF" + struct.pack("<I", 36 + len(pcm_all)) + b"WAVE"
    header += b"fmt " + struct.pack("<IHHIIHH", 16, 1, channels, rate, rate * channels * bits // 8, channels * bits // 8, bits)
    return header + b"data" + struct.pack("<I", len(pcm_all)) + bytes(pcm_all)


async def build_listening_part_audio(
    test_id: str,
    part_number: int,
    voice_provider: Any,
    on_wait: Optional[Any] = None,
    force: bool = False,
) -> Path:
    """Synthesize one Listening part ONCE (multi-voice) and store it as a WAV file.

    Strictly respects the 200-char TTS chunk limit via `ConversationEngine._split_text`.
    Raises on any TTS failure: a half-built exam recording is never saved.
    """
    out = listening_audio_path(test_id, part_number)
    if out.exists() and not force:
        return out
    path = LISTENING_DATA_DIR / f"{test_id}.json"
    if not path.exists():
        raise ValueError(f"Unknown listening test: {test_id}")
    raw = json.loads(path.read_text(encoding="utf-8"))
    part = next((p for p in raw.get("parts", []) if p["part_number"] == part_number), None)
    if part is None:
        raise ValueError(f"Part {part_number} not found in {test_id}")

    wavs: list[bytes] = []
    for seg in part.get("segments", []):
        voice_id = VOICE_SLOT_TO_VOICE_ID.get(seg.get("voice_slot", "austin"), "austin")
        for chunk in ConversationEngine._split_text(seg["line"], max_chars=200):
            result = await voice_provider.synthesize(text=chunk, voice_id=voice_id)
            wavs.append(result.audio)
    if not wavs:
        raise ValueError(f"{test_id} part {part_number} has no segments to speak")
    joined = _join_wavs(wavs)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    tmp.write_bytes(joined)
    tmp.replace(out)
    return out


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
