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

## Round 2 — 2026-11-28 (P2-01: Retire Child/Parent & Establish 3 Original Characters)
- **Actions:**
  - Retired `routes/parent.py`, `parent_dashboard_screen.dart`, `parent_summary.dart`, `/set-parent-pin`, `/verify-parent-pin`, `/parental-consent`, and `kid` age-band/child-goal UX without deleting any DB tables or user rows.
  - Removed `rule_farmer.json` (Dwight/sitcom placeholder) and created `examiner_tariq.json` (Dr. Tariq Rahman — calm, neutral Examiner). Updated `professor_anika.json` (Coach) and `dhaka_detective.json` (Detective Kabir — Practice Friend) with data-driven `role`, `teaching_style`, `rules`, `missions`, `bangla_greeting`, `face_states`, and `ai_disclaimer`.
  - Updated `safety.py`, `placement.py`, `privacy.py`, `device_pairing_screen.dart` (empty state without mock toys), `character_face.dart`, and all test suites.
- **Proof:** Backend pytest `177/177` pass; `check_docs.py` pass; `dart analyze` clean; Flutter test `59/59` pass; zero leftover `rule_farmer`/`Reggie`/`parent_dashboard` refs in product code.
- **Scores:** P2-01 completeness `9.5/10` (all requirements verified).
- **Next:** Execute **P2-02** (AI Plug Room).
