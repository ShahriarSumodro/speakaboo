"""
Tests for P2-04: Data-driven Content System & Owner Content Studio.
"""

import tempfile
from pathlib import Path

from backend.engine.content_store import (
    ContentItem,
    ContentKind,
    ContentStore,
    ReviewStatus,
)
from backend.routes.studio import set_content_store


def test_content_studio_auth_crud_and_review_statuses(client, monkeypatch):
    monkeypatch.setenv("TEST_MODE", "true")
    with tempfile.TemporaryDirectory() as tmp:
        store = ContentStore(Path(tmp))
        set_content_store(store)
        try:
            # 1. Studio web page loads
            html_res = client.get("/studio")
            assert html_res.status_code == 200
            assert "Speakaboo Content Studio" in html_res.text

            # 2. Protected route rejects unauthenticated access
            assert client.get("/api/studio/items").status_code == 401

            # 3. Owner login succeeds
            login_res = client.post("/api/studio/login", json={"password": "test-studio-pass"})
            assert login_res.status_code == 200
            token = login_res.json()["token"]
            headers = {"Authorization": f"Bearer {token}"}

            # 4. Create valid question item in draft status
            create_res = client.post(
                "/api/studio/items",
                headers=headers,
                json={
                    "id": "ielts_tfng_sample_1",
                    "kind": "question",
                    "exam_type": "ielts_academic",
                    "skill": "reading",
                    "question_type": "tfng",
                    "title": "TFNG: Urban Wetlands",
                    "band_target": 8.0,
                    "review_status": "draft",
                    "bangla_note": "উদ্ধৃতির সাথে মিলিয়ে দেখুন",
                    "body": {
                        "prompt": "Urban wetlands reduce flood peaks during monsoon storms.",
                        "options": ["True", "False", "Not Given"],
                        "answer": "True",
                        "explanation": "Paragraph 2 directly states that restored wetlands cut monsoon flood peaks by a third.",
                    },
                },
            )
            assert create_res.status_code == 200
            assert create_res.json()["review_status"] == "draft"
            assert create_res.json()["review_badge"] == "Draft"

            # 5. Run AI Check -> upgrades draft to ai_checked (never teacher_checked)
            chk_res = client.post(
                "/api/studio/items/question/ielts_tfng_sample_1/ai-check",
                headers=headers,
            )
            assert chk_res.status_code == 200
            assert chk_res.json()["passed"] is True
            assert chk_res.json()["item"]["review_status"] == "ai_checked"
            assert chk_res.json()["item"]["review_badge"] == "AI-Checked"

            # 6. Public student feed shows honest review_status & badge
            pub_res = client.get("/api/content/items?skill=reading")
            assert pub_res.status_code == 200
            items = pub_res.json()
            assert len(items) == 1
            assert items[0]["review_status"] == "ai_checked"
            assert items[0]["review_badge"] == "AI-Checked"

            # 7. Invalid schema rejected (missing answer/explanation)
            bad_res = client.post(
                "/api/studio/items",
                headers=headers,
                json={
                    "id": "bad_q",
                    "kind": "question",
                    "title": "Broken Q",
                    "body": {"prompt": "Missing answer"},
                },
            )
            assert bad_res.status_code == 422
        finally:
            set_content_store(None)


def test_content_loop_catches_unprovable_reading_quote():
    with tempfile.TemporaryDirectory() as tmp:
        store = ContentStore(Path(tmp))
        item = ContentItem(
            id="bad_passage",
            kind=ContentKind.READING_PASSAGE,
            exam_type="ielts_academic",
            skill="reading",
            title="Short Passage",
            body={
                "passage": "Cities around the delta are adapting roads and drainage channels to cope with heavier seasonal rainfall and rising river levels over the coming decades. Engineers recommend permeable pavements, shaded green corridors, and community flood gates.",
                "questions": [
                    {"prompt": "What do engineers recommend?", "answer": "Permeable pavements", "proving_quote": "This sentence is not in the text."}
                ],
            },
        )
        from backend.engine.content_store import run_structural_content_check
        issues = run_structural_content_check(item)
        assert any("does not appear in the passage" in i for i in issues)
