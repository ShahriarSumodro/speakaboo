# Speakaboo Loop State

- **Current Phase:** Phase 3 — Features (Section 5 Order)
- **Current Task:** P3-03 — Writing (Academic T1 charts/process/map, General T1 letters, Task 2 essays; timer, word count, 150/250 mins, draft saving, 2x T2 weight, 4 criteria, line-by-line fixes, Band 8 sample, rewrite & compare)
- **Next Exact Action:** Build `backend/engine/ielts_writing.py`, `backend/routes/writing_ielts.py`, SQLite `writing_attempts` table + `delete_user_data` purge, Flutter `ielts_writing_models.dart`, `ApiService` endpoints, `IeltsWritingScreen` (Task 1 charts/process/map SVG data + General letters + Task 2 essays, live countdown timer, live word count 150/250 validation, draft checkpoint sync, Task 2 double-weighting math, line-by-line fixes, Band 8 sample, rewrite & attempt comparison) + comprehensive backend & Flutter tests.
- **Last Verified Baseline:**
  - Backend pytest: `196 passed` (2026-11-29)
  - `check_docs.py`: `PASSED`
  - Flutter analyze: `No issues found!`
  - Flutter test: `64/64 passed` (`flutter test --no-pub`)
- **Open Blockers for Owner (non-blocking for Phase 3 logic/content):**
  - **Q8:** Approve Sticker Pop Home Light & Dark screenshots before styling remaining screens in P4-03
  - **Q1–Q7:** Reference image, USB phone, pronunciation provider choice, calibration answers, pass price approval, Groq Orpheus TTS terms acceptance
