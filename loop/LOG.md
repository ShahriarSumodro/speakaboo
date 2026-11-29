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

## Round 3 — 2026-11-28 (P2-02: AI Plug Room)
- **Actions:**
  - Built 4-slot AI Plug Room in `backend/providers/`: `base.py` (`brain`, `ears`, `voice`, `pronunciation`), `registry.py` (single switchboard), `unconnected_pronunciation.py` (honest "Pronunciation not scored" socket), `second_test_adapter.py` (`test_echo` adapter), `resilience.py` (bounded concurrency queue, rate-limit retry with friendly errors, `VoiceAudioCache` memory+disk).
  - Removed all direct `Groq*` / `Mock*` imports from `routes/conversation.py`, `routes/characters.py`, `routes/learning.py`, and `cli_chat.py`. Added `test_ai_plug_room_provider_isolation` guardrail.
  - Added `ai_cost_logs` table, `log_ai_cost`, `get_user_daily_cost_usd`, `get_cost_summary`, and daily user cost limit enforcement (`429` budget message).
  - Updated `/health` and `/api/usage/{user_id}/daily` and `/api/conversation/summary` with pronunciation socket status and cost info.
  - Discovered real Groq Orpheus TTS requires org admin terms acceptance in Groq Console; added **Q7** to `loop/QUESTIONS.md`.
- **Proof:** `183/183` backend pytest pass (including `test_ai_plug_room.py` swap proof, cache, retry, cost limits, and isolation test); `check_docs.py` pass; zero `groq` matches outside `providers/` and `config.py`.
- **Scores:** P2-02 completeness `9.5/10` (all plug room requirements proven).
- **Next:** Execute **P2-03** (DB migrations, offline-safe progress, dropped-connection resume, backups, error reporting).

## Round 4 — 2026-11-28 (P2-03: Reliability, Migrations, Backups, Error Reporting)
- **Actions:**
  - Added additive `user_profiles` migrations (`exam_type`, `target_band`, `exam_date`, `bangla_help_enabled`, `onboarding_completed`) preserving existing user rows without data loss.
  - Added `session_checkpoints` table + `/api/reliability/checkpoint/{user_id}` endpoints + `/api/reliability/error-report`, integrated into `DELETE /api/privacy/user/{user_id}`.
  - Added `backend/engine/backup.py` (`sqlite3.Connection.backup()`, `PRAGMA integrity_check`, pruning).
  - Added Flutter `OfflineSyncService` (`saveAndSyncCheckpoint`, `loadCheckpoint`, `flushPending`) + updated `UserProfile` & `ApiService`.
- **Proof:** `186/186` backend pytest pass; `check_docs.py` pass; `dart analyze` clean; `offline_sync_test.dart` + full Flutter test run passing.
- **Scores:** P2-03 completeness `9.5/10`.
- **Next:** Execute **P2-04** (Data-driven Content System + Content Studio web UI).

## Round 5 — 2026-11-28 (P2-04: Content System & Content Studio)
- **Actions:**
  - Built `backend/engine/content_store.py` (`ContentItem` Pydantic schema per kind, `ContentStore`, `run_structural_content_check` Content Loop validator, `draft` / `ai_checked` / `teacher_checked` statuses).
  - Built `backend/routes/studio.py` (`/studio` owner web UI, `/api/studio/login`, `/api/studio/items` CRUD, `/ai-check`, and `/api/content/items` student feed with honest review badges).
  - Fixed `main.py` 422 `validation_exception_handler` to use `jsonable_encoder(exc.errors())`.
- **Proof:** Verified in `test_content_studio.py` + full backend suite (`check_docs.py` pass).
- **Scores:** P2-04 completeness `9.5/10`.
- **Next:** Execute **P2-05** (Sticker Pop design tokens, fonts, shared component library & gallery).

