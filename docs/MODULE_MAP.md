# Speakaboo — Module Map

## Layout

**Backend** (`backend/`)
- `routes/` — one file per URL area (thin: validate, call the engine, shape the response).
- `engine/` — the rules, grouped by area:
  - `course/` — course content, the IELTS journey, adaptive rules, answer-key check
  - `ielts/` — Speaking, Writing, Listening, Reading, drills, mocks, band rounding, AI rubric marking
  - `talk/` — conversation turns, corrections, safety, characters, group chat, level, shadowing
  - `progress/` — XP/streaks, vocabulary notebook
  - `account/` — auth tokens, AI quota, backups, telemetry, product metrics
- `content/` — all learner content as data: `courses/` (the journey), `practice/` (listening/reading tests, shadowing scripts), `characters/`.
- `providers/` — the AI Plug Room (STT/LLM/TTS adapters) and payment gateway.
- `repositories/`, `models/` — the database layer.
- `tests/` — grouped the same way as `engine/` (`course/`, `ielts/`, `talk/`, `progress/`, `payments/`, `platform/`).

**App** (`app/`, Expo + React Native + TypeScript: one codebase for Android, iPhone and the website)
- `app/app/` — the screens, one file per URL (Expo Router): `(tabs)/` (Today · Journey · Practice · Me), `class/[topicId]`, `practice/*`, sign-in screens.
- `app/src/api/` — the typed API client (`client.ts` HTTP + auth retry, `index.ts` every endpoint, `types.ts`).
- `app/src/auth/` — accounts and sessions (guest, email sign-up/login).
- `app/src/theme/` — palettes (light/dark), fonts, spacing, `useLayout()` (sidebar on wide screens).
- `app/src/ui/` — the one component kit (Button, Card, Txt, Input, ...), logo, markdown.
- `app/src/features/` — pieces shared by several screens (question card, speak-and-mark, reports).
- `app/src/lib/` — audio (record/play), storage, journey helpers, `useAsync`.
- `app/tests/` — unit tests (vitest).

## Where each feature lives

