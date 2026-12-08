"""Tests for P3-05: IELTS Reading (4 Academic + 4 General x 40 Qs = 320 Qs, all 14 Q-types, proving sentences, highlights/notes)."""

import json
from pathlib import Path
import uuid
from fastapi.testclient import TestClient

from backend.main import app


ALL_OFFICIAL_READING_TYPES = {
    "true_false_not_given",
    "yes_no_not_given",
    "matching_headings",
    "matching_information",
    "matching_features",
    "matching_sentence_endings",
    "multiple_choice",
    "summary_completion",
    "note_completion",
    "table_completion",
    "flow_chart_completion",
    "sentence_completion",
    "diagram_label_completion",
    "short_answer",
}


def test_all_eight_reading_papers_content_integrity_and_all_14_types():
    data_dir = Path(__file__).resolve().parents[2] / "content" / "practice" / "reading"
    acad_files = sorted(data_dir.glob("read_acad_*.json"))
    gen_files = sorted(data_dir.glob("read_gen_*.json"))
    assert len(acad_files) >= 4
    assert len(gen_files) >= 4

    seen_types = set()
    for f in acad_files + gen_files:
        data = json.loads(f.read_text(encoding="utf-8"))
        assert data["duration_minutes"] == 60
        total_qs = 0
        for p in data["passages"]:
            full_text = " ".join(p["paragraphs"])
            for q in p["questions"]:
                total_qs += 1
                seen_types.add(q["type"])
                proving = q["proving_sentence"].strip().strip(".")
                longest_chunk = max((c.strip() for c in proving.split("...") if c.strip()), key=len)
                assert longest_chunk in full_text, f"{f.name} {q['id']} proving sentence missing: {longest_chunk}"
                assert q.get("explanation"), f"{f.name} {q['id']} missing explanation"
        assert total_qs == 40, f"{f.name} must have 40 questions, got {total_qs}"

    missing = ALL_OFFICIAL_READING_TYPES - seen_types
    assert not missing, f"Missing official IELTS Reading question types: {missing}"


def test_reading_routes_grading_annotations_and_privacy_delete(monkeypatch):
    monkeypatch.setenv("TEST_MODE", "true")
    client = TestClient(app)

    # 1. List Academic & General separately
    acad_list = client.get("/api/ielts-reading/tests?exam_type=ielts_academic")
    assert acad_list.status_code == 200
    assert len(acad_list.json()["tests"]) >= 4

    gen_list = client.get("/api/ielts-reading/tests?exam_type=ielts_general")
    assert gen_list.status_code == 200
    assert len(gen_list.json()["tests"]) >= 4

    paper_res = client.get("/api/ielts-reading/tests/read_acad_1")
    assert paper_res.status_code == 200
    assert paper_res.json()["duration_minutes"] == 60
    assert "answer" not in paper_res.json()["passages"][0]["questions"][0]

    # 2. Authenticate learner, save/fetch/delete highlight & note
    auth_res = client.post("/api/auth/device", json={"device_id": f"rd-dev-{uuid.uuid4().hex[:8]}"})
    uid = auth_res.json()["user_id"]
    headers = {"Authorization": f"Bearer {auth_res.json()['token']}"}

    ann_res = client.post("/api/ielts-reading/annotations", headers=headers, json={
        "user_id": uid,
        "test_id": "read_acad_1",
        "passage_id": "acad1_p1",
        "quote_text": "Dark bitumen roof membranes absorb nearly eighty-eight percent",
        "note_text": "Proves Q1 FALSE",
    })
    assert ann_res.status_code == 200
    ann_id = ann_res.json()["id"]

    list_ann = client.get(f"/api/ielts-reading/annotations/{uid}/read_acad_1", headers=headers)
    assert list_ann.status_code == 200
    assert len(list_ann.json()["annotations"]) == 1

    del_ann = client.delete(f"/api/ielts-reading/annotations/{ann_id}?user_id={uid}", headers=headers)
    assert del_ann.status_code == 200
    assert del_ann.json()["deleted"] is True

    # 3. Grade 40/40 Academic vs 30/40 General band conversion difference
    raw_acad = json.loads(
        (Path(__file__).resolve().parents[2] / "content" / "practice" / "reading" / "read_acad_1.json").read_text(encoding="utf-8")
    )
    acad_ans = {q["id"]: q["answer"] for p in raw_acad["passages"] for q in p["questions"]}
    acad_grade = client.post("/api/ielts-reading/grade", headers=headers, json={
        "test_id": "read_acad_1",
        "answers": dict(list(acad_ans.items())[:30]),
    })
    assert acad_grade.status_code == 200
    assert acad_grade.json()["report"]["correct_count"] == 30
    assert acad_grade.json()["report"]["approximate_band"] == 7.0
    assert acad_grade.json()["report"]["question_results"][0]["proving_sentence"]

    raw_gen = json.loads(
        (Path(__file__).resolve().parents[2] / "content" / "practice" / "reading" / "read_gen_1.json").read_text(encoding="utf-8")
    )
    gen_ans = {q["id"]: q["answer"] for p in raw_gen["passages"] for q in p["questions"]}
    gen_grade = client.post("/api/ielts-reading/grade", headers=headers, json={
        "test_id": "read_gen_1",
        "answers": dict(list(gen_ans.items())[:30]),
    })
    assert gen_grade.status_code == 200
    assert gen_grade.json()["report"]["correct_count"] == 30
    assert gen_grade.json()["report"]["approximate_band"] == 6.0  # Stricter General Reading conversion

    # 4. Delete-my-data purges reading records cleanly
    assert client.delete(f"/api/privacy/user/{uid}", headers=headers).status_code == 200
