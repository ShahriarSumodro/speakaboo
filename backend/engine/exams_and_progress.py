"""
Speakaboo Exams, Question Bank, Bookmarks, Mistake Queue & Progress Analytics Engine.

Implements:
1. Unified Question Bank with filters (skill, exam_type, question_type, search query),
   including custom studio items added via ContentStore.
2. Section Mocks + at least 4 Full Academic Mocks + 4 Full General Training Mocks.
3. Official IELTS Overall Band Score rounding (`compute_overall_ielts_band`),
   explicit *approximate* conversion labeling on Listening & Reading, and explicit
   honest disclosure when pronunciation scoring is unconnected.
4. "My Mistakes" review queue built from wrong answers across Listening/Reading
   attempts + logged Speaking/Writing errors (`MistakeLog`).
5. Real Progress Analytics broken down by skill, question_type, error_type, time,
   old-vs-new answer comparison, and Asia/Dhaka exam countdown — strictly keeping
   Effort (XP/streak) separate from Skill (Band estimates).
"""

from datetime import datetime
from typing import Any, Optional

from backend.engine.content_store import ContentStore
from backend.engine.ielts_band import compute_overall_ielts_band, format_band_range
from backend.engine.ielts_listening import list_listening_tests, load_listening_test
from backend.engine.ielts_reading import list_reading_tests, load_reading_test
from backend.engine.ielts_speaking import get_speaking_sets
from backend.engine.ielts_writing import WRITING_TASKS
from backend.repositories.sqlite_repo import dhaka_today


# 4 Complete Academic + 4 Complete General Full Mocks referencing distinct papers
FULL_MOCK_SETS: list[dict[str, Any]] = [
    {
        "id": "mock_acad_1",
        "exam_type": "ielts_academic",
        "title": "Academic Full Mock 1: Coastal Power & Urban Transit",
        "bangla_title": "একাডেমিক ফুল মক ১",
        "listening_test_id": "listen_set_1",
        "reading_test_id": "read_acad_1",
        "writing_task1_id": "wt1_acad_chart",
        "writing_task2_id": "wt2_urban_housing_parks",
        "speaking_set_id": "spk_work_study_habits",
        "review_status": "ai_checked",
    },
    {
        "id": "mock_acad_2",
        "exam_type": "ielts_academic",
        "title": "Academic Full Mock 2: Clinic Solar Water & University Internships",
        "bangla_title": "একাডেমিক ফুল মক ২",
        "listening_test_id": "listen_set_2",
        "reading_test_id": "read_acad_2",
        "writing_task1_id": "wt1_acad_process",
        "writing_task2_id": "wt2_acad_university_practical",
        "speaking_set_id": "spk_city_community",
        "review_status": "ai_checked",
    },
    {
        "id": "mock_acad_3",
        "exam_type": "ielts_academic",
        "title": "Academic Full Mock 3: Harbor Redevelopment & Digital Seminars",
        "bangla_title": "একাডেমিক ফুল মক ৩",
        "listening_test_id": "listen_set_3",
        "reading_test_id": "read_acad_3",
        "writing_task1_id": "wt1_acad_map",
        "writing_task2_id": "wt2_acad_remote_mentorship",
        "speaking_set_id": "spk_tech_communication",
        "review_status": "ai_checked",
    },
    {
        "id": "mock_acad_4",
        "exam_type": "ielts_academic",
        "title": "Academic Full Mock 4: Campus Commuters & Civic Archives",
        "bangla_title": "একাডেমিক ফুল মক ৪",
        "listening_test_id": "listen_set_4",
        "reading_test_id": "read_acad_4",
        "writing_task1_id": "wt1_acad_table_line",
        "writing_task2_id": "wt2_acad_public_art_libraries",
        "speaking_set_id": "spk_environment_food",
        "review_status": "ai_checked",
    },
    {
        "id": "mock_gen_1",
        "exam_type": "ielts_general",
        "title": "General Full Mock 1: Evening Lab Schedule & Urban Traffic",
        "bangla_title": "জেনারেল ফুল মক ১",
        "listening_test_id": "listen_set_1",
        "reading_test_id": "read_gen_1",
        "writing_task1_id": "wt1_gen_formal_letter",
        "writing_task2_id": "wt2_traffic_remote_general",
        "speaking_set_id": "spk_work_study_habits",
        "review_status": "ai_checked",
    },
    {
        "id": "mock_gen_2",
        "exam_type": "ielts_general",
        "title": "General Full Mock 2: Library Hours & Adult Skill Classes",
        "bangla_title": "জেনারেল ফুল মক ২",
        "listening_test_id": "listen_set_2",
        "reading_test_id": "read_gen_2",
        "writing_task1_id": "wt1_gen_semi_formal_neighborhood",
        "writing_task2_id": "wt2_gen_weekend_learning",
        "speaking_set_id": "spk_city_community",
        "review_status": "ai_checked",
    },
    {
        "id": "mock_gen_3",
        "exam_type": "ielts_general",
        "title": "General Full Mock 3: Visiting Friend & Corner Shops vs Chains",
        "bangla_title": "জেনারেল ফুল মক ৩",
        "listening_test_id": "listen_set_3",
        "reading_test_id": "read_gen_3",
        "writing_task1_id": "wt1_gen_informal_friend",
        "writing_task2_id": "wt2_gen_local_markets_supermarkets",
        "speaking_set_id": "spk_tech_communication",
        "review_status": "ai_checked",
    },
    {
        "id": "mock_gen_4",
        "exam_type": "ielts_general",
        "title": "General Full Mock 4: Locker Notice & Community Volunteering",
        "bangla_title": "জেনারেল ফুল মক ৪",
        "listening_test_id": "listen_set_4",
        "reading_test_id": "read_gen_4",
        "writing_task1_id": "wt1_gen_formal_service_complaint",
        "writing_task2_id": "wt2_gen_volunteer_youth",
        "speaking_set_id": "spk_environment_food",
        "review_status": "ai_checked",
    },
]

