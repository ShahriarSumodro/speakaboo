# Speakaboo Loop State

- **Current Phase:** Phase 2 — Foundation
- **Current Task:** P2-03 — DB migrations, offline-safe progress, dropped-connection resume, 16+ privacy/delete-my-data, backups, error reporting
- **Next Exact Action:** Add additive SQLite migrations for IELTS learner fields + offline-safe pending sync queue/resume + backups (`backend/engine/backup.py`), wire Flutter offline-safe progress & draft/session resume after dropped connections + error reporting, verify with tests, and commit on `speakaboo-v4`.
- **Last Verified Baseline:**
  - Backend pytest: `183 passed` (2026-11-28)
  - `check_docs.py`: `PASSED`
  - Provider isolation grep: `0` leaks outside `providers/` & `config.py`
  - Flutter analyze: `No issues found!`
  - Flutter test: `59/59 passed`
- **Open Blockers for Owner (non-blocking for Phase 2 backend/foundation work):**
  - `design/reference/reference.jpg` missing (using Section 9 written spec meanwhile)
  - Android phone not connected via USB (`adb devices` empty)
  - Accept Groq Orpheus TTS terms in Groq Console (`canopylabs/orpheus-v1-english`)
  - Pronunciation provider choice/key, 30+ examiner-marked calibration answers, pass price confirmation
