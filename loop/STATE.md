# Speakaboo Loop State

- **Current Phase:** Phase 3 — Features (Section 5 Order)
- **Current Task:** P3-02 — IELTS Speaking (Parts 1, 2 [1m prep + 2m talk], 3; Learn vs. Mock; 4-criteria honest report; Band 8 rewrite; compare attempts; mic check; real situations)
- **Next Exact Action:** Build `backend/engine/ielts_speaking.py` and `backend/routes/speaking_ielts.py` (data-driven Part 1/2/3 original cue-card & follow-up prompt sets, Learn mode `"Stuck?"` hints vs. Mock mode strict examiner behavior, honest 4-criteria IELTS evaluator quoting the user's own transcript, top 1–3 fixes, Band 8 sample rewrite, attempt history & diff comparison in SQLite, `pronunciation_scored=False` honesty, plus real-situation practice & mic/noise SNR check), wire Flutter models & `ApiService` routes + tests, and verify with pytest + `check_docs.py` + `dart analyze` + `flutter test`.
- **Last Verified Baseline:**
  - Backend pytest: `194 passed` (2026-11-28)
  - `check_docs.py`: `PASSED`
  - Flutter analyze: `No issues found!`
  - Flutter test: `63/63 passed` (`flutter test --no-pub`)
- **Open Blockers for Owner (non-blocking for Phase 3 logic/content):**
  - **Q8:** Approve Sticker Pop Home Light & Dark screenshots before styling remaining screens in P4-03
  - **Q1–Q7:** Reference image, USB phone, pronunciation provider choice, calibration answers, pass price approval, Groq Orpheus TTS terms acceptance