FULL_MOCK_MAP = {m["id"]: m for m in FULL_MOCK_SETS}


def list_full_mocks(exam_type: Optional[str] = None) -> list[dict[str, Any]]:
    if not exam_type:
        return [dict(m) for m in FULL_MOCK_SETS]
    ex = exam_type.strip().lower()
    want_gen = "general" in ex
    return [
        dict(m)
        for m in FULL_MOCK_SETS
        if ("general" in m["exam_type"]) == want_gen
    ]


def get_full_mock(mock_id: str) -> Optional[dict[str, Any]]:
    m = FULL_MOCK_MAP.get(mock_id)
    return dict(m) if m else None


def list_section_mocks(exam_type: Optional[str] = None) -> dict[str, list[dict[str, Any]]]:
    """Return all individual Section Mocks across Listening, Reading, Writing, and Speaking."""
    ex = (exam_type or "ielts_academic").strip().lower()
    want_gen = "general" in ex
    return {
        "listening": list_listening_tests(),
        "reading": list_reading_tests(exam_type=exam_type),
        "writing": [
            {
                "id": t["id"],
                "exam_type": t["exam_type"],
                "task_number": t["task_number"],
                "visual_type": t["visual_type"],
                "title": t["title"],
                "min_words": t["min_words"],
                "recommended_minutes": t["recommended_minutes"],
            }
            for t in WRITING_TASKS
            if ("general" in t["exam_type"]) == want_gen or t["task_number"] == 2
        ],
        "speaking": [
            {
                "id": s["id"],
                "title": s["title"],
                "theme": s["theme"],
                "part1_count": len(s.get("part1", [])),
                "part3_count": len(s.get("part3", [])),
            }
            for s in get_speaking_sets()
        ],
    }