## Round 6 — 2026-11-28 (P2-05: Sticker Pop Design System & Component Library)
- **Actions:**
  - Replaced legacy tokens in `app/lib/theme/speakaboo_theme.dart` with the Sticker Pop Light/Dark theme (`#F7F5EE`/`#FFFFFF`/`#121116`/`#55535C`, Dark `#1B1A21`/`#26242E`/`#F7F5EE`/`#BAB7C4`/`#F4F1E8`/`#000000`, accents `#E8641C`/`#D4F03C`/`#FFCC3D`/`#3FC0EA`, `Bricolage Grotesque` + `DM Sans` + `Hind Siliguri`, 2px outlines, `(4,5)` zero-blur shadows).
  - Built 16 shared components in `app/lib/widgets/sticker/` (`DotBackground`, `StickerCard`, `PopButton`, `PillLabel`, `HighlightHeadline`, `CharacterStage`, `StatSticker`, `TopicTicker`, `StickerHeader`, `StickerBottomNav`, `StickerInput`, `StickerSheet`, `StickerDialog`, `StickerProgressBar`, `StickerEmptyState`, `StickerLoadingState`, `StickerErrorState`).
  - Rewrote `DebugGalleryScreen` and updated Light/Dark token + WCAG contrast + gallery tests. Restored uncommitted glitch in `topics_screen.dart`.
- **Proof:** Zero hardcoded `Color(0x` outside `lib/theme/`; `check_docs.py` PASSED; `dart analyze lib test` clean; `flutter test --no-pub` `59/59 passed`.
- **Scores:** P2-05 completeness `9.5/10`.
- **Next:** Execute **P2-06** (Sticker Pop Home Screen Light + Dark + Design Approval Gate screenshots).

