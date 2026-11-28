# Speakaboo Loop State

- **Current Phase:** Phase 2 — Foundation
- **Current Task:** P2-02 — AI Plug Room (`brain`, `ears`, `voice`, `pronunciation` switchboard, zero provider leaks, cost logging, rate-limit handling, swap test)
- **Next Exact Action:** Build `backend/providers/registry.py` (single switchboard for `brain`, `ears`, `voice`, `pronunciation`), add `PronunciationProvider` interface + `UnconnectedPronunciationProvider` socket ("pronunciation not scored"), add a second test adapter (`TestEcho*`) swapped solely via settings, remove all direct provider imports from `routes/` and `cli_chat.py`, add per-user/per-feature cost tracking & daily limits + TTS disk/memory caching + rate-limit queue/retry, and verify with automated tests + search proof.
- **Last Verified Baseline:**
  - Backend pytest: `177 passed` (2026-11-28)
  - `check_docs.py`: `PASSED`
  - Flutter analyze: `No issues found!`
  - Flutter test: `59/59 passed`
- **Open Blockers for Owner (non-blocking for Phase 2 backend/foundation work):**
  - `design/reference/reference.jpg` missing (using Section 9 written spec meanwhile)
  - Android phone not connected via USB (`adb devices` empty)
  - Pronunciation provider choice/key, 30+ examiner-marked calibration answers, pass price confirmation