def list_question_bank(
    skill: Optional[str] = None,
    exam_type: Optional[str] = None,
    question_type: Optional[str] = None,
    query: Optional[str] = None,
    content_store: Optional[ContentStore] = None,
    limit: int = 120,
) -> list[dict[str, Any]]:
    """Build unified Question Bank index dynamically from authored banks + ContentStore items."""
    items: list[dict[str, Any]] = []

    sk_filter = skill.strip().lower() if skill else ""
    ex_filter = exam_type.strip().lower() if exam_type else ""
    qt_filter = question_type.strip().lower() if question_type else ""
    q_filter = query.strip().lower() if query else ""

    if not sk_filter or sk_filter == "listening":
        for meta in list_listening_tests():
            paper = load_listening_test(meta["id"], mode="learn")
            if not paper:
                continue
            for part in paper.get("parts", []):
                for q in part.get("questions", []):
                    items.append({
                        "item_id": f"{meta['id']}::{q['id']}",
                        "paper_id": meta["id"],
                        "skill": "listening",
                        "exam_type": "all_ielts",
                        "question_type": q["type"],
                        "title": f"{meta['title']} • Part {part['part_number']} Q{q['number']}",
                        "prompt": q["prompt"],
                        "review_status": "ai_checked",
                    })

    if not sk_filter or sk_filter == "reading":
        for meta in list_reading_tests(exam_type=exam_type):
            paper = load_reading_test(meta["id"], include_answers=False)
            if not paper:
                continue
            for passage in paper.get("passages", []):
                for q in passage.get("questions", []):
                    items.append({
                        "item_id": f"{meta['id']}::{q['id']}",
                        "paper_id": meta["id"],
                        "skill": "reading",
                        "exam_type": meta["exam_type"],
                        "question_type": q["type"],
                        "title": f"{meta['title']} • Passage {passage['passage_number']} Q{q['number']}",
                        "prompt": q["prompt"],
                        "review_status": "ai_checked",
                    })

    if not sk_filter or sk_filter == "writing":
        for t in WRITING_TASKS:
            q_type = f"task{t['task_number']}_{t['visual_type']}"
            items.append({
                "item_id": t["id"],
                "paper_id": t["id"],
                "skill": "writing",
                "exam_type": t["exam_type"],
                "question_type": q_type,
                "title": t["title"],
                "prompt": t["prompt"],
                "review_status": "ai_checked",
            })

    if not sk_filter or sk_filter == "speaking":
        for s in get_speaking_sets():
            items.append({
                "item_id": f"{s['id']}::part2",
                "paper_id": s["id"],
                "skill": "speaking",
                "exam_type": "all_ielts",
                "question_type": "cue_card_part1_2_3",
                "title": s["title"],
                "prompt": s["part2"]["topic"],
                "review_status": "ai_checked",
            })

    # Include teacher/author items created in Content Studio
    if content_store is not None:
        for c in content_store.list_items():
            items.append({
                "item_id": f"studio::{c.id}",
                "paper_id": c.id,
                "skill": c.kind,
                "exam_type": c.exam_type,
                "question_type": c.skill or "studio_custom",
                "title": c.title,
                "prompt": str(c.payload.get("prompt") or c.payload.get("topic") or c.title),
                "review_status": c.review_status,
            })

    # Apply filters uniformly
    filtered: list[dict[str, Any]] = []
    for it in items:
        if sk_filter and it["skill"].lower() != sk_filter:
            continue
        if ex_filter and it["exam_type"] != "all_ielts":
            if ("general" in ex_filter) != ("general" in it["exam_type"].lower()):
                continue
        if qt_filter and qt_filter not in it["question_type"].lower():
            continue
        if q_filter:
            hay = f"{it['title']} {it['prompt']} {it['question_type']}".lower()
            if q_filter not in hay:
                continue
        filtered.append(it)
        if len(filtered) >= limit:
            break

    return filtered


def evaluate_full_mock_scores(
    mock_id: str,
    listening_band: Optional[float],
    reading_band: Optional[float],
    writing_band: Optional[float],
    speaking_band: Optional[float],
) -> dict[str, Any]:
    """Compute official IELTS Overall Band Score from 4 skills with honest labels."""
    mock = get_full_mock(mock_id)
    if not mock:
        raise ValueError(f"Unknown full mock set: {mock_id}")

    skills = {
        "listening": listening_band,
        "reading": reading_band,
        "writing": writing_band,
        "speaking": speaking_band,
    }
    missing = [k for k, v in skills.items() if v is None or float(v) < 1.0]

    if missing:
        return {
            "mock_id": mock_id,
            "exam_type": mock["exam_type"],
            "title": mock["title"],
            "is_complete": False,
            "missing_sections": missing,
            "listening_band": listening_band,
            "reading_band": reading_band,
            "writing_band": writing_band,
            "speaking_band": speaking_band,
            "raw_average": None,
            "overall_band": None,
            "overall_band_range": None,
            "listening_is_approximate": True,
            "reading_is_approximate": True,
            "pronunciation_scored": False,
            "honest_notice": (
                f"Overall IELTS Band cannot be calculated yet because {', '.join(missing)} "
                "has not been submitted."
            ),
        }

    assert listening_band is not None and reading_band is not None
    assert writing_band is not None and speaking_band is not None
    raw_mean = round((listening_band + reading_band + writing_band + speaking_band) / 4.0, 4)
    overall = compute_overall_ielts_band(listening_band, reading_band, writing_band, speaking_band)
    low, high, range_label = format_band_range(overall, half_width=0.5)

    return {
        "mock_id": mock_id,
        "exam_type": mock["exam_type"],
        "title": mock["title"],
        "is_complete": True,
        "missing_sections": [],
        "listening_band": round(float(listening_band), 1),
        "reading_band": round(float(reading_band), 1),
        "writing_band": round(float(writing_band), 1),
        "speaking_band": round(float(speaking_band), 1),
        "raw_average": raw_mean,
        "overall_band": overall,
        "overall_band_low": low,
        "overall_band_high": high,
        "overall_band_range": range_label,
        "listening_is_approximate": True,
        "reading_is_approximate": True,
        "pronunciation_scored": False,
        "honest_notice": (
            "Practice estimate only (not affiliated with or endorsed by IELTS owners). "
            "Listening & Reading raw conversions are approximate, and Speaking excludes "
            "phoneme pronunciation scoring until a pronunciation provider is connected."
        ),
    }


