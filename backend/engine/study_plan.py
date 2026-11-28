"""
Adaptive Study Plan Engine for Speakaboo (v4).

Builds a personalized study roadmap to the user's exam date using Asia/Dhaka dates
and prioritizes today's tasks around weak diagnostic skills and mistake patterns.
"""

from datetime import datetime
from typing import Any, Optional

from backend.repositories.sqlite_repo import dhaka_today


_SKILL_TASKS: dict[str, list[dict[str, Any]]] = {
    "speaking": [
        {
            "id": "today_speaking_part2",
            "skill": "speaking",
            "title": "Speaking Part 2 Cue Card (1m prep + 2m talk)",
            "bangla_hint": "১ মিনিট প্রস্তুতি ও ২ মিনিট একটানা ইংরেজিতে বলার অনুশীলন",
            "minutes": 10,
            "route_hint": "talk",
        },
        {
            "id": "today_speaking_part3",
            "skill": "speaking",
            "title": "Speaking Part 3 Follow-Up Reasoning",
            "bangla_hint": "কারণ ও উদাহরণ দিয়ে মতামত ব্যাখ্যা করার অনুশীলন",
            "minutes": 10,
            "route_hint": "talk",
        },
    ],
    "writing": [
        {
            "id": "today_writing_task2",
            "skill": "writing",
            "title": "Task 2 Thesis & Body Paragraph Drill",
            "bangla_hint": "স্পষ্ট মতামত ও উদাহরণসহ প্যারাগ্রাফ লেখার অনুশীলন",
            "minutes": 15,
            "route_hint": "writing",
        },
        {
            "id": "today_writing_task1",
            "skill": "writing",
            "title": "Task 1 Overview & Key Comparisons",
            "bangla_hint": "চার্ট বা চিঠির মূল সারাংশ সঠিকভাবে লেখা",
            "minutes": 12,
            "route_hint": "writing",
        },
    ],
    "reading": [
        {
            "id": "today_reading_tfng",
            "skill": "reading",
            "title": "Reading: True / False / Not Given Timed Set",
            "bangla_hint": "প্যাসেজ থেকে প্রমাণ বাক্য খুঁজে সঠিক উত্তর যাচাই",
            "minutes": 12,
            "route_hint": "reading",
        },
    ],
    "listening": [
        {
            "id": "today_listening_forms",
            "skill": "listening",
            "title": "Listening: Form & Map Detail Practice",
            "bangla_hint": "মনোযোগ দিয়ে তথ্য ও সংখ্যা শুনে শূন্যস্থান পূরণ",
            "minutes": 10,
            "route_hint": "listening",
        },
    ],
    "vocabulary": [
        {
            "id": "today_vocab_loop",
            "skill": "vocabulary",
            "title": "5-Word Vocabulary Loop + Reuse Drill",
            "bangla_hint": "৫টি নতুন শব্দ, বাংলা অর্থ ও কথায় ব্যবহার",
            "minutes": 8,
            "route_hint": "vocabulary",
        },
    ],
    "grammar": [
        {
            "id": "today_grammar_fix",
            "skill": "grammar",
            "title": "Fix Your Top Recurring Grammar Pattern",
            "bangla_hint": "আপনার নিজের সাধারণ গ্রামার ভুলগুলো সংশোধন",
            "minutes": 8,
            "route_hint": "grammar",
        },
    ],
}


def compute_days_remaining(exam_date: str) -> Optional[int]:
    """Compute non-negative days until exam date in Asia/Dhaka timezone."""
    clean = (exam_date or "").strip()
    if not clean:
        return None
    try:
        target = datetime.strptime(clean[:10], "%Y-%m-%d").date()
        today = datetime.strptime(dhaka_today(), "%Y-%m-%d").date()
        return max(0, (target - today).days)
    except ValueError:
        return None


