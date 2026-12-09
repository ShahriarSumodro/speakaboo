# Speakaboo — Agent Architecture Guide

> Start here before editing any file in `F:\Speakaboo`. Designed so you can locate, understand, and safely modify any feature without scanning the whole repo.

## 1. Repository Layout
- `backend/` — Python FastAPI backend (SQLite + Groq STT/LLM/TTS + Asia/Dhaka timezone rules).
  `routes/` (one file per URL area) → `engine/{course,ielts,talk,progress,account}/` (the rules) → `repositories/` (SQLite).
- `backend/content/` — all learner content as data: `courses/` (the IELTS journey), `practice/` (listening/reading tests, shadowing), `characters/`.
- `app/` — the Expo (React Native + TypeScript) client for Android, iPhone and the website: `app/` (screens, Expo Router), `src/api` (typed API client), `src/auth`, `src/theme`, `src/ui` (one component kit), `src/features`, `src/lib`, `tests/`.
- `scripts/` — `dev.ps1` (start backend + app with one command), `verify_all.ps1`, `check_docs.py`, `validate_content.py`, `check_answer_keys.py`, `build_listening_audio.py`.
- `eval/` — `run_live_eval.py` checks real-model scoring order/repeatability.
- `docs/` — Architecture, data flow, module map, API contract, domain rules, decisions, and per-module briefs (`docs/ai/`).
- `scripts/verify_all.ps1` — Runs backend pytest, the app type-check and unit tests, and `scripts/check_docs.py`.

## 2. How to Run Checks
- **All checks:** `powershell -ExecutionPolicy Bypass -File scripts/verify_all.ps1`
- **Backend tests:** `cd backend; $env:TEST_MODE="true"; C:\Users\User\AppData\Local\Python\bin\python.exe -m pytest tests/ -q --tb=short`
- **App type-check & tests:** `cd app; npx tsc --noEmit; npx vitest run`
- **Run everything for development:** `powershell -ExecutionPolicy Bypass -File scripts/dev.ps1` (then press `w` for Chrome, or scan the QR code with Expo Go)

## 3. Non-Negotiable Rules
1. **No mocks in product code:** `MockSttProvider`, `MockLlmProvider`, `MockTtsProvider` are strictly for `tests/` or `TEST_MODE=true`. Real providers must fail loudly with clear errors.
2. **No swallowed errors:** Never write `except: pass` or `catch (_) {}`. Log or surface errors.
3. **Layering boundaries:**
   - `backend/engine/`, `backend/models/`, `backend/repositories/`, `backend/providers/` must NEVER import `backend.routes`.
   - `app/src/api/` and `app/src/lib/` must NEVER import UI code (`src/ui`, `src/features`, `src/theme`); type-only imports are fine.
4. **API route parity:** Every URL in `app/src/api/*.ts` must match a `@router.*` endpoint in `backend/routes/*.py` (verified by `scripts/check_docs.py`).
5. **Asia/Dhaka timezone (`UTC+6`):** All streaks, daily caps, and Leitner review dates use `dhaka_today()` / `dhaka_date_add()`.
6. **TTS 200-char limit:** Groq Orpheus (`canopylabs/orpheus-v1-english`) rejects >200 chars; always split text via `ConversationEngine._split_text(..., max_chars=200)`.

## 4. Key Docs
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — System architecture & layer boundaries
- [docs/DATA_FLOW.md](docs/DATA_FLOW.md) — Turn pipeline (sync + SSE), auth, payments
- [docs/MODULE_MAP.md](docs/MODULE_MAP.md) — Where every feature lives
- [docs/API_CONTRACT.md](docs/API_CONTRACT.md) — All backend endpoints & the app's API client
- [docs/DOMAIN_RULES.md](docs/DOMAIN_RULES.md) — Pedagogical, safety, billing, and retention rules
- [docs/ROADMAP.md](docs/ROADMAP.md) — Phases status and what is next
- [docs/COURSE_90_DAY_PLAN.md](docs/COURSE_90_DAY_PLAN.md) — The 90-day IELTS journey: plan and what is built
- [docs/CHANGE_CHECKLIST.md](docs/CHANGE_CHECKLIST.md) — Before-you-commit checklist
- [docs/APP_SIMULATION.md](docs/APP_SIMULATION.md) — 20 simulated learners use the whole app: what they found, what was fixed, what is still open

## 5. More rules
7. **No fake scores:** IELTS Writing/Speaking bands come only from `engine/ielts/rubric_scoring.py` (AI against descriptors). If the AI fails, raise `ScoringUnavailable` (HTTP 503). Never reintroduce keyword/length heuristics as a score.
8. **Course content is JSON, validated:** new lessons/questions go in `backend/content/courses/` and must pass `python scripts/validate_content.py`. Only a human sets `teacher_checked`.
9. **Pre-build slow audio:** Listening audio is generated once by `scripts/build_listening_audio.py`, never per learner request at scale.

