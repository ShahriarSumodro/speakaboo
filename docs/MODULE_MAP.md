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

**App** (`app/lib/`)
- `app/` — the shell (bottom tabs: Today · Journey · Practice · Me).
- `core/` — `api/` (the `ApiService`, one `part` file per area), `services/`, `state/`, `config/`, `theme/`, `l10n/`.
- `data/models/` — data classes (no Flutter UI imports).
- `ui/` — the one widget kit (`ui/kit/`) and shared widgets.
- `features/<area>/` — each screen with its own widgets.
- `app/test/` mirrors this (`core/`, `features/<area>/`).

## Where each feature lives

| Area | Backend Files | Flutter Files |
|------|--------------|---------------|
| IELTS journey (90 days read like a book; one class per day; notebook; Part 1 free) | `backend/engine/course/journey.py`, `backend/engine/course/course_store.py`, `backend/routes/course.py`, `backend/content/courses/ielts_journey_v1/` | `app/lib/features/journey/journey_screen.dart`, `app/lib/features/journey/class_screen.dart`, `app/lib/features/journey/course_question_card.dart`, `app/lib/data/models/journey_models.dart`, `app/lib/data/models/course_models.dart`, `app/lib/core/api/course_api.dart` |
| Adaptive rules (variant rotation, mastery, teaching style) | `backend/engine/course/adaptive.py` | — |
| Answer-key check for new content | `backend/engine/course/answer_key_check.py`, `scripts/check_answer_keys.py`, `scripts/validate_content.py` | — |
| Today (home: journey card, streak, exam countdown) | — | `app/lib/features/today/today_screen.dart` |
| Navigation shell | — | `app/lib/app/main_shell.dart`, `app/lib/features/practice/practice_screen.dart` |
| IELTS Speaking (Parts 1–3, Mock/Learn, Criteria) | `backend/engine/ielts/speaking.py`, `backend/routes/ielts_speaking.py` | `app/lib/features/ielts/ielts_speaking_screen.dart`, `app/lib/data/models/ielts_speaking_models.dart` |
| IELTS Writing (Academic T1, General Letter, Task 2) | `backend/engine/ielts/writing.py`, `backend/routes/ielts_writing.py` | `app/lib/features/ielts/ielts_writing_screen.dart`, `app/lib/data/models/ielts_writing_models.dart` |
| IELTS Listening (4 parts, 40 Qs, audio built once) | `backend/engine/ielts/listening.py`, `backend/routes/ielts_listening.py`, `backend/content/practice/listening/listen_set_1.json`, `scripts/build_listening_audio.py` | `app/lib/features/ielts/ielts_listening_screen.dart`, `app/lib/data/models/ielts_listening_models.dart` |
| IELTS Reading (4+4 x 40 Qs, highlights/notes) | `backend/engine/ielts/reading.py`, `backend/routes/ielts_reading.py`, `backend/content/practice/reading/read_acad_1.json` | `app/lib/features/ielts/ielts_reading_screen.dart`, `app/lib/data/models/ielts_reading_models.dart` |
| Vocabulary & grammar drills (grammar path, 5-word loop, pronunciation ladder) | `backend/engine/ielts/drills.py`, `backend/routes/ielts_drills.py` | `app/lib/features/ielts/ielts_book_screen.dart`, `app/lib/data/models/ielts_book_models.dart` |
| Mocks, question bank, bookmarks, mistakes, analytics | `backend/engine/ielts/exams.py`, `backend/routes/exams.py` | `app/lib/features/ielts/ielts_exams_progress_screen.dart`, `app/lib/data/models/ielts_exams_models.dart` |
| AI rubric marking (Writing/Speaking) and spam check | `backend/engine/ielts/rubric_scoring.py`, `backend/engine/ielts/text_checks.py`, `backend/engine/ielts/band.py` | — |
| Conversation & turn pipeline | `backend/engine/talk/conversation.py`, `backend/routes/conversation.py` | `app/lib/features/talk/talk_screen.dart`, `app/lib/features/talk/conversation_provider.dart`, `app/lib/core/api/conversation_api.dart` |
| Grammar correction, hints, session summary | `backend/engine/talk/correction.py` | `app/lib/features/talk/correction_chip.dart`, `app/lib/features/talk/hint_sheet.dart`, `app/lib/features/talk/session_summary_sheet.dart` |
| Safety & moderation | `backend/engine/talk/safety.py` | — |
| Characters & prompts | `backend/engine/talk/characters.py`, `backend/routes/characters.py`, `backend/content/characters/` | `app/lib/features/characters/characters_screen.dart`, `app/lib/features/characters/character_detail_screen.dart`, `app/lib/data/models/character.dart` |
| Level estimate for conversation | `backend/engine/talk/level.py` | — |
| Group chat, device stream (backend only) | `backend/engine/talk/group_chat.py`, `backend/routes/group_chat.py`, `backend/routes/device.py` | — |
| Shadowing | `backend/engine/talk/shadowing.py`, `backend/routes/learning.py`, `backend/content/practice/shadowing_scripts.json` | `app/lib/features/shadowing/shadowing_screen.dart` |
| XP, streaks, referrals | `backend/engine/progress/gamification.py`, `backend/routes/learning.py` | `app/lib/features/profile/profile_screen.dart` |
| Vocabulary notebook (Leitner) | `backend/engine/progress/vocabulary.py`, `backend/routes/learning.py` | `app/lib/features/vocabulary/vocabulary_screen.dart`, `app/lib/data/models/learning_models.dart` |
| Per-skill band trend | `backend/routes/progress.py` | `app/lib/features/profile/band_trend_card.dart`, `app/lib/features/profile/share_progress_card.dart` |
| Auth & profile | `backend/engine/account/auth_token.py`, `backend/routes/auth.py` | `app/lib/core/state/auth_provider.dart`, `app/lib/core/services/auth_storage.dart`, `app/lib/data/models/user_profile.dart` |
| Daily AI quota (free vs pass, free redo) | `backend/engine/account/ai_quota.py` | `app/lib/features/paywall/pass_paywall.dart`, `app/lib/ui/friendly_error.dart` |
| Usage caps | `backend/routes/usage.py` | `app/lib/data/models/usage_info.dart` |
| Payments (IELTS Pass, manual TrxID) | `backend/providers/payment.py`, `backend/routes/payment.py` | `app/lib/features/paywall/pass_paywall.dart`, `app/lib/core/api/account_api.dart` |
| Owner sign-in (payment review, metrics) | `backend/routes/owner.py` | — |
| Privacy & data deletion | `backend/routes/privacy.py` | `app/lib/features/settings/settings_screen.dart` |
| Telemetry, product metrics, backups | `backend/engine/account/telemetry.py`, `backend/engine/account/product_metrics.py`, `backend/engine/account/backup.py`, `backend/routes/telemetry.py` | `app/lib/core/services/analytics_service.dart` |
| Diagnostics (owner/dev: live health probes) | `backend/routes/debug.py`, `backend/routes/health.py` | `app/lib/features/settings/diagnostics_screen.dart`, `app/lib/ui/dev_server_dialog.dart` |
| AI Plug Room (Brain/Ears/Voice/Pronunciation) | `backend/providers/base.py`, `backend/providers/registry.py`, `backend/providers/resilience.py`, `backend/providers/mock.py` | — |
| Database | `backend/repositories/sqlite_repo.py`, `backend/models/user.py`, `backend/models/learning.py` | — |
| Config & secrets | `backend/config.py`, `.env.example` | `app/lib/core/config/app_config.dart` |
| Theme & widget kit (Sticker Pop) | — | `app/lib/core/theme/speakaboo_theme.dart`, `app/lib/ui/kit/kit.dart`, `app/lib/ui/kit/character_avatar.dart`, `app/lib/ui/friendly_error.dart` |
| Reminders (opt-in, one a day, Asia/Dhaka) | — | `app/lib/core/services/notification_service.dart`, `app/lib/features/settings/settings_screen.dart` |
| Onboarding with spoken estimate | — | `app/lib/features/onboarding/onboarding_screen.dart` |
| Offline sync & cache | — | `app/lib/core/services/offline_sync_service.dart`, `app/lib/core/services/cache_service.dart` |
| Audio (record, play, on-device voice fallback) | — | `app/lib/core/services/audio_service.dart` |
