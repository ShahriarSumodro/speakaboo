"""
Course content store: Book -> Chapter -> Topic -> question groups with 2-3 variants each.

Everything a learner studies lives as JSON under `backend/content/courses/<course_id>/`:

    course.json                  {id, title, exam_type, chapters: [...]}
    topics/<topic_id>.json       one file per topic (lesson blocks + question groups)

The files are produced by `pipeline/` (PDF -> extract -> paraphrase -> validate) or written by hand.
This module validates them strictly so a bad file is rejected at build time, not shown to a learner.
Serving content costs zero AI calls.
"""

import json
import logging
import re
from pathlib import Path
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from backend.engine.answer_norm import answers_match

logger = logging.getLogger("speakaboo.engine.course_store")

COURSES_ROOT = Path(__file__).resolve().parents[2] / "content" / "courses"

SLUG = re.compile(r"^[a-z0-9][a-z0-9_\-]*$")
Skill = Literal["listening", "reading", "writing", "speaking", "vocabulary", "grammar", "strategy"]
ReviewStatus = Literal["draft", "ai_checked", "teacher_checked"]
QuestionType = Literal["mcq", "tfng", "ynng", "fill", "speak", "write"]
AUTO_GRADED = {"mcq", "tfng", "ynng", "fill"}
BlockKind = Literal["rule", "example", "tip", "mistake", "practice_note"]
STYLES = ("rule_first", "example_first", "quiz_first")


def _slug(v: str) -> str:
    v = v.strip().lower()
    if not SLUG.match(v):
        raise ValueError(f"'{v}' must be lowercase letters, digits, '_' or '-'")
    return v


class Block(BaseModel):
    id: str
    kind: BlockKind
    title: str = Field(min_length=2, max_length=160)
    body_md: str = Field(min_length=10)
    body_bn: str = ""

    v_id = field_validator("id")(_slug)


# Teaching styles: the SAME rule taught three different ways. Written once, offline (pipeline/generate.py).
#   rule     - plain rule, steps, one worked example (this is also the default `blocks`)
#   scenario - taught through a real-life situation a learner knows
#   contrast - a wrong version next to the right one, and why the mistake happens
ExplainStyle = Literal["rule", "scenario", "contrast"]
EXPLAIN_STYLES = ("rule", "scenario", "contrast")


class Explanation(BaseModel):
    """One complete way of teaching a topic. Same rule as every other explanation, different route."""

    style: ExplainStyle
    title: str = Field(min_length=3, max_length=160)
    blocks: list[Block] = Field(min_length=1)


# ---- Journey classes: one day of the 90-day IELTS journey, taught like an offline class ----
# A class runs: Warm-up -> Lesson (3 styles) -> Worked example -> Guided practice -> Key words -> Practice
# -> Your turn -> Recap. Everything is written once; serving it costs no AI calls.


class Warmup(BaseModel):
    """A think-first question before the lesson. The reveal is shown after the learner has a go."""

    prompt: str = Field(min_length=5)
    options: list[str] = Field(default_factory=list)  # optional quick choices; no marking
    reveal: str = Field(min_length=5)


