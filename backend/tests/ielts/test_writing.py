"""Tests for P3-03: IELTS Writing (Academic T1 charts/process/map, General letter, T2, 2x T2 weighting, rewrite compare)."""

import uuid
from fastapi.testclient import TestClient

from backend.main import app


def test_writing_tasks_and_evaluation_and_2x_weighting(monkeypatch):
    monkeypatch.setenv("TEST_MODE", "true")
    client = TestClient(app)

    # 1. Academic tasks include chart, process, map + Task 2; min_words 150/250
    acad_res = client.get("/api/ielts-writing/tasks?exam_type=ielts_academic")
    assert acad_res.status_code == 200
    tasks = acad_res.json()["tasks"]
    visual_types = {t["visual_type"] for t in tasks}
    assert {"chart", "process", "map", "essay"}.issubset(visual_types)
    assert any(t["task_number"] == 1 and t["min_words"] == 150 for t in tasks)
    assert any(t["task_number"] == 2 and t["min_words"] == 250 for t in tasks)

    gen_res = client.get("/api/ielts-writing/tasks?exam_type=ielts_general")
    assert gen_res.status_code == 200
    assert any(t["visual_type"] == "letter" and t["min_words"] == 150 for t in gen_res.json()["tasks"])

    # 2. Under-30-word & copied-prompt refusal
    too_short = client.post("/api/ielts-writing/evaluate", json={
        "task_id": "wt1_acad_chart",
        "essay_text": "Solar rose in three towns.",
    })
    assert too_short.status_code == 200
    assert too_short.json()["report"]["sufficient_evidence"] is False

    # 3. Line fixes, Band 8 sample, and Rewrite comparison
    auth_res = client.post("/api/auth/device", json={"device_id": f"wrt-dev-{uuid.uuid4().hex[:8]}"})
    uid = auth_res.json()["user_id"]
    headers = {"Authorization": f"Bearer {auth_res.json()['token']}"}
    from tests.conftest import grant_test_pass
    grant_test_pass(client, uid, headers)

    draft1 = (
        "the chart shows clean electricity share in three coastal towns between 2010 and 2025. "
        "in 2010 the numbers were very good for Khulna Riverport at 12 percent while Cox's South had 5 percent. "
        "Later Cox's South climbed up quickly and reached 62 percent in 2025. Chittagong Bay also grew from 8 to 44 percent."
    )
    eval1 = client.post("/api/ielts-writing/evaluate", headers=headers, json={
        "task_id": "wt1_acad_chart",
        "essay_text": draft1,
    })
    assert eval1.status_code == 200
    rep1 = eval1.json()["report"]
    assert rep1["sufficient_evidence"] is True
    assert rep1["below_min_words"] is True  # under 150
    assert len(rep1["line_fixes"]) >= 1
    assert len(rep1["band8_sample"].split()) >= 120
    assert eval1.json()["comparison"] is None

    draft2 = (
        "The bar table illustrates the percentage of household electricity derived from solar and wind installations "
        "across Chittagong Bay, Khulna Riverport, and Cox's South from 2010 to 2025. Overall, renewable electricity "
        "expanded across every town, although Cox's South surged most dramatically to lead all three districts by 2025.\n\n"
        "Initially, Khulna Riverport held the largest share at 12 percent in 2010, ahead of Chittagong Bay at 8 percent and "
        "Cox's South at merely 5 percent. However, by 2015 Cox's South overtook both neighbors at 19 percent before accelerating "
        "to 41 percent in 2020 and reaching 62 percent in 2025, which represents a more than twelvefold expansion over the full period.\n\n"
        "Meanwhile, Chittagong Bay doubled steadily from 8 percent to 16 percent by 2015, rose to 29 percent in 2020, and ultimately "
        "surpassed Khulna Riverport at 44 percent in 2025. By contrast, Khulna Riverport experienced comparatively moderate progress "
        "throughout the fifteen-year span, climbing gradually from 18 percent in 2015 to 25 percent in 2020 and finishing at 38 percent."
    )
    eval2 = client.post("/api/ielts-writing/evaluate", headers=headers, json={
        "task_id": "wt1_acad_chart",
        "essay_text": draft2,
    })
    assert eval2.status_code == 200
    rep2 = eval2.json()["report"]
    assert rep2["below_min_words"] is False
    cmp_res = eval2.json()["comparison"]
    assert cmp_res is not None
    assert cmp_res["word_count_delta"] > 50
    assert cmp_res["band_delta"] >= 0

    hist = client.get(f"/api/ielts-writing/attempts/{uid}", headers=headers)
    assert hist.status_code == 200
    assert len(hist.json()["attempts"]) == 2

    # 4. Combined Writing scoring enforces 2x Task 2 weight
    task2_essay = (
        "Urban housing shortages and vanishing green parks create genuine tension for municipal planners. "
        "Although central apartments remain vital for essential workers who face exhausting commutes, eliminating "
        "public parks compromises climate resilience and neighborhood mental health. Therefore, I largely disagree "
        "with sacrificing civic green zones simply to build extra residential blocks.\n\n"
        "On one hand, affordable housing reduces inequality by placing families closer to reliable schools, hospitals, and transit "
        "stations. When centrally located land stays vacant or underutilized, working households are forced toward distant outer "
        "corridors with limited public services and higher daily transport expenses. Multi-story buildings near metro stops clearly "
        "serve an immediate social purpose.\n\n"
        "On the other hand, paved blocks without tree canopy retain intense summer heat and worsen monsoon flooding because "
        "rainwater cannot penetrate concrete surfaces. Furthermore, lower-income residents—who seldom possess private yards or "
        "balconies—rely directly on free municipal parks for children's recreation, physical exercise, and community wellbeing. "
        "Fortunately, vertical mid-rise housing paired with courtyard greenery and riverside corridors allows cities to increase "
        "residential density without erasing shared natural space.\n\n"
        "In conclusion, affordable inner-city homes must expand steadily as populations grow, yet destroying public parks proves "
        "shortsighted. Compact vertical housing integrated carefully with protected green walkways and pocket gardens delivers "
        "healthier, cooler, and more equitable long-term urban development for working families and growing communities across every "
        "fast-developing metropolitan district today."
    )
    combined = client.post("/api/ielts-writing/evaluate-combined", json={
        "task1_id": "wt1_acad_chart",
        "task1_text": draft2,
        "task2_id": "wt2_urban_housing_parks",
        "task2_text": task2_essay,
    })
    assert combined.status_code == 200
    comb_data = combined.json()
    assert comb_data["sufficient_evidence"] is True
    assert comb_data["combined_band"] is not None
    assert "twice" in comb_data["weighting"].lower()
