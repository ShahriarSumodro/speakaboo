# Speakaboo Loop State

- **Current Phase:** Phase 3 — Features (Section 5 Order)
- **Current Task:** P3-07 — Exams & Progress: question bank with filters, bookmarks, "my mistakes", Section Mocks & 4 Academic + 4 General Full Mocks, official IELTS overall band rounding + approximate labels, progress by skill/Q-type/error/time, old vs new answers, exam countdown
- **Next Exact Action:** Add additional unique Writing Academic T1, General T1 letters, and Task 2 prompts in `backend/engine/ielts_writing.py` so every 4 Academic + 4 General full mock has unique L/R/W/S sections; build `backend/engine/exams_and_progress.py` + `backend/routes/exams.py` + SQLite `bookmarks` & `full_mock_attempts` (with `delete_user_data` purge), plus Flutter `ielts_exams_models.dart`, `ApiService`, `IeltsExamsProgressScreen`, and tests.
- **Last Verified Baseline:**
  - Backend pytest: `202 passed` (2026-11-29)
  - `check_docs.py`: `PASSED`
  - Flutter analyze: `No issues found!`
  - Flutter test: `68/68 passed` (`flutter test --no-pub`)
- **Open Blockers for Owner (non-blocking for Phase 3 logic/content):**
  - **Q8:** Approve Sticker Pop Home Light & Dark screenshots before styling remaining screens in P4-03
  - **Q1–Q7:** Reference image, USB phone, pronunciation provider choice, calibration answers, pass price approval, Groq Orpheus TTS terms acceptance
