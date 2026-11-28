"""
Data-driven Content System & Schema Validator for Speakaboo v4.

All IELTS & fluency lessons, questions, answers, explanations, listening scripts,
reading passages, writing prompts, speaking cue cards, mock sets, and missions
live in validated JSON files under backend/content/<kind>/<id>.json.

Every item carries a review_status:
- draft
- ai_checked
- teacher_checked (only set by human owner/teacher review — never auto-marked)
"""

import json
import re
import time
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator, model_validator

CONTENT_ROOT = Path(__file__).resolve().parent.parent / "content"


class ReviewStatus(str, Enum):
    DRAFT = "draft"
    AI_CHECKED = "ai_checked"
    TEACHER_CHECKED = "teacher_checked"


class ContentKind(str, Enum):
    LESSON = "lesson"
    QUESTION = "question"
    LISTENING_SCRIPT = "listening_script"
    READING_PASSAGE = "reading_passage"
    WRITING_PROMPT = "writing_prompt"
    SPEAKING_CUE = "speaking_cue"
    MOCK_SET = "mock_set"
    MISSION = "mission"


REVIEW_BADGE_MAP: Dict[ReviewStatus, str] = {
    ReviewStatus.DRAFT: "Draft",
    ReviewStatus.AI_CHECKED: "AI-Checked",
    ReviewStatus.TEACHER_CHECKED: "Teacher-Checked",
}