def build_my_mistakes(
    listening_attempts: list[dict[str, Any]],
    reading_attempts: list[dict[str, Any]],
    mistake_logs: list[Any],
    resolved_keys: set[tuple[str, str]],
) -> list[dict[str, Any]]:
    """Collect real wrong questions across Listening & Reading + logged Writing/Speaking slips."""
    queue: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    for skill_name, attempts, paper_field, prove_field in (
        ("listening", listening_attempts, "test_id", "proving_line"),
        ("reading", reading_attempts, "test_id", "proving_sentence"),
    ):
        for att in attempts:
            paper_id = att.get(paper_field, "")
            items_list = att.get("question_results") or att.get("results") or []
            for item in items_list:
                is_ok = item.get("correct") if "correct" in item else item.get("is_correct", True)
                if is_ok:
                    continue
                qid = str(item.get("id") or item.get("question_id") or "")
                key = (skill_name, qid)
                if not qid or key in seen:
                    continue
                seen.add(key)
                queue.append({
                    "skill": skill_name,
                    "question_id": qid,
                    "paper_id": paper_id,
                    "question_type": item.get("type", ""),
                    "prompt": item.get("prompt", ""),
                    "user_answer": item.get("user_answer", ""),
                    "correct_answer": item.get("expected_answer") or item.get("correct_answer") or "",
                    "proving_detail": item.get(prove_field, "") or item.get("proving_sentence", ""),
                    "resolved": key in resolved_keys,
                })

    for m in mistake_logs:
        qid = f"err_{m.id}"
        key = (m.category or "grammar", qid)
        if key in seen:
            continue
        seen.add(key)
        queue.append({
            "skill": "speaking_or_writing",
            "question_id": qid,
            "paper_id": m.category or "grammar",
            "question_type": m.category or "grammar",
            "prompt": m.explanation or "Fix phrasing slip",
            "user_answer": m.original,
            "correct_answer": m.better,
            "proving_detail": m.explanation or "",
            "resolved": key in resolved_keys or ("speaking_or_writing", qid) in resolved_keys,
        })

    return queue


