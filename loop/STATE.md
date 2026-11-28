# Speakaboo Loop State

- **Current Phase:** Phase 3 — Features (Section 5 Order)
- **Current Task:** P3-04 — Listening (4 parts, 40 questions, plays once in Mock mode, every official Q-type, synthesized/TTS scripts, post-test transcript & explanations)
- **Next Exact Action:** Build `backend/engine/ielts_listening.py` (original 4-part 40-question sets covering every official IELTS Listening question type: multiple choice, matching, plan/map/diagram labelling, form/note/table/flow-chart/summary/sentence completion, and short answer; Mock mode plays-once lock, Learn mode replay/transcript, proving-line explanations, approximate band conversion), `backend/routes/listening_ielts.py`, SQLite `listening_attempts` + `delete_user_data`, Flutter models/ApiService/screen, and full tests.
- **Last Verified Baseline:**
  - Backend pytest: `197 passed` (2026-11-29)
  - `check_docs.py`: `PASSED`
  - Flutter analyze: `No issues found!`
  - Flutter test: `65/65 passed` (`flutter test --no-pub`)
- **Open Blockers for Owner (non-blocking for Phase 3 logic/content):**
  - **Q8:** Approve Sticker Pop Home Light & Dark screenshots before styling remaining screens in P4-03
  - **Q1–Q7:** Reference image, USB phone, pronunciation provider choice, calibration answers, pass price approval, Groq Orpheus TTS terms acceptance