def generate_study_plan(
    user_id: str,
    exam_type: str = "ielts_academic",
    target_band: float = 8.0,
    exam_date: str = "",
    daily_minutes: int = 30,
    bangla_help_enabled: bool = True,
    diagnostic_result: Optional[dict[str, Any]] = None,
    completed_task_ids: Optional[set[str]] = None,
    mistake_categories: Optional[list[str]] = None,
) -> dict[str, Any]:
    """Build an adaptive Today study plan prioritized by weak skills & exam countdown."""
    today_str = dhaka_today()
    days_left = compute_days_remaining(exam_date)
    budget = max(10, min(180, daily_minutes or 30))
    completed = completed_task_ids or set()
    mistakes = [m for m in (mistake_categories or []) if m]

    if days_left is None:
        phase = "flexible_build"
        phase_label = "Steady Daily Mastery"
    elif days_left <= 14:
        phase = "mock_sprint"
        phase_label = "Final Exam Sprint (Timed Mocks & Fixes)"
    elif days_left <= 35:
        phase = "skill_sharpening"
        phase_label = "Skill Sharpening & Error Reduction"
    else:
        phase = "foundation"
        phase_label = "Foundation & Core Strategy"

    # Determine weak-first skill priority
    weak_skills = []
    skill_ranges: dict[str, str] = {}
    if diagnostic_result:
        weak_skills = list(diagnostic_result.get("weak_skills", []))
        for s_name, s_data in (diagnostic_result.get("skills") or {}).items():
            if s_data.get("range_label"):
                skill_ranges[s_name] = s_data["range_label"]

    priority_order: list[str] = []
    for sk in weak_skills:
        if sk in _SKILL_TASKS and sk not in priority_order:
            priority_order.append(sk)
    for default_sk in ("speaking", "writing", "reading", "listening"):
        if default_sk not in priority_order:
            priority_order.append(default_sk)

    # Select tasks fitting daily_minutes budget
    selected_tasks: list[dict[str, Any]] = []
    used_minutes = 0

    def _add_task(template: dict[str, Any], reason: str) -> None:
        nonlocal used_minutes
        selected_tasks.append({
            "id": template["id"],
            "skill": template["skill"],
            "title": template["title"],
            "bangla_hint": template["bangla_hint"] if bangla_help_enabled else "",
            "minutes": template["minutes"],
            "reason": reason,
            "route_hint": template["route_hint"],
            "completed": template["id"] in completed,
        })
        used_minutes += template["minutes"]

    # 1) Prioritize weakest 2 skills first
    for idx, sk in enumerate(priority_order):
        template = _SKILL_TASKS[sk][0]
        if used_minutes + template["minutes"] <= budget or not selected_tasks:
            sk_range = skill_ranges.get(sk)
            if idx < 2 and sk_range and sk_range not in ("Not answered yet", "Too short to score"):
                reason = f"Priority weak skill (diagnostic {sk_range})"
            elif idx == 0:
                reason = "Top daily priority for your target band"
            else:
                reason = "Balanced 4-skill exam readiness"
            _add_task(template, reason)

    # 2) Add error-linked grammar drill if user has logged mistakes and time remains
    if mistakes and used_minutes + _SKILL_TASKS["grammar"][0]["minutes"] <= budget:
        g_task = dict(_SKILL_TASKS["grammar"][0])
        g_task["title"] = f"Grammar Fix: {mistakes[0].replace('_', ' ').title()}"
        _add_task(g_task, f"Adapted from your recent '{mistakes[0]}' mistakes")

    # 3) Always add 5-word Vocabulary Loop when budget permits
    v_task = _SKILL_TASKS["vocabulary"][0]
    if used_minutes + v_task["minutes"] <= budget:
        _add_task(v_task, "Active Band 8 lexical & reuse practice")

    completed_count = sum(1 for t in selected_tasks if t["completed"])

    return {
        "user_id": user_id,
        "date": today_str,
        "exam_type": exam_type,
        "target_band": target_band,
        "exam_date": exam_date,
        "days_remaining": days_left,
        "phase": phase,
        "phase_label": phase_label,
        "daily_minutes_goal": budget,
        "planned_minutes": used_minutes,
        "bangla_help_enabled": bangla_help_enabled,
        "weak_skills": priority_order[:2],
        "diagnostic_overall_range": diagnostic_result.get("overall_range_label") if diagnostic_result else None,
        "completed_count": completed_count,
        "total_count": len(selected_tasks),
        "today_tasks": selected_tasks,
    }
