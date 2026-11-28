# Speakaboo Loop State

- **Current Phase:** Phase 3 — Features (Section 5 Order)
- **Current Task:** P3-05 — Reading (Academic & General, 40 Qs, 60 min, every official Q-type incl. TFNG/YNNG/headings/info/features/sentence-endings/completions/diagram/short answer, highlights & notes, proving-sentence explanations)
- **Next Exact Action:** Build `backend/engine/ielts_reading.py`, 4 original Academic + 4 original General 40-question Reading papers in `backend/data/reading/` (every official IELTS Reading Q-type represented, every answer verified with `proving_sentence`), `backend/routes/reading_ielts.py`, SQLite `reading_attempts` + `reading_annotations` (highlights/notes purged on delete-my-data), Flutter models/ApiService/screen with passage highlighting & notes + 60m countdown, and comprehensive tests.
- **Last Verified Baseline:**
  - Backend pytest: `199 passed` (2026-11-29)
  - `check_docs.py`: `PASSED`
  - Flutter analyze: `No issues found!`
  - Flutter test: `66/66 passed` (`flutter test --no-pub`)
- **Open Blockers for Owner (non-blocking for Phase 3 logic/content):**
  - **Q8:** Approve Sticker Pop Home Light & Dark screenshots before styling remaining screens in P4-03
  - **Q1–Q7:** Reference image, USB phone, pronunciation provider choice, calibration answers, pass price approval, Groq Orpheus TTS terms acceptance
