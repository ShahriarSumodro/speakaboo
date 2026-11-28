# Speakaboo v4 — Round Log

## Round 1 — 2026-11-28 (Phase 1: Check What Exists)
- **Actions:**
  - Verified git history & `.env` hygiene (`gsk_` never committed; `.env` & `speakaboo.db` untracked).
  - Created safety tag `before-v4` on `b43fe66` and switched to branch `speakaboo-v4`.
  - Ran full baseline suite:
    - Backend pytest (`TEST_MODE=true`): **178/178 passed** (`10.57s`).
    - `dart analyze lib test`: **No issues found!**.
    - `flutter test --no-pub`: **60/60 passed**.
    - Live `uvicorn` server startup & `GET /health`: **200 OK** (`status=ok`, `users=243`, Groq STT/LLM/TTS).
  - Audited all Flutter screens, theme, widgets, backend routes, engines, providers, and DB layer against v4 Section 1 & Section 9.
  - Checked official `ielts.org` scoring/rounding rules, Google Play Billing policy for Bangladesh, Azure/SpeechAce pronunciation pricing, and SIL OFL 1.1 font licenses.
  - Created `loop/GAP.md`, `loop/PLAN.md`, `loop/BACKLOG.md`, `loop/QUESTIONS.md`, `loop/DECISIONS.md`, `loop/LICENSES.md`, `loop/STATE.md`.
- **Scores:** Baseline build health `10/10` (all existing checks pass); v4 IELTS & Sticker Pop readiness `2/10` (pre-v4 child/general speaking app).
- **Next:** Commit Phase 1 loop files, then execute **P2-01** (Retire child/parent features & `rule_farmer`, establish 3 original characters).