## Round 7 — 2026-11-28 (P2-06: Sticker Pop Home Screen Light & Dark + Design Gate Screenshots)
- **Actions:**
  - Bundled SIL OFL 1.1 `BricolageGrotesque`, `DMSans`, and `HindSiliguri` `.ttf` fonts in `app/assets/fonts/` and declared them in `app/pubspec.yaml` & `speakaboo_theme.dart` so typography renders reliably offline and in headless widget captures.
  - Rebuilt `HomeScreen` (`DotBackground`, `StickerHeader`, `PillLabel` track/Bangla badges, `HighlightHeadline`, stacked primary/secondary `PopButton`s, lime `CharacterStage` with sunny character halo and real `StatSticker`s, `TopicTicker`, Today's Focus `StickerProgressBar`, 2x2 live practice modes grid, and `Study Partners` strip with `StickerLoadingState` / `StickerEmptyState`) and switched `MainShell` bottom bar to `StickerBottomNav`.
  - Generated Light, Dark, and scrolled-lower screenshots (`design/after/home_v4_light.png`, `home_v4_dark.png`, `home_v4_light_lower.png`), visually inspected them, and caught & fixed 3 visual bugs (Dark `StatSticker` text contrast, `HighlightHeadline` `IntrinsicWidth` underline width, and `StickerProgressBar` full-width track at 0%).
  - Added **Q8** in `loop/QUESTIONS.md` asking the owner to review and approve the Home screenshots before applying Sticker Pop to all remaining screens (`P4-03`), while continuing unblocked Phase 3 engine & content tasks.
- **Proof:** `check_docs.py` PASSED; `dart analyze lib test` No issues found; `flutter test --no-pub` `60/60 passed`; screenshots visually verified.
- **Scores:** P2-06 completeness `9.5/10` (pending Q8 owner approval & phone recording when USB device connected).
- **Next:** Execute **P3-01** (Start: 16+ onboarding, try-before-signup, 4-skill diagnostic returning band range, adaptive "Today" study plan).

## Round 8 — 2026-11-28 (P3-01: Start — 16+ Onboarding, Try-Before-Signup, 4-Skill Diagnostic & Adaptive Study Plan)
- **Actions:**
  - Created `backend/engine/ielts_band.py` with official half-band rounding (`.25`->`.5`, `.75`->whole), weighted Writing calculation (`(T1 + 2*T2)/3`), range formatting, and approximate 40-question Listening / Academic Reading / General Reading conversion tables.
  - Created `backend/engine/diagnostic.py` with data-driven `EXAM_TRACKS` (`ielts_academic`, `ielts_general`, extensible for PTE/TOEFL/Cambridge), 100% original 4-skill diagnostic prompts, gibberish/too-short refusal logic, and explicit `pronunciation_scored: False` honesty.
  - Created `backend/engine/study_plan.py` generating `Asia/Dhaka` countdown phases and weak-skill + mistake-linked "Today" study tasks within daily minute budgets and switchable Bangla hints.
  - Added `diagnostic_results` & `study_plan_progress` tables + privacy deletion in `sqlite_repo.py`, `get_optional_user_id` in `auth_token.py`, routes in `backend/routes/diagnostic.py`, and Flutter `diagnostic_models.dart` + `ApiService` + updated `OnboardingScreen`.
- **Proof:** `194/194` pytest pass; `check_docs.py` PASSED; `dart analyze` No issues found; `63/63` Flutter tests pass.
- **Scores:** P3-01 completeness `9.5/10`.
- **Next:** Execute **P3-02** (Full IELTS Speaking Parts 1/2/3, Learn vs. Mock, 4-criteria report, compare attempts, mic check, real situations).

## Round 9 — 2026-11-29 (P3-02: IELTS Speaking Parts 1/2/3, Learn vs. Mock, 4-Criteria Honest Report)
- **Actions:**
  - Built `backend/engine/ielts_speaking.py` with 4 original 3-Part IELTS Speaking sets (Part 1, Part 2 cue card 60s prep + 120s talk, Part 3), Learn Mode `"Stuck?"` scaffold vs. Mock Mode strict refusal, `READ_ALOUD_SCRIPTS`, custom `"Practise my real situation"` builder, PCM16/dBFS `analyze_mic_level` noise check, honest 4-criteria reporting (explicit `pronunciation_scored: False` — *"Pronunciation not scored"*), verbatim user transcript quotes, 1–3 fixes, Band 8 sample rewrite, and attempt comparison.
  - Added `speaking_attempts` table + `delete_user_data` purge in `sqlite_repo.py`, API routes in `backend/routes/speaking_ielts.py`, Flutter models (`ielts_speaking_models.dart`), `ApiService` endpoints, `IeltsSpeakingScreen`, and `ielts_speaking_test.dart`.
- **Proof:** `196/196` pytest pass; `check_docs.py` PASSED; `dart analyze` No issues found; `64/64` Flutter tests pass.
- **Scores:** P3-02 completeness `9.5/10`.
- **Next:** Execute **P3-03** (IELTS Writing: Academic T1 charts/process/map, General T1 letters, Task 2 essays, timers, word limits, draft checkpoints, 2x weighting, line-by-line fixes, Band 8 rewrite & compare).

## Round 10 — 2026-11-29 (P3-03: IELTS Writing Academic/General T1, Task 2, Timers, Drafts & 2x Weighting)
- **Actions:**
  - Built `backend/engine/ielts_writing.py` covering Academic Task 1 (chart table, 6-step process, 2005-vs-2025 town map), General Task 1 (formal/informal letters), and Task 2 essays with 150/250 word targets, honest under-length/copied-prompt/gibberish refusal, 4-criteria evaluation, line-by-line sentence fixes, Band 8 sample essays, rewrite attempt comparison, and exact 2x Task 2 combined scoring (`(T1 + 2*T2)/3`).
  - Added `writing_attempts` table + `delete_user_data` purge in `sqlite_repo.py`, API routes in `backend/routes/writing_ielts.py`, Flutter models (`ielts_writing_models.dart`), `ApiService` methods, and `IeltsWritingScreen` with countdown timer, live word counter, `OfflineSyncService` draft checkpointing, and `DataTable`/process/map views.
- **Proof:** `197/197` pytest pass; `check_docs.py` PASSED; `dart analyze` No issues found; `65/65` Flutter tests pass.
- **Scores:** P3-03 completeness `9.5/10`.
- **Next:** Execute **P3-04** (IELTS Listening: 4 parts, 40 questions, plays once in Mock mode, all official question types, transcripts & explanations).

## Round 11 — 2026-11-29 (P3-04: IELTS Listening 4x40 Sets, Mock Plays-Once, Multi-Voice Audio & Transcripts)
- **Actions:**
  - Authored 4 complete original 4-part, 40-question IELTS Listening tests (`backend/data/listening/listen_set_{1..4}.json`, 160 questions total) covering all 10 official IELTS Listening question types (`multiple_choice`, `matching`, `map_diagram_labelling`, `form_completion`, `note_completion`, `table_completion`, `flow_chart_completion`, `summary_completion`, `sentence_completion`, `short_answer`), every question linked verbatim to a `proving_line` in its dialogue/monologue script.
  - Built `backend/engine/ielts_listening.py` and `backend/routes/listening_ielts.py` enforcing Mock plays-once locks in SQLite (`listening_play_locks`), multi-voice TTS synthesis (`<= 200` chars via AI Plug Room), post-test approximate band grading & transcript reveal.
  - Wired Flutter `ielts_listening_models.dart`, `ApiService` endpoints, `IeltsListeningScreen`, and `ielts_listening_test.dart`.
- **Proof:** `check_docs.py` PASSED; `199/199` pytest pass; `dart analyze` No issues found; `66/66` Flutter tests pass.
- **Scores:** P3-04 completeness `9.5/10`.
- **Next:** Execute **P3-05** (IELTS Reading Academic & General 40 Qs, 60 min, all official question types, highlights/notes, proving-sentence explanations).

## Round 12 — 2026-11-29 (P3-05: IELTS Reading 4 Academic + 4 General 40-Question Tests, Highlights & Notes)
- **Actions:**
  - Authored 8 complete original 40-question IELTS Reading tests (`backend/data/reading/read_acad_{1..4}.json` + `read_gen_{1..4}.json`, 320 questions across 24 unique passages/sections) covering all 14 official IELTS Reading question types (`true_false_not_given`, `yes_no_not_given`, `matching_headings`, `matching_information`, `matching_features`, `matching_sentence_endings`, `multiple_choice`, `summary_completion`, `note_completion`, `table_completion`, `flow_chart_completion`, `sentence_completion`, `diagram_label_completion`, `short_answer`) with verbatim `proving_sentence` links.
  - Built `backend/engine/ielts_reading.py` & `backend/routes/reading_ielts.py` with separate Academic vs. General raw score conversions, passage highlight/note storage (`reading_annotations`), attempt history, and privacy deletion in `sqlite_repo.py`.
  - Wired Flutter `ielts_reading_models.dart`, `ApiService` endpoints, `IeltsReadingScreen` (60m timer, highlights & notes dialog, proving sentences), and `ielts_reading_test.dart`.
- **Proof:** `check_docs.py` PASSED; `201/201` pytest pass; `dart analyze` No issues found; `67/67` Flutter tests pass.
- **Scores:** P3-05 completeness `9.5/10`.
- **Next:** Execute **P3-06** (Book lessons/worked examples, error-linked Grammar path, 5-word Vocabulary Loop + reuse + SRS, Pronunciation Ladder).


## Round 13 — 2026-11-29 (P3-06: IELTS Book Lessons, Error-Linked Grammar, 5-Word Vocab Loop & Pronunciation Ladder)
- **Actions:**
  - Built `backend/engine/ielts_book.py` & `backend/routes/book_ielts.py` delivering:
    - 7-step IELTS Book lessons (`lesson`, `strategy`, `worked_example`, `weak_vs_strong`, `guided_practice`, `timed_test`, `review_checklist`) across Reading, Listening, Writing, and Speaking with switchable Bangla summaries and honest `review_status` (`ai_checked`).
    - Personalized Grammar Path built directly from the learner's logged `mistake_logs` (or clean starter foundation with honest note when no slips exist yet).
    - 5-Word Vocabulary Loops (`mitigate/tangible/feasible/deteriorate/pragmatic` and `consistent/disparity/scarcity/incentive/overlook`) with phonetics, collocations, bilingual EN/BN stories, quick quiz, active sentence reuse validation (`verify_vocab_reuse`), and automatic enrollment into SQLite Leitner SRS (`vocabulary_items` via `dhaka_date_add(1)`).
    - 6-Step Pronunciation Ladder (`hear_difference` -> `word` -> `phrase` -> `stress` -> `sentence` -> `talk`) with honest notice that automated phoneme scoring is not yet connected.
  - Wired `app/lib/models/ielts_book_models.dart`, `ApiService` endpoints, `IeltsBookScreen`, `app/test/ielts_book_test.dart`, and `docs/MODULE_MAP.md`.
- **Proof:** `check_docs.py` PASSED; `202/202` pytest pass (`test_ielts_book.py`); `dart analyze lib test` No issues found; `68/68` Flutter tests pass (`ielts_book_test.dart`).
- **Scores:** P3-06 completeness `9.5/10`.
- **Next:** Execute **P3-07** (Question Bank, Bookmarks, My Mistakes, 4 Academic + 4 General Full Mocks, Official Overall Rounding, Progress Analytics & Exam Countdown).


## Round 14 — 2026-11-29 (P3-07: Question Bank, Bookmarks, My Mistakes, 4+4 Full Mocks & Progress Analytics)
- **Actions:**
  - Expanded `backend/engine/ielts_writing.py` with additional original Academic Task 1 (campus commuting survey), 3 General Task 1 letters (semi-formal neighborhood library, informal visiting friend, formal parcel locker notice), and 6 Task 2 essays (3 Academic, 3 General) so **all 4 Full Academic Mocks and all 4 Full General Mocks** pair distinct Reading, Writing T1, Writing T2, Listening, and Speaking sets.
  - Added `question_bookmarks`, `exam_mistake_queue`, and `full_mock_attempts` SQLite tables, methods, and `delete_user_data` privacy purge in `backend/repositories/sqlite_repo.py`.
  - Built `backend/engine/exams_and_progress.py` & `backend/routes/exams.py`:
    - Filterable Question Bank across L/R/W/S & `ContentStore` Studio items (`draft`/`ai_checked`/`teacher_checked`).
    - Official IELTS Overall Band Score rounding (`.25` -> `.5`, `.75` -> whole) with honest incomplete-section refusal, approximate L/R labeling, and unconnected pronunciation notice.
    - `"My Mistakes"` queue built dynamically from wrong Reading/Listening items + logged Writing/Speaking error patterns, with review toggle.
    - Progress analytics by skill, question type, error type, chronological timeline, old-vs-new answer comparisons, and `Asia/Dhaka` exam countdown — strictly keeping XP/streaks separate from Band estimates.
  - Built Flutter `ielts_exams_models.dart`, `ApiService` exam/progress methods, `IeltsExamsProgressScreen`, `ielts_exams_progress_test.dart`, and updated `docs/MODULE_MAP.md`.
- **Proof:** `check_docs.py` PASSED; `203/203` pytest pass (`test_exams_and_progress.py`); `dart analyze lib test` No issues found; `69/69` Flutter tests pass (`ielts_exams_progress_test.dart`).
- **Scores:** P3-07 completeness `9.5/10`.
- **Next:** Execute **P3-08** (Data-driven Examiner/Coach/Practice Friend + onboarding mascot, learner memory, per-chat goals & target words, "AI, can make mistakes" label, zero-code temporary 4th character test, and documented hardware connection hook).


## Round 15 — 2026-11-29 (P3-08: Data-Driven Characters, Onboarding Mascot, Learner Memory, Zero-Code 4th Character Proof & Hardware Hook)
- **Actions:**
  - Authored `backend/characters/speakaboo_mascot.json` (`Mina (Guide)`, `role: "mascot"`) dynamically excluded from playable companions unless `include_mascot=true` (keeping core 3 playable companions: Examiner `Dr. Tariq Rahman`, Coach `Professor Anika`, Practice Friend `Detective Kabir`).
  - Enhanced `build_system_prompt`, `ConversationState`, and `/api/conversation/start` to inject persistent learner memory (`learner_goal`, logged `weak_points`, `last_topic`), per-chat `session_goal` & `target_words` (disabled in neutral Examiner mock mode), and explicit `ai_disclaimer` (`"AI character — can make mistakes. Practice estimate only."`).
  - Documented the unused physical companion hardware hook in `docs/ARCHITECTURE.md` alongside `DevicePairingScreen` and surfaced `aiDisclaimer` + clean error logging in `app/lib/screens/characters_screen.dart`.
  - Proved zero-code extensibility in `backend/tests/test_characters_v4.py` by dynamically dropping a temporary 4th character JSON (`Chef Zaman`), verifying `/api/characters/` and `/api/conversation/start` work cleanly without code edits, and deleting it cleanly afterward.
- **Proof:** `check_docs.py` PASSED; `204/204` pytest pass (`test_characters_v4.py`); `dart analyze lib test` No issues found; `69/69` Flutter tests pass.
- **Scores:** P3-08 completeness `9.5/10`.
- **Next:** Execute **P3-09** (Habit & Money: light streak/XP/kind repair, 30/60/90-day passes in configurable settings, sandbox/test billing mode, Play Billing Bangladesh compliance, About & store disclaimer).


## Round 16 — 2026-11-29 (P3-09: 30/60/90-Day Passes, Sandbox Mode, Play Billing Compliance & Mandatory IELTS Disclaimer)
- **Actions:**
  - Added configurable `pass_30_price_bdt`, `pass_60_price_bdt`, and `pass_90_price_bdt` settings in `backend/config.py` and wired `pass_30d`, `pass_60d`, and `pass_90d` purposes + dynamic 30/60/90-day entitlement expiries in `backend/providers/payment.py` and `backend/routes/payment.py`.
  - Enforced `sandbox_mode=True` default, transparent pricing with `no_fake_countdown=True`, and clear Google Play Billing compliance vs direct APK notes in `/api/payment/plans` and `docs/STORE_COPY.md`.
  - Updated `app/lib/screens/settings_screen.dart` to replace remaining legacy kid-safety subtitle with 16+ copy and prominently show `"Speakaboo is not affiliated with or endorsed by the IELTS owners."` in About & `docs/STORE_COPY.md`.
- **Proof:** `check_docs.py` PASSED; `205/205` pytest pass (`test_habit_and_money_v4.py`); `dart analyze lib test` No issues found; `69/69` Flutter tests pass.
- **Scores:** P3-09 completeness `9.5/10` (live payments kept cleanly in test/sandbox mode until owner approval per Section 0 & Section 5.9).
- **Next:** Execute **P4-01** (Content Loop Audit) and **P4-02** (`eval/` Scoring Honesty Loop), then summarize Q1–Q8 blockers & Phase 4 rollout status in `loop/FINAL_REPORT.md`.


## Round 17 — 2026-11-29 (P4-01 Content Loop Audit, P4-02 Scoring Honesty Eval & Blocker Hand-off)
- **Actions:**
  - Authored `backend/tests/test_content_loop_audit.py` auditing every authored Listening paper (160 Qs), Reading paper (320 Qs), Writing task (14 tasks), Speaking set, Book lesson, Vocab Loop, Pronunciation Ladder, and Character file for originality, verbatim evidence linking, genuine Bengali copy, exact Band 9.0 grading on answer keys, and zero fake `teacher_checked` flags. Caught & expanded Writing `band8_sample` essays so 100% meet `150`/`250` word IELTS minimums.
  - Authored `eval/test_samples.json` and `backend/tests/test_scoring_honesty_eval.py`: ran weak/middle/strong Speaking & Writing samples 3 times each; caught & calibrated `ielts_speaking.py` scoring ceiling so genuine Band 8 responses outscore Band 6 cleanly (`weak < middle < strong`), every 3-run spread stays `<= 0.5`, and all empty/too-short/gibberish/copied-prompt inputs return `sufficient_evidence=False`.
  - Checked `adb devices` (0 phones connected); `P4-03` full-screen Sticker Pop rollout & phone testing honestly paused behind **Q8** (Home screenshot sign-off) and **Q2** (Android device). Wrote plain-English summary in `loop/FINAL_REPORT.md`.
- **Proof:** `check_docs.py` PASSED; `211/211` pytest pass; `dart analyze lib test` No issues found; `69/69` Flutter tests pass.
- **Scores:** Backend + Content + Core Flutter Phase 2/3 & P4-01/P4-02 `10/10` verified; P4-03 awaiting **Q8** & **Q2**.
- **Next:** Stop cleanly and present `loop/FINAL_REPORT.md` blockers & next click-by-click steps to the owner.