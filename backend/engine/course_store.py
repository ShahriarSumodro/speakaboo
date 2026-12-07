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

logger = logging.getLogger("speakaboo.engine.course_store")

COURSES_ROOT = Path(__file__).resolve().parent.parent / "content" / "courses"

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


class Variant(BaseModel):
    id: str
    stem: str = Field(min_length=3)
    passage: str = ""
    options: list[str] = Field(default_factory=list)
    answer: str = ""
    accepted: list[str] = Field(default_factory=list)  # extra accepted answers for `fill`
    explanation: str = ""
    task_prompt: str = ""  # for speak / write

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
    # What weakness this lesson fixes: any of grammar | vocabulary | coherence | task (see engine/learner_focus.py)
    focus: list[Literal["grammar", "vocabulary", "coherence", "task"]] = Field(default_factory=list)
    blocks: list[Block] = Field(min_length=1)
    question_groups: list[QuestionGroup] = Field(default_factory=list)

    v_ids = field_validator("id", "course_id", "chapter_id")(_slug)

    @model_validator(mode="after")
    def _unique_ids(self) -> "Topic":
        for label, ids in (
            ("block", [b.id for b in self.blocks]),
            ("question group", [g.id for g in self.question_groups]),
        ):
            if len(set(ids)) != len(ids):
                raise ValueError(f"topic {self.id}: duplicate {label} ids")
        return self


class Chapter(BaseModel):
    id: str
    title: str
    title_bn: str = ""
    order: int = Field(ge=1)

    v_id = field_validator("id")(_slug)


class Course(BaseModel):
    id: str
    title: str
    title_bn: str = ""
    exam_type: str = "ielts"
    level: str = "all"
    description: str = ""
    license_note: str = ""
    chapters: list[Chapter] = Field(min_length=1)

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
            self._courses[course.id] = course
            self._topics[course.id] = topics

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
    def norm(s: str) -> str:
        return re.sub(r"\s+", " ", re.sub(r"[^\w\s'%.:-]", "", s.lower())).strip()

    given = norm(answer)
    if not given:
        return False
    accepted: list[Any] = [variant.answer, *variant.accepted]
    return given in {norm(a) for a in accepted}
