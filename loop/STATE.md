# Speakaboo Loop State

- **Current Phase:** Phase 2 — Foundation
- **Current Task:** P2-04 — Data-driven Content System + Content Studio web UI (owner login, `draft`/`ai_checked`/`teacher_checked`)
- **Next Exact Action:** Design & implement `backend/engine/content_store.py` (strict JSON schema for lessons, questions, answers, explanations, audio scripts, characters, missions, mock sets with `review_status`: `draft`/`ai_checked`/`teacher_checked` + Content Loop validator), `backend/routes/studio.py` (Content API + owner-authenticated Content Studio web page `/studio`), verify with tests, and commit on `speakaboo-v4`.
- **Last Verified Baseline:**
  - Backend pytest: `186 passed` (2026-11-28)
  - `check_docs.py`: `PASSED`
  - Flutter analyze: `No issues found!`
  - Flutter test: verifying P2-03 (`offline_sync_test.dart` + full suite)
- **Open Blockers for Owner (non-blocking for Phase 2 backend/foundation work):**
  - `design/reference/reference.jpg` missing (using Section 9 written spec meanwhile)
  - Android phone not connected via USB (`adb devices` empty)
  - Accept Groq Orpheus TTS terms in Groq Console (`canopylabs/orpheus-v1-english`)
  - Pronunciation provider choice/key, 30+ examiner-marked calibration answers, pass price confirmation