class WorkedExample(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    task: str = Field(min_length=5)
    model: str = Field(min_length=5)
    notes: list[str] = Field(min_length=1)  # why the model works, step by step


class GuidedStep(BaseModel):
    """Half-done practice: try, then open the hint, then check the answer."""

    prompt: str = Field(min_length=5)
    hint: str = Field(min_length=3)
    answer: str = Field(min_length=1)


class Flashcard(BaseModel):
    front: str = Field(min_length=1, max_length=120)
    back: str = Field(min_length=2)
    bn: str = ""


class ProduceTask(BaseModel):
    """'Your turn': the learner speaks or writes. Speaking Part 1/2 can be AI-marked; short writing is self-checked."""

    mode: Literal["speak", "write"]
    part: Literal["", "part1", "part2", "part3"] = ""
    prompt: str = Field(min_length=5)
    prep_seconds: int = Field(default=0, ge=0, le=120)
    target_seconds: int = Field(default=0, ge=0, le=180)  # speaking length to aim for
    min_words: int = Field(default=0, ge=0, le=400)  # writing length to aim for
    checklist: list[str] = Field(min_length=2)
    model_answer: str = Field(min_length=10)
    ai_mark: bool = False  # True only for full speaking answers (Part 1/2), never for partial writing

    @model_validator(mode="after")
    def _check(self) -> "ProduceTask":
        if self.ai_mark and not (self.mode == "speak" and self.part in ("part1", "part2", "part3")):
            raise ValueError("ai_mark is only allowed for speaking Part 1/2/3 answers")
        return self


class NotebookCard(BaseModel):
    rule: str = Field(min_length=5, max_length=280)
    rule_bn: str = ""


class ClassPlan(BaseModel):
    can_do: list[str] = Field(min_length=1, max_length=5)
    warmup: Optional[Warmup] = None
    worked_example: Optional[WorkedExample] = None
    guided: list[GuidedStep] = Field(default_factory=list)
    flashcards: list[Flashcard] = Field(default_factory=list)
    produce: Optional[ProduceTask] = None
    notebook: NotebookCard
    hook: str = ""  # one line about the next class


class Variant(BaseModel):
    id: str
    stem: str = Field(min_length=3)
    passage: str = ""
    options: list[str] = Field(default_factory=list)
    answer: str = ""
    accepted: list[str] = Field(default_factory=list)  # extra accepted answers for `fill`
    explanation: str = ""
    task_prompt: str = ""  # for speak / write
    audio_script: str = ""  # listening: the app plays this aloud and hides the text until answered

    v_id = field_validator("id")(_slug)


class QuestionGroup(BaseModel):
    """One concept being tested. Each variant tests the same idea with different wording."""

    id: str
    type: QuestionType
    skill_tag: str = Field(min_length=2, max_length=60)
    variants: list[Variant] = Field(min_length=1, max_length=6)

    v_id = field_validator("id")(_slug)

    @model_validator(mode="after")
    def _check_variants(self) -> "QuestionGroup":
        ids = [v.id for v in self.variants]
        if len(set(ids)) != len(ids):
            raise ValueError(f"group {self.id}: duplicate variant ids")
        for v in self.variants:
            where = f"group {self.id}/variant {v.id}"
            if self.type in AUTO_GRADED:
                if not v.answer.strip():
                    raise ValueError(f"{where}: auto-graded question needs an answer")
                if not v.explanation.strip():
                    raise ValueError(f"{where}: auto-graded question needs an explanation")
            if self.type == "mcq":
                if len(v.options) < 3:
                    raise ValueError(f"{where}: mcq needs >= 3 options")
                if v.answer not in v.options:
                    raise ValueError(f"{where}: answer '{v.answer}' is not one of the options")
            if self.type == "tfng" and v.answer not in ("TRUE", "FALSE", "NOT GIVEN"):
                raise ValueError(f"{where}: tfng answer must be TRUE / FALSE / NOT GIVEN")
            if self.type == "ynng" and v.answer not in ("YES", "NO", "NOT GIVEN"):
                raise ValueError(f"{where}: ynng answer must be YES / NO / NOT GIVEN")
            if self.type in ("speak", "write") and not v.task_prompt.strip():
                raise ValueError(f"{where}: {self.type} question needs task_prompt")
        return self


class Topic(BaseModel):
    id: str
    course_id: str
    chapter_id: str
    order: int = Field(ge=1)
    skill: Skill
    title: str = Field(min_length=3, max_length=160)
    title_bn: str = ""
    estimated_minutes: int = Field(default=10, ge=1, le=90)
    review_status: ReviewStatus = "draft"
    source_ref: str = ""  # e.g. "book 1, pp. 34-41" (never shown as a quote of the book)
    # What weakness this lesson fixes: any of grammar | vocabulary | coherence | task (tagging only)
    focus: list[Literal["grammar", "vocabulary", "coherence", "task"]] = Field(default_factory=list)
    blocks: list[Block] = Field(min_length=1)  # the default "rule" explanation, kept for older content
    explanations: list[Explanation] = Field(default_factory=list)  # optional extra styles (scenario, contrast)
    # Journey courses only: which day of the journey this is, what kind of class, and the class plan.
    day: Optional[int] = Field(default=None, ge=1, le=90)
    kind: Literal["lesson", "mixed", "checkpoint"] = "lesson"
    class_plan: Optional[ClassPlan] = None
    question_groups: list[QuestionGroup] = Field(default_factory=list)

    v_ids = field_validator("id", "course_id", "chapter_id")(_slug)

    @model_validator(mode="after")
    def _unique_ids(self) -> "Topic":
        for label, ids in (
            ("block", [b.id for b in self.blocks]),
            ("question group", [g.id for g in self.question_groups]),
            ("explanation style", [e.style for e in self.explanations]),
        ):
            if len(set(ids)) != len(ids):
                raise ValueError(f"topic {self.id}: duplicate {label} ids")
        return self

    def all_explanations(self) -> list[Explanation]:
        """Every teaching style available for this topic. The rule style is always present (from `blocks`)."""
        if any(e.style == "rule" for e in self.explanations):
            return list(self.explanations)
        return [Explanation(style="rule", title=self.title, blocks=self.blocks), *self.explanations]


class Chapter(BaseModel):
    id: str
    title: str
    title_bn: str = ""
    order: int = Field(ge=1)

    v_id = field_validator("id")(_slug)


class JourneyChapter(BaseModel):
    id: str
    title: str
    first_day: int = Field(ge=1, le=90)
    last_day: int = Field(ge=1, le=90)


class JourneyPart(BaseModel):
    number: int = Field(ge=1, le=7)
    title: str
    chapters: list[JourneyChapter] = Field(min_length=1)


class JourneyMeta(BaseModel):
    """Makes a course a day-by-day journey (a 'book'): the full outline, even for days not written yet."""

    total_days: int = Field(default=90, ge=1, le=90)
    free_days: int = Field(default=14, ge=0, le=90)
    parts: list[JourneyPart] = Field(min_length=1)


class Course(BaseModel):
    id: str
    title: str
    title_bn: str = ""
    exam_type: str = "ielts"
    level: str = "all"
    description: str = ""
    license_note: str = ""
    chapters: list[Chapter] = Field(min_length=1)
    journey: Optional[JourneyMeta] = None

    v_id = field_validator("id")(_slug)


def lint_topic(topic: Topic) -> list[str]:
    """Soft quality warnings (never block loading): thin content a reviewer should look at."""
    warnings: list[str] = []
    if not topic.question_groups:
        warnings.append("no question groups")
    for g in topic.question_groups:
        if len(g.variants) < 2:
            warnings.append(f"group {g.id} has only {len(g.variants)} variant (aim for 2-3)")
        if g.type == "mcq":
            for v in g.variants:
                if v.options.count(v.answer) != 1:
                    warnings.append(f"{g.id}/{v.id}: answer appears {v.options.count(v.answer)}x in options")
    if sum(len(b.body_md.split()) for b in topic.blocks) < 40:
        warnings.append("lesson text under 40 words")
    # The advertised minutes must be true (see engine/course/timing.py; fix with scripts/recompute_minutes.py).
    from backend.engine.course.timing import estimate_minutes

    real = estimate_minutes(topic.model_dump())
    if abs(real - topic.estimated_minutes) >= max(10, 0.4 * real):
        warnings.append(f"advertised {topic.estimated_minutes} min but the class takes about {real} min (run scripts/recompute_minutes.py)")
    # A learner who always picks the longest option should score no better than chance (about 25-33%).
    mcq = [v for g in topic.question_groups if g.type == "mcq" for v in g.variants if len(v.options) >= 3]
    longest = sum(1 for v in mcq if sorted(v.options, key=len)[-1] == v.answer and len(v.answer) >= 1.25 * sorted(len(o) for o in v.options)[-2])
    if len(mcq) >= 6 and longest / len(mcq) > 0.5:
        warnings.append(f"in {longest} of {len(mcq)} multiple-choice questions the correct answer is clearly the longest option: lengthen the other options")
    return warnings


class CourseStore:
    """Reads and validates course JSON from disk. Invalid files raise with the file name."""

    def __init__(self, root: Optional[Path] = None):
        self.root = root or COURSES_ROOT
        self._courses: dict[str, Course] = {}
        self._topics: dict[str, dict[str, Topic]] = {}
        self.errors: list[str] = []
        self.reload()

    def reload(self) -> None:
        self._courses, self._topics, self.errors = {}, {}, []
        if not self.root.exists():
            return
        for cdir in sorted(p for p in self.root.iterdir() if p.is_dir()):
            meta = cdir / "course.json"
            if not meta.exists():
                continue
            try:
                course = Course.model_validate(json.loads(meta.read_text(encoding="utf-8")))
            except Exception as exc:  # collected and surfaced via .errors / validate_content.py
                self.errors.append(f"{meta}: {exc}")
                logger.error("Invalid course file %s: %s", meta, exc)
                continue
            chapter_ids = {c.id for c in course.chapters}
            topics: dict[str, Topic] = {}
            for tfile in sorted((cdir / "topics").glob("*.json")):
                try:
                    topic = Topic.model_validate(json.loads(tfile.read_text(encoding="utf-8")))
                    if topic.course_id != course.id:
                        raise ValueError(f"course_id '{topic.course_id}' != folder course '{course.id}'")
                    if topic.chapter_id not in chapter_ids:
                        raise ValueError(f"unknown chapter_id '{topic.chapter_id}'")
                    if topic.id in topics:
                        raise ValueError(f"duplicate topic id '{topic.id}'")
                    topics[topic.id] = topic
                except Exception as exc:
                    self.errors.append(f"{tfile}: {exc}")
                    logger.error("Invalid topic file %s: %s", tfile, exc)
            if course.journey is not None:
                topics = self._check_journey(course, topics)
            self._courses[course.id] = course
            self._topics[course.id] = topics

    def _check_journey(self, course: Course, topics: dict[str, Topic]) -> dict[str, Topic]:
        """Journey days must be numbered, unique, inside the outline, and have a class plan. Bad days are dropped."""
        meta = course.journey
        assert meta is not None
        seen: dict[int, str] = {}
        kept: dict[str, Topic] = {}
        for tid, t in topics.items():
            problem = None
            if t.day is None:
                problem = "journey topic needs a 'day'"
            elif t.day > meta.total_days:
                problem = f"day {t.day} is past total_days {meta.total_days}"
            elif t.day in seen:
                problem = f"day {t.day} is used twice ({seen[t.day]} and {tid})"
            elif t.class_plan is None:
                problem = "journey topic needs a 'class_plan'"
            if problem:
                self.errors.append(f"{course.id}/{tid}: {problem}")
                logger.error("Invalid journey day %s/%s: %s", course.id, tid, problem)
                continue
            seen[t.day] = tid
            kept[tid] = t
        return kept

    def journey_days(self, course_id: str) -> list[Topic]:
        """The written days of a journey course, in day order."""
        return sorted((t for t in self._topics.get(course_id, {}).values() if t.day is not None), key=lambda t: t.day)

    # ---- queries -------------------------------------------------------
    def list_courses(self) -> list[Course]:
        return list(self._courses.values())

    def get_course(self, course_id: str) -> Optional[Course]:
        return self._courses.get(course_id)

    def topics_of(self, course_id: str) -> list[Topic]:
        """Topics in book order (chapter order, then topic order)."""
        course = self._courses.get(course_id)
        if not course:
            return []
        chapter_rank = {c.id: c.order for c in course.chapters}
        return sorted(self._topics[course_id].values(), key=lambda t: (chapter_rank[t.chapter_id], t.order))

    def get_topic(self, course_id: str, topic_id: str) -> Optional[Topic]:
        return self._topics.get(course_id, {}).get(topic_id)


_store: Optional[CourseStore] = None


def get_course_store() -> CourseStore:
    global _store
    if _store is None:
        _store = CourseStore()
    return _store


def grade_variant(group_type: str, variant: Variant, answer: str) -> bool:
    """Case/space-insensitive grading for auto-graded types."""
    return answers_match(answer, [variant.answer, *variant.accepted])