def build_progress_analytics(
    exam_date: str,
    xp_total: int,
    streak_days: int,
    listening_attempts: list[dict[str, Any]],
    reading_attempts: list[dict[str, Any]],
    writing_attempts: list[dict[str, Any]],
    speaking_attempts: list[dict[str, Any]],
    full_mocks: list[dict[str, Any]],
    mistake_logs: list[Any],
) -> dict[str, Any]:
    """Compute honest IELTS Progress Analytics without mixing XP/streak with Band estimates."""
    # Exam countdown in Asia/Dhaka date
    days_remaining: Optional[int] = None
    today_str = dhaka_today()
    if exam_date:
        try:
            d0 = datetime.strptime(today_str, "%Y-%m-%d").date()
            d1 = datetime.strptime(exam_date, "%Y-%m-%d").date()
            days_remaining = (d1 - d0).days
        except ValueError:
            days_remaining = None

    # Skill averages & timeline + Question-type accuracy across real graded results
    skill_bands: dict[str, list[float]] = {
        "listening": [],
        "reading": [],
        "writing": [],
        "speaking": [],
    }
    qtype_stats: dict[str, dict[str, int]] = {}
    timeline: list[dict[str, Any]] = []

    def _collect_mcq_results(skill_key: str, attempts: list[dict[str, Any]], note: str) -> None:
        for att in attempts:
            band = att.get("approximate_band")
            if isinstance(band, (int, float)) and band >= 1.0:
                skill_bands[skill_key].append(float(band))
                timeline.append({
                    "skill": skill_key,
                    "band_estimate": float(band),
                    "is_approximate": True,
                    "label": att.get("title") or att.get("test_id") or skill_key,
                    "created_at": att.get("created_at", 0.0),
                    "note": note,
                })
            for item in (att.get("question_results") or att.get("results") or []):
                qt = str(item.get("type") or "unknown")
                bucket = qtype_stats.setdefault(qt, {"correct": 0, "total": 0})
                bucket["total"] += 1
                is_ok = item.get("correct") if "correct" in item else item.get("is_correct", False)
                if is_ok:
                    bucket["correct"] += 1

    _collect_mcq_results("listening", listening_attempts, "Approximate 40Q conversion")
    _collect_mcq_results("reading", reading_attempts, "Approximate 40Q conversion")

    def _extract_band(item: dict[str, Any]) -> Optional[float]:
        for k in ("band_estimate", "overall_band_estimate", "estimated_band", "overall_band"):
            val = item.get(k)
            if isinstance(val, (int, float)) and val >= 1.0:
                return float(val)
        low = item.get("band_low")
        high = item.get("band_high")
        if isinstance(low, (int, float)) and isinstance(high, (int, float)) and low >= 1.0:
            return round((float(low) + float(high)) / 2.0, 2)
        return None

    for w in writing_attempts:
        band = _extract_band(w)
        if band is not None:
            skill_bands["writing"].append(band)
            timeline.append({
                "skill": "writing",
                "band_estimate": band,
                "is_approximate": False,
                "label": w.get("task_id", "writing"),
                "created_at": w.get("created_at", 0.0),
                "note": "4-criteria estimate",
            })

    for s in speaking_attempts:
        band = _extract_band(s)
        if band is not None:
            skill_bands["speaking"].append(band)
            timeline.append({
                "skill": "speaking",
                "band_estimate": band,
                "is_approximate": True,
                "label": s.get("set_id", "speaking"),
                "created_at": s.get("created_at", 0.0),
                "note": "Excludes phoneme pronunciation",
            })

    timeline.sort(key=lambda x: float(x.get("created_at") or 0.0))

    by_skill = {}
    for sk, vals in skill_bands.items():
        if vals:
            avg = round(sum(vals) / len(vals), 2)
            by_skill[sk] = {
                "attempts": len(vals),
                "latest_band": vals[0],
                "average_band": avg,
                "is_approximate": sk in ("listening", "reading", "speaking"),
            }
        else:
            by_skill[sk] = {
                "attempts": 0,
                "latest_band": None,
                "average_band": None,
                "is_approximate": sk in ("listening", "reading", "speaking"),
            }

    by_question_type = [
        {
            "question_type": qt,
            "correct": d["correct"],
            "total": d["total"],
            "accuracy_pct": round((d["correct"] / d["total"]) * 100.0, 1) if d["total"] else 0.0,
        }
        for qt, d in sorted(qtype_stats.items())
    ]

    error_counts: dict[str, int] = {}
    for m in mistake_logs:
        cat = m.category or "other"
        error_counts[cat] = error_counts.get(cat, 0) + int(getattr(m, "count", 1) or 1)
    by_error_type = [
        {"error_type": cat, "count": cnt}
        for cat, cnt in sorted(error_counts.items(), key=lambda kv: kv[1], reverse=True)
    ]

    # Old vs. new answers comparison (earliest vs. latest Writing/Speaking on same prompt/set)
    answer_comparisons: list[dict[str, Any]] = []
    by_task: dict[str, list[dict[str, Any]]] = {}
    for w in writing_attempts:
        tid = str(w.get("task_id") or "")
        if tid:
            by_task.setdefault(f"writing:{tid}", []).append(w)
    for key, arr in by_task.items():
        if len(arr) >= 2:
            # list_*_attempts returns newest first
            newest = arr[0]
            oldest = arr[-1]
            answer_comparisons.append({
                "key": key,
                "skill": "writing",
                "old_band": _extract_band(oldest),
                "new_band": _extract_band(newest),
                "old_excerpt": (oldest.get("essay_text") or "")[:160],
                "new_excerpt": (newest.get("essay_text") or "")[:160],
            })

    return {
        "exam_countdown": {
            "today_dhaka": today_str,
            "exam_date": exam_date,
            "days_remaining": days_remaining,
        },
        "effort_metrics": {
            "xp_total": int(xp_total),
            "streak_days": int(streak_days),
            "note": "Effort metric only — XP and streaks measure consistency, never IELTS skill.",
        },
        "band_estimates": {
            "by_skill": by_skill,
            "by_question_type": by_question_type,
            "by_error_type": by_error_type,
            "timeline": timeline,
            "full_mocks_count": len(full_mocks),
            "answer_comparisons": answer_comparisons,
            "pronunciation_scored": False,
            "separation_notice": "Skill estimates measure IELTS performance separately from XP and streaks.",
        },
    }
