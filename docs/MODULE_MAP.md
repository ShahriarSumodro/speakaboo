# Speakaboo — Module Map

| Area | Backend Files | Flutter Files |
|------|--------------|---------------|
| Conversation & Turn Pipeline | `backend/engine/conversation.py`, `backend/routes/conversation.py` | `app/lib/providers/conversation_provider.dart`, `app/lib/screens/talk_screen.dart` |
| Grammar Correction | `backend/engine/correction.py` | `app/lib/widgets/correction_chip.dart`, `correction_detail_sheet.dart` |
| Safety & Moderation | `backend/engine/safety.py` | — |
| AI Plug Room (Brain/Ears/Voice/Pronunciation) | `backend/providers/base.py`, `registry.py`, `resilience.py`, `unconnected_pronunciation.py`, `second_test_adapter.py`, `groq_stt.py`, `groq_llm.py`, `groq_tts.py`, `mock.py` | — |
| Characters & Prompts | `backend/engine/characters.py`, `backend/routes/characters.py`, `backend/characters/*.json` | `app/lib/screens/characters_screen.dart`, `character_detail_screen.dart`, `app/lib/models/character.dart` |
| Auth, Profile & PIN | `backend/engine/auth_token.py`, `backend/routes/auth.py` | `app/lib/providers/auth_provider.dart`, `app/lib/services/auth_storage.dart`, `app/lib/screens/profile_screen.dart` |
| Usage Caps & Entitlements | `backend/routes/usage.py`, `backend/routes/conversation.py` | `app/lib/models/usage_info.dart`, `app/lib/widgets/pass_paywall.dart` |
| Gamification, Streaks, Missions | `backend/engine/gamification.py`, `missions.py`, `level.py`, `placement.py` | `app/lib/screens/learn_screen.dart`, `onboarding_screen.dart` |
| IELTS Band, 4-Skill Diagnostic & Study Plan | `backend/engine/ielts_band.py`, `diagnostic.py`, `study_plan.py`, `backend/routes/diagnostic.py` | `app/lib/models/diagnostic_models.dart`, `app/lib/screens/onboarding_screen.dart` |
| IELTS Speaking (Parts 1–3, Mock/Learn, Criteria) | `backend/engine/ielts_speaking.py`, `backend/routes/speaking_ielts.py` | `app/lib/models/ielts_speaking_models.dart`, `app/lib/screens/ielts_speaking_screen.dart` |
| IELTS Writing (Academic T1, General Letter, Task 2) | `backend/engine/ielts_writing.py`, `backend/routes/writing_ielts.py` | `app/lib/models/ielts_writing_models.dart`, `app/lib/screens/ielts_writing_screen.dart` |
| IELTS Listening (4 Parts, 40 Qs, Mock Lock) | `backend/engine/ielts_listening.py`, `backend/routes/listening_ielts.py`, `backend/data/listening/listen_set_1.json` | `app/lib/models/ielts_listening_models.dart`, `app/lib/screens/ielts_listening_screen.dart` |
| IELTS Reading (4+4 x 40 Qs, Highlights/Notes) | `backend/engine/ielts_reading.py`, `backend/routes/reading_ielts.py`, `backend/data/reading/read_acad_1.json` | `app/lib/models/ielts_reading_models.dart`, `app/lib/screens/ielts_reading_screen.dart` |
| IELTS Book (7-Stage Lessons, Grammar Path, 5-Word Vocab Loop, Pronunciation Ladder) | `backend/engine/ielts_book.py`, `backend/routes/book_ielts.py` | `app/lib/models/ielts_book_models.dart`, `app/lib/screens/ielts_book_screen.dart` |
| IELTS Exams & Progress (4+4 Full Mocks, Question Bank, Bookmarks, Mistakes, Analytics) | `backend/engine/exams_and_progress.py`, `backend/routes/exams.py` | `app/lib/models/ielts_exams_models.dart`, `app/lib/screens/ielts_exams_progress_screen.dart` |
| Vocabulary & Leitner SRS | `backend/engine/vocabulary.py` | `app/lib/screens/vocabulary_screen.dart`, `app/lib/models/learning_models.dart` |
| Shadowing, Scenarios, Topics | `backend/engine/shadowing.py`, `scenarios.py`, `topics.py`, `backend/routes/learning.py` | `app/lib/screens/shadowing_screen.dart` (Scenarios/Topics screens removed in v6; their backend routes remain, unused by the app) |
| Payments & Billing | `backend/providers/payment.py`, `backend/routes/payment.py` | `app/lib/widgets/pass_paywall.dart` |
| Privacy & Data Portability | `backend/routes/privacy.py` | `app/lib/screens/settings_screen.dart` |
| Content System & Studio | `backend/engine/content_store.py`, `backend/routes/studio.py` | — |
| Database | `backend/repositories/sqlite_repo.py`, `backend/models/user.py`, `learning.py` | — |
| Config & Secrets | `backend/config.py`, `.env.example` | `app/lib/config/app_config.dart`, `app/lib/config/theme.dart` |
| Sticker Pop Theme & UI Kit | — | `app/lib/theme/speakaboo_theme.dart`, `app/lib/widgets/sticker/sticker.dart`, `app/lib/screens/today_screen.dart`, `app/lib/screens/practice_screen.dart`, `app/lib/screens/main_shell.dart`, `app/lib/widgets/friendly_error.dart` |
| Course content (Book → Chapter → Topic → variants) | `backend/engine/course_store.py`, `backend/routes/course.py`, `backend/content/courses/*` | `app/lib/models/course_models.dart`, `app/lib/screens/learn_screen.dart`, `app/lib/screens/topic_screen.dart` |
| Adaptive learning rules (variant rotation, mastery, next-up, teaching style) | `backend/engine/adaptive.py` | — |
| AI rubric marking (Writing/Speaking) | `backend/engine/rubric_scoring.py` | — |
| Content pipeline (PDF → JSON) | `backend/engine/content_generation.py`, `pipeline/extract_pdf.py`, `pipeline/plan_topics.py`, `pipeline/generate.py`, `scripts/validate_content.py` | — |
| Listening audio builder | `backend/engine/ielts_listening.py`, `scripts/build_listening_audio.py` | `app/lib/screens/ielts_listening_screen.dart` |
| Daily lesson loop (Recall → Learn → Practise → Produce → Fix → Reflect) | `backend/engine/daily_loop.py`, `backend/routes/course.py` (`/daily-plan`) | `app/lib/screens/today_screen.dart`, `app/lib/models/course_models.dart` |
| Weakness focus → next-up (mistakes and rubric criteria steer Learn) | `backend/engine/learner_focus.py`, `backend/engine/adaptive.py` | — |
| Per-skill band trend | `backend/routes/progress.py`, `backend/repositories/sqlite_repo.py` (`list_marked_attempts`) | `app/lib/widgets/band_trend_card.dart` |
| Daily AI quota (free vs pass, free redo) | `backend/engine/ai_quota.py` | `app/lib/widgets/pass_paywall.dart`, `app/lib/widgets/friendly_error.dart` |
| Reminders (opt-in, one a day, Asia/Dhaka) | — | `app/lib/services/notification_service.dart`, `app/lib/screens/settings_screen.dart` |
| First-run onboarding with spoken estimate | — | `app/lib/screens/onboarding_screen.dart` |
| Practice hub & navigation (Today · Learn · Practice · Me) | — | `app/lib/screens/practice_screen.dart`, `app/lib/screens/main_shell.dart` |
