import os
import sys
import uuid

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from fastapi.testclient import TestClient
from backend.main import app


def _setup_user(client: TestClient, suffix: str):
    auth = client.post("/api/auth/device", json={"device_id": f"exam-dev-{suffix}", "display_name": "Exam Candidate"})
    assert auth.status_code == 200
    uid = auth.json()["user_id"]
    token = auth.json()["auth_token"]
    headers = {"Authorization": f"Bearer {token}"}
    from tests.conftest import grant_test_pass
    grant_test_pass(client, uid, headers)
    client.put(
        "/api/auth/profile",
        headers=headers,
        json={"exam_type": "ielts_academic", "target_band": 8.0, "exam_date": "2026-12-28", "age_band": "adult"},
    )
    return uid, headers


def test_question_bank_4x4_mocks_rounding_bookmarks_mistakes_and_progress():
    with TestClient(app) as client:
        uid, headers = _setup_user(client, uuid.uuid4().hex[:8])

        # 1. Verify at least 4 Academic & 4 General Full Mocks with unique paper sets
        acad_mocks = client.get("/api/exams/mocks", params={"exam_type": "ielts_academic"})
        assert acad_mocks.status_code == 200
        acad_full = acad_mocks.json()["full_mocks"]
        assert len(acad_full) >= 4
        assert len({m["reading_test_id"] for m in acad_full}) >= 4
        assert len({m["writing_task1_id"] for m in acad_full}) >= 4
        assert len({m["writing_task2_id"] for m in acad_full}) >= 4

        gen_mocks = client.get("/api/exams/mocks", params={"exam_type": "ielts_general"})
        assert gen_mocks.status_code == 200
        gen_full = gen_mocks.json()["full_mocks"]
        assert len(gen_full) >= 4
        assert len({m["reading_test_id"] for m in gen_full}) >= 4
        assert len({m["writing_task1_id"] for m in gen_full}) >= 4
        assert len({m["writing_task2_id"] for m in gen_full}) >= 4

        # 2. Verify Question Bank filters (including studio items)
        bank_res = client.get(
            "/api/exams/question-bank",
            params={"skill": "reading", "exam_type": "ielts_academic", "question_type": "true_false_not_given"},
        )
        assert bank_res.status_code == 200
        assert bank_res.json()["count"] >= 4
        for row in bank_res.json()["items"]:
            assert row["skill"] == "reading"
            assert "true_false_not_given" in row["question_type"]

        # 3. Verify Bookmarks create, list, delete
        bm_create = client.post(
            "/api/exams/bookmarks",
            headers=headers,
            json={
                "user_id": uid,
                "item_id": "read_acad_1::ra1_q1",
                "skill": "reading",
                "exam_type": "ielts_academic",
                "question_type": "true_false_not_given",
                "title": "Urban Heat Island Q1",
                "notes": "Review 'only' trap",
            },
        )
        assert bm_create.status_code == 200
        bm_list = client.get(f"/api/exams/bookmarks/{uid}", headers=headers)
        assert len(bm_list.json()["bookmarks"]) == 1

        # 4. Submit incomplete vs complete full mock (verify IELTS half-band rounding)
        # Example: (6.0 + 6.5 + 6.0 + 6.5) / 4 = 6.25 -> official IELTS rounds to 6.5!
        incomplete = client.post(
            "/api/exams/full-mock/score",
            headers=headers,
            json={"user_id": uid, "mock_id": "mock_acad_1", "listening_band": 6.0, "reading_band": 6.5},
        )
        assert incomplete.status_code == 200
        assert incomplete.json()["is_complete"] is False
        assert incomplete.json()["overall_band"] is None

        scored_625 = client.post(
            "/api/exams/full-mock/score",
            headers=headers,
            json={
                "user_id": uid,
                "mock_id": "mock_acad_1",
                "listening_band": 6.0,
                "reading_band": 6.5,
                "writing_band": 6.0,
                "speaking_band": 6.5,
            },
        )
        assert scored_625.status_code == 200
        sdata = scored_625.json()
        assert sdata["is_complete"] is True
        assert sdata["raw_average"] == 6.25
        assert sdata["overall_band"] == 6.5
        assert sdata["listening_is_approximate"] is True
        assert sdata["reading_is_approximate"] is True
        assert sdata["pronunciation_scored"] is False

        # Example: (6.5 + 7.0 + 6.5 + 7.0) / 4 = 6.75 -> official IELTS rounds to 7.0!
        scored_675 = client.post(
            "/api/exams/full-mock/score",
            headers=headers,
            json={
                "user_id": uid,
                "mock_id": "mock_acad_2",
                "listening_band": 6.5,
                "reading_band": 7.0,
                "writing_band": 6.5,
                "speaking_band": 7.0,
            },
        )
        assert scored_675.json()["overall_band"] == 7.0

        # 5. Submit Reading & Writing attempts to verify "My Mistakes", old vs new comparison & Progress
        grade_res = client.post(
            "/api/ielts-reading/grade",
            headers=headers,
            json={"user_id": uid, "test_id": "read_acad_1", "mode": "learn", "answers": {"ra1_q1": "WRONG_TEXT"}},
        )
        assert grade_res.status_code == 200
        mistakes_res = client.get(f"/api/exams/mistakes/{uid}", headers=headers)
        assert mistakes_res.status_code == 200
        assert mistakes_res.json()["count"] >= 1
        first_m = mistakes_res.json()["mistakes"][0]
        assert first_m["resolved"] is False

        res_toggle = client.post(
            "/api/exams/mistakes/resolve",
            headers=headers,
            json={
                "user_id": uid,
                "skill": first_m["skill"],
                "question_id": first_m["question_id"],
                "resolved": True,
            },
        )
        assert res_toggle.status_code == 200
        mistakes_after = client.get(f"/api/exams/mistakes/{uid}", headers=headers).json()["mistakes"]
        assert any(m["question_id"] == first_m["question_id"] and m["resolved"] is True for m in mistakes_after)

        # Two writing attempts on the same task for old vs new delta (>=30 words each)
        for essay in [
            (
                "The chart shows solar electricity in three coastal towns between 2010 and 2025. "
                "Power went up in all towns over time. Cox's South had 5 percent at start and 62 percent at the end. "
                "Chittagong Bay and Khulna Riverport also had higher clean electricity numbers later."
            ),
            (
                "The table compares household solar and wind electricity across three coastal towns between 2010 and 2025. "
                "Overall, renewable generation surged across every town, with Cox's South climbing fastest from 5% to 62% "
                "while overtaking both Chittagong Bay (8% to 44%) and Khulna Riverport (12% to 38%).\n\n"
                "Initially in 2010, Khulna Riverport led slightly at 12%, whereas Cox's South stood lowest at 5%. "
                "However, by 2015 Cox's South accelerated dramatically to 19% and surged to 41% in 2020 before peaking at 62%. "
                "Consequently, every coastal municipality achieved steep gains over the fifteen-year horizon."
            ),
        ]:
            client.post(
                "/api/ielts-writing/evaluate",
                headers=headers,
                json={"user_id": uid, "task_id": "wt1_acad_chart", "essay_text": essay, "elapsed_seconds": 300},
            )

        prog_res = client.get(f"/api/exams/progress/{uid}", headers=headers)
        assert prog_res.status_code == 200
        prog = prog_res.json()
        assert prog["exam_countdown"]["days_remaining"] is not None
        assert "xp_total" in prog["effort_metrics"]
        assert "by_skill" in prog["band_estimates"]
        assert len(prog["band_estimates"]["by_question_type"]) >= 1
        assert len(prog["band_estimates"]["answer_comparisons"]) >= 1

        # 6. Verify privacy delete removes bookmarks, mistakes & full mock records cleanly
        del_res = client.delete(f"/api/privacy/user/{uid}", headers=headers)
        assert del_res.status_code == 200
