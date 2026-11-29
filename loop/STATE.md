# Speakaboo Loop State

- **Current Phase:** Phase 4 — Quality Audits, Scoring Honesty & UI Rollout (Section 6 & Section 7)
- **Current Task:** P4-01 & P4-02 — Content Loop Audit across all 4 skills & 4+4 mocks + Scoring Honesty Loop (`eval/` suite: weak < middle < strong, 3x repeatability <= 0.5 band, honest short/nonsense refusal)
- **Next Exact Action:** Create `backend/tests/test_content_loop_audit.py` (auditing all 160 Listening Qs, 320 Reading Qs, 14 Writing tasks, Speaking sets, Book lessons & Vocab loops for single unambiguous answers, verbatim passage/script proof, natural Bangla, zero copyrighted leakage, and zero false `teacher_checked` flags) + `eval/test_samples.json` & `backend/tests/test_scoring_honesty_eval.py` (3x repeatability & ordering check).
- **Last Verified Baseline:**
  - Backend pytest: `205 passed` (2026-11-29)
  - `check_docs.py`: `PASSED`
  - Flutter analyze: `No issues found!`
  - Flutter test: `69/69 passed` (`flutter test --no-pub`)
- **Open Blockers for Owner (non-blocking for Phase 3 logic/content):**
  - **Q8:** Approve Sticker Pop Home Light & Dark screenshots before styling remaining screens in P4-03
  - **Q1–Q7:** Reference image, USB phone, pronunciation provider choice, calibration answers, pass price approval, Groq Orpheus TTS terms acceptance