| Area | Backend Files | App Files |
|------|--------------|-----------|
| IELTS journey (90 days read like a book; one class per day; notebook; Part 1 free) | `backend/engine/course/journey.py`, `backend/engine/course/course_store.py`, `backend/routes/course.py`, `backend/content/courses/ielts_journey_v1/` | `app/app/(tabs)/journey.tsx`, `app/app/class/[topicId].tsx`, `app/app/notebook.tsx`, `app/src/features/QuestionCard.tsx`, `app/src/lib/journey.ts` |
| Adaptive rules (variant rotation, mastery, teaching style) | `backend/engine/course/adaptive.py` | — |
| Answer-key check for new content | `backend/engine/course/answer_key_check.py`, `scripts/check_answer_keys.py`, `scripts/validate_content.py` | — |
| Today (home: journey card, streak, exam countdown) | — | `app/app/(tabs)/index.tsx` |
| Navigation shell (sidebar on laptops, bottom tabs on phones) | — | `app/app/(tabs)/_layout.tsx`, `app/app/_layout.tsx`, `app/app/(tabs)/practice.tsx` |
| First-run goal setting | — | `app/app/onboarding.tsx` |
| IELTS Speaking (Parts 1–3, Learn/Mock, criteria) | `backend/engine/ielts/speaking.py`, `backend/routes/ielts_speaking.py` | `app/app/practice/speaking.tsx`, `app/src/features/Speak.tsx`, `app/src/features/SpeakingReport.tsx` |
| IELTS Writing (Academic T1, General letter, Task 2) | `backend/engine/ielts/writing.py`, `backend/routes/ielts_writing.py` | `app/app/practice/writing.tsx` |
| IELTS Listening (4 parts, 40 Qs, audio built once) | `backend/engine/ielts/listening.py`, `backend/routes/ielts_listening.py`, `backend/content/practice/listening/listen_set_1.json`, `scripts/build_listening_audio.py` | `app/app/practice/listening.tsx`, `app/src/features/TestParts.tsx` |
| IELTS Reading (4+4 x 40 Qs) | `backend/engine/ielts/reading.py`, `backend/routes/ielts_reading.py`, `backend/content/practice/reading/read_acad_1.json` | `app/app/practice/reading.tsx`, `app/src/features/TestParts.tsx` |
| Vocabulary & grammar drills (grammar path, 5-word loop, pronunciation ladder) | `backend/engine/ielts/drills.py`, `backend/routes/ielts_drills.py` | `app/app/practice/drills.tsx` |
| Mocks, question bank, bookmarks, mistakes, analytics | `backend/engine/ielts/exams.py`, `backend/routes/exams.py` | `app/app/practice/mocks.tsx` |
| AI rubric marking (Writing/Speaking) and spam check | `backend/engine/ielts/rubric_scoring.py`, `backend/engine/ielts/text_checks.py`, `backend/engine/ielts/band.py` | — |
| Conversation & turn pipeline (free talk) | `backend/engine/talk/conversation.py`, `backend/routes/conversation.py` | `app/app/practice/talk.tsx` |
| Grammar correction, hints, session summary | `backend/engine/talk/correction.py` | `app/app/practice/talk.tsx` |
| Safety & moderation | `backend/engine/talk/safety.py` | — |
| Characters & prompts | `backend/engine/talk/characters.py`, `backend/routes/characters.py`, `backend/content/characters/` | `app/app/practice/talk.tsx` (partner picker) |
| Level estimate for conversation | `backend/engine/talk/level.py` | — |
| Group chat, device stream (backend only) | `backend/engine/talk/group_chat.py`, `backend/routes/group_chat.py`, `backend/routes/device.py` | — |
| Shadowing | `backend/engine/talk/shadowing.py`, `backend/routes/learning.py`, `backend/content/practice/shadowing_scripts.json` | `app/app/practice/shadowing.tsx` |
| XP, streaks, referrals | `backend/engine/progress/gamification.py`, `backend/routes/learning.py` | `app/app/(tabs)/me.tsx` |
| Vocabulary notebook (Leitner) | `backend/engine/progress/vocabulary.py`, `backend/routes/learning.py` | `app/app/practice/words.tsx` |
| Per-skill band trend | `backend/routes/progress.py` | `app/app/(tabs)/me.tsx` |
| Accounts: guest, email sign-up and login (same learner on the app and the website) | `backend/routes/auth.py`, `backend/engine/account/auth_token.py`, `backend/engine/account/passwords.py` | `app/src/auth/index.tsx`, `app/app/login.tsx`, `app/app/register.tsx`, `app/app/welcome.tsx` |
| Daily AI quota (free vs pass, free redo) | `backend/engine/account/ai_quota.py` | `app/app/paywall.tsx` |
| Usage caps | `backend/routes/usage.py` | — |
| Payments (IELTS Pass, manual TrxID) | `backend/providers/payment.py`, `backend/routes/payment.py` | `app/app/paywall.tsx` |
| Owner sign-in (payment review, metrics) | `backend/routes/owner.py` | — |
| Privacy & data deletion | `backend/routes/privacy.py` | `app/app/(tabs)/me.tsx` |
| Telemetry, product metrics, backups | `backend/engine/account/telemetry.py`, `backend/engine/account/product_metrics.py`, `backend/engine/account/backup.py`, `backend/routes/telemetry.py` | — |
| Health and debug probes | `backend/routes/debug.py`, `backend/routes/health.py` | — |
| The website (exported app served by the backend) | `backend/main.py` (`WEB_DIST_DIR`), `Dockerfile` | `app/package.json` (`build:web`) |
| AI Plug Room (Brain/Ears/Voice/Pronunciation) | `backend/providers/base.py`, `backend/providers/registry.py`, `backend/providers/resilience.py`, `backend/providers/mock.py` | — |
| Database | `backend/repositories/sqlite_repo.py`, `backend/models/user.py`, `backend/models/learning.py` | — |
| Config & secrets | `backend/config.py`, `.env.example` | `app/src/api/client.ts` (server address detection) |
| Theme & component kit | — | `app/src/theme/index.tsx`, `app/src/theme/palette.ts`, `app/src/ui/index.tsx`, `app/src/ui/Brand.tsx` |
| Audio (record, play, device voice) | — | `app/src/lib/audio.ts` |
| One-command dev start, checks | `scripts/dev.ps1`, `scripts/verify_all.ps1`, `scripts/check_docs.py` | — |