class ContentItem(BaseModel):
    id: str = Field(..., min_length=2, max_length=120)
    kind: ContentKind
    exam_type: str = Field(default="ielts_academic", min_length=2, max_length=64)
    skill: str = Field(default="general", min_length=2, max_length=32)
    question_type: str = Field(default="", max_length=64)
    title: str = Field(..., min_length=2, max_length=200)
    band_target: float = Field(default=7.5, ge=4.0, le=9.0)
    review_status: ReviewStatus = ReviewStatus.DRAFT
    body: Dict[str, Any] = Field(default_factory=dict)
    bangla_note: str = ""
    review_notes: List[str] = Field(default_factory=list)
    updated_at: float = Field(default_factory=time.time)

    @field_validator("id", "exam_type", "skill")
    @classmethod
    def _validate_slug(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if not re.match(r"^[a-z0-9][a-z0-9_\-]*$", cleaned):
            raise ValueError(f"Identifier '{v}' must contain only lowercase letters, digits, '_' or '-'")
        return cleaned

    @model_validator(mode="after")
    def _validate_body_by_kind(self) -> "ContentItem":
        b = self.body
        if self.kind == ContentKind.QUESTION:
            if not str(b.get("prompt", "")).strip():
                raise ValueError("question body requires non-empty 'prompt'")
            if b.get("answer") in (None, "", []):
                raise ValueError("question body requires 'answer'")
            if not str(b.get("explanation", "")).strip():
                raise ValueError("question body requires non-empty 'explanation'")
        elif self.kind == ContentKind.LESSON:
            if not str(b.get("summary", "")).strip() and not b.get("strategy"):
                raise ValueError("lesson body requires 'summary' or 'strategy'")
        elif self.kind == ContentKind.WRITING_PROMPT:
            if not str(b.get("prompt", "")).strip():
                raise ValueError("writing_prompt body requires 'prompt'")
            if int(b.get("min_words", 0)) < 100:
                raise ValueError("writing_prompt body requires 'min_words' >= 100")
        elif self.kind == ContentKind.SPEAKING_CUE:
            if not str(b.get("prompt", "")).strip():
                raise ValueError("speaking_cue body requires 'prompt'")
        elif self.kind == ContentKind.READING_PASSAGE:
            if not str(b.get("passage", "")).strip():
                raise ValueError("reading_passage body requires 'passage'")
        elif self.kind == ContentKind.LISTENING_SCRIPT:
            if not b.get("segments") and not str(b.get("script", "")).strip():
                raise ValueError("listening_script body requires 'segments' or 'script'")
        elif self.kind == ContentKind.MOCK_SET:
            if not b.get("sections"):
                raise ValueError("mock_set body requires 'sections'")
        elif self.kind == ContentKind.MISSION:
            if not str(b.get("description", "")).strip():
                raise ValueError("mission body requires 'description'")
        return self

    def to_public_dict(self) -> Dict[str, Any]:
        data = self.model_dump()
        data["review_status"] = self.review_status.value
        data["review_badge"] = REVIEW_BADGE_MAP[self.review_status]
        data["kind"] = self.kind.value
        return data


class ContentStore:
    """File-backed validated repository for Speakaboo v4 content."""

    def __init__(self, root: Optional[Path] = None):
        self.root = root or CONTENT_ROOT
        self.root.mkdir(parents=True, exist_ok=True)

    def _item_path(self, kind: ContentKind, item_id: str) -> Path:
        safe_id = re.sub(r"[^a-z0-9_\-]", "", item_id.lower())
        return self.root / kind.value / f"{safe_id}.json"

    def save_item(self, item: ContentItem) -> ContentItem:
        item.updated_at = time.time()
        path = self._item_path(item.kind, item.id)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(item.model_dump(mode="json"), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return item

    def get_item(self, kind: ContentKind, item_id: str) -> Optional[ContentItem]:
        path = self._item_path(kind, item_id)
        if not path.exists():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        return ContentItem(**data)

    def delete_item(self, kind: ContentKind, item_id: str) -> bool:
        path = self._item_path(kind, item_id)
        if not path.exists():
            return False
        path.unlink()
        return True

    def list_items(
        self,
        kind: Optional[ContentKind] = None,
        exam_type: Optional[str] = None,
        skill: Optional[str] = None,
        review_status: Optional[ReviewStatus] = None,
    ) -> List[ContentItem]:
        kinds = [kind] if kind else list(ContentKind)
        results: List[ContentItem] = []
        for k in kinds:
            k_dir = self.root / k.value
            if not k_dir.exists():
                continue
            for file in sorted(k_dir.glob("*.json")):
                raw = json.loads(file.read_text(encoding="utf-8"))
                item = ContentItem(**raw)
                if exam_type and item.exam_type != exam_type:
                    continue
                if skill and item.skill != skill:
                    continue
                if review_status and item.review_status != review_status:
                    continue
                results.append(item)
        return results


def run_structural_content_check(item: ContentItem) -> List[str]:
    """Deterministic Content Loop pass checking single-answer & evidence integrity.

    Returns a list of issues (empty list = passed structural check).
    """
    issues: List[str] = []
    if len(item.title.strip()) < 4:
        issues.append("Title is too short.")

    b = item.body
    if item.kind == ContentKind.QUESTION:
        options = b.get("options")
        answer = b.get("answer")
        if isinstance(options, list) and options:
            if isinstance(answer, str) and answer not in options:
                issues.append("MCQ answer must match one of the provided options exactly.")
            if len(set(str(o).strip().lower() for o in options)) != len(options):
                issues.append("Duplicate options found; only one unambiguous answer is allowed.")
        if len(str(b.get("explanation", "")).strip()) < 15:
            issues.append("Explanation must clearly prove why the answer is correct.")
    elif item.kind == ContentKind.READING_PASSAGE:
        passage = str(b.get("passage", ""))
        if len(passage.split()) < 40:
            issues.append("Reading passage is too short (< 40 words).")
        questions = b.get("questions", [])
        for idx, q in enumerate(questions):
            if not q.get("proving_quote"):
                issues.append(f"Question {idx + 1} missing 'proving_quote' from passage.")
            if q.get("proving_quote") and str(q["proving_quote"]).lower() not in passage.lower():
                issues.append(f"Question {idx + 1} proving_quote does not appear in the passage.")
    elif item.kind == ContentKind.LISTENING_SCRIPT:
        segments = b.get("segments", [])
        script = str(b.get("script", ""))
        full_text = " ".join(str(s.get("text", "")) for s in segments) if segments else script
        if len(full_text.split()) < 25:
            issues.append("Listening script is too short (< 25 words).")
        for idx, q in enumerate(b.get("questions", [])):
            if not q.get("evidence_quote"):
                issues.append(f"Listening question {idx + 1} missing 'evidence_quote'.")
            elif str(q["evidence_quote"]).lower() not in full_text.lower():
                issues.append(f"Listening question {idx + 1} evidence_quote does not match audio script.")
    elif item.kind == ContentKind.WRITING_PROMPT:
        if not str(b.get("band8_sample", "")).strip():
            issues.append("Writing prompt should include an original 'band8_sample' model answer.")
    elif item.kind == ContentKind.MOCK_SET:
        sections = b.get("sections", {})
        if not isinstance(sections, dict) or not sections:
            issues.append("Mock set must define structured sections.")

    return issues
