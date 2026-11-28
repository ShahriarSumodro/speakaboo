# Speakaboo v4 — Phase 1 Gap Analysis

> Baseline assessed on `2026-11-28` from commit `b43fe66` (tagged `before-v4`, working on branch `speakaboo-v4`).
> Verified baseline: Backend `pytest` **178/178 passed**; `dart analyze lib test` **No issues found!**; `flutter test --no-pub` **60/60 passed**; live `uvicorn` `/health` returned `200 OK` (`users: 243`, `turns: 0`, Groq STT/LLM/TTS configured).
> Existing screenshots in `design/before/` (14 files) and `design/after/` (9 PNG + 1 MP4) represent the pre-v4 "Playful" build; no real Android phone was attached via USB (`adb devices` empty) and `design/reference/reference.jpg` is not yet present.

---

## 1. Flutter Screens (`app/lib/screens/`)

| Screen | Status | Evidence & Reason vs. Section 1 & Section 9 |
|---|---|---|
| `main_shell.dart` | **REWORK** | 5 tabs (`Home`, `Talk`, `Characters`, `Missions`, `Profile`) use `PlayfulBottomNav`. Must evolve into IELTS 4-skill + Practice + Mock Exams + Study Plan + Profile navigation using Sticker Pop components. |
| `home_screen.dart` | **REPLACE** | Built around old "Playful" (`odommokids`) design (`Fredoka`/`Nunito`, `PlayfulCard`, `Farmer Reggie`, no IELTS band range, no exam countdown, no "Today" study plan, no 4-skill cards). Rebuild in **Sticker Pop** design (Section 9) and seek owner approval before styling other screens. |
| `onboarding_screen.dart` | **REPLACE** | Asks `age_band` (`Child 6-12`, `Teen 13-17`, `Adult 18+`) and `Child Confidence` goal; diagnostic is a single text field. Replace with 16+ IELTS/Fluency onboarding: exam type (`Academic` / `General Training` / `Fluency` — data-driven for future PTE/TOEFL/Cambridge), target band, exam date, daily minutes, Bangla on/off, try-before-signup, and 4-skill diagnostic with band range. |
| `talk_screen.dart` | **REWORK** | Calm speaking stage works well (`CharacterFace`, SSE streaming + retry, corrections), but lacks IELTS Speaking Part 1 / Part 2 (1-min prep + 2-min talk) / Part 3 flows, Learn vs. Mock mode, mic/noise check, shadowing/role-play/real-situation entry, and detailed band-criteria report with band-8 rewrite & attempt comparison. |
| `characters_screen.dart` & `character_detail_screen.dart` | **REWORK** | Loads characters from backend JSON and supports voice preview + trial, which aligns with data-driven characters. Must rework visuals to Sticker Pop, replace `rule_farmer` (Dwight/sitcom placeholder) with an original **Examiner**, keep/adapt **Professor Anika** (Coach) and **Detective Kabir** (Practice Friend), add Bangla greeting, role, memory, and "AI, can make mistakes" label. |
| `missions_screen.dart` | **REWORK** | Connected to `/api/learning/missions` and streaks, but geared to general conversation. Rework into "Today" adaptive study plan + light daily missions + kind streak repair tied to IELTS 4-skill weak points. |
| `topics_screen.dart` & `scenarios_screen.dart` | **REWORK** | Work end-to-end with backend JSON packs, but need IELTS Academic/General topics, "practise my real situation", and Sticker Pop styling. |
| `shadowing_screen.dart` | **REWORK** | Real STT scoring & WPM evaluation work. Rework into the **Pronunciation Ladder** (hear difference, word, phrase, stress, sentence, talk) and calm Sticker Pop UI, noting honestly when phoneme-level pronunciation scoring is unavailable. |
| `vocabulary_screen.dart` | **REWORK** | Leitner 5-box SRS works, but lacks the v4 **Vocabulary Loop** (5 words, collocations, short English story with toggleable Bangla help, quiz, and **reuse in speaking or writing**). |
| `profile_screen.dart` | **REWORK** | Displays XP/streak/usage and links to Parent Portal (`parent_dashboard_screen.dart`). Remove parent portal link, separate XP/streaks from IELTS band estimates (Hard Rule 7), add exam countdown, progress by skill/question type/error type, old vs. new answers, and "Speakaboo is not affiliated with or endorsed by the IELTS owners" in About. |
| `settings_screen.dart` | **REWORK** | Has Light/Dark/System theme toggle, reminder settings, dev server dialog, privacy policy, and delete-my-data (`auth.deleteAccount()`). Add Bangla help toggle, About/disclaimer, remove any child/parent wording, and restyle in Sticker Pop. |
| `parent_dashboard_screen.dart` | **RETIRE** | Child/parent feature (`Set 4-Digit Parent PIN`, "My child practiced..."). Retire per Phase 1.4 without deleting any real user data. |
| `device_pairing_screen.dart` | **REWORK** | Uses hardcoded mock toy list (`Speakaboo Toy (Puff)`, `Speakaboo Toy (Reggie)`). Remove mock data (Hard Rule 1) and keep only a clean, documented, unused connection point for the future physical device (Section 5.8). |
| `diagnostics_screen.dart` | **KEEP** | Real end-to-end health/auth/STT/LLM/TTS diagnostic screen (`Settings > Diagnostics`). Restyle later in Sticker Pop and update for the AI plug room. |
| `debug_gallery_screen.dart` | **REPLACE** | Showcases old `Playful*` widgets. Replace with Sticker Pop component gallery (Section 9: `StickerCard`, `PopButton`, `PillLabel`, `HighlightHeadline`, `DotBackground`, `CharacterStage`, `StatSticker`, `TopicTicker`, header, bottom nav, input, sheet, dialog, empty, loading, error). |
| *(Missing)* Diagnostic, Reading, Writing, Listening, Grammar Path, Question Bank, Mock Tests, Results | **REPLACE / NEW** | None of Listening, Reading, Writing, Grammar Path, Question Bank, Section/Full Mocks (4 Academic + 4 General), or IELTS Results exist yet. |

---

## 2. Flutter Theme, Widgets & Services (`app/lib/`)

| Module | Status | Evidence & Reason |
|---|---|---|
| `theme/speakaboo_theme.dart` & `config/theme.dart` | **REPLACE** | Uses `Fredoka` + `Nunito` and violet/cream `#FFF8F0` / `#6C4DF6` palette. Replace tokens with Sticker Pop palette (`#F7F5EE` / `#FFFFFF` / `#121116` / `#E8641C` / `#D4F03C` / `#FFCC3D` / `#3FC0EA` and dark `#1B1A21` / `#26242E` / `#F4F1E8`) and `Bricolage Grotesque` + `DM Sans` + `Hind Siliguri`. |
| `theme/theme_controller.dart` | **KEEP** | Persists `Light | Dark | System` cleanly in `SharedPreferences`. |
| `widgets/playful/*` | **REPLACE** | Old soft-pastel 3D widgets (`PlayfulCard`, `PlayfulButton`, etc.). Replace with Sticker Pop widget library in `lib/widgets/sticker/` (with 2px `#121116` outlines, hard `(4,5)` zero-blur offset shadows, tilt rules, reduce-motion support). |
| `widgets/character_face.dart` | **REWORK** | Custom painter supports blinking, listening, thinking, talking, celebrating, encouraging — good foundation, but must remove `rule_farmer` (Dwight/beet farmer) and render the 3 original characters + data-driven visual states (or asset sprites when provided). |
| `widgets/unlock_sheet.dart` & `services/billing/billing_provider.dart` | **REWORK** | Supports `play` and `direct` flavors (`bKash`/`Nagad`/Play). Must update plans to 30 / 60 / 90 day passes with server-configurable prices, enforce Google Play Billing rule for Bangladesh on Play builds, and keep payments in sandbox/test mode. |
| `services/api_service.dart`, `auth_storage.dart`, `cache_service.dart`, `audio_service.dart`, `notification_service.dart`, `providers/*` | **KEEP / EXTEND** | Solid auth retry on 401, local cache, audio recording/playback, and notifications. Extend for new IELTS modules, offline-safe progress/draft saving, and dropped-connection resume. |

---

## 3. Backend Providers & Engine (`backend/providers/`, `backend/engine/`)

| Module | Status | Evidence & Reason |
|---|---|---|
| `providers/base.py`, `groq_stt.py`, `groq_llm.py`, `groq_tts.py`, `mock.py` | **REWORK** | Interfaces exist (`SttProvider`, `LlmProvider`, `TtsProvider`), **but** provider wiring is duplicated in `routes/conversation.py`, `routes/characters.py`, and `routes/debug.py` (which import `Groq*Provider` and `Mock*Provider` directly). Phase 2 requires **AI plug room**: one switchboard (`brain`, `ears`, `voice`, `pronunciation`), provider names ONLY in adapters & settings, pronunciation socket ("pronunciation not scored" until wired), rate-limit queue/retry/TTS cache, and per-user/per-feature cost logging + daily limits. |
| `config.py` | **REWORK** | Centralizes `.env` config cleanly (`load_settings`), but needs AI plug-room provider switchboard settings, exam/pass pricing config, daily cost limits, and removal of child/kid-specific defaults. |
| `engine/characters.py` & `backend/characters/*.json` | **REWORK** | Data-driven JSON loading (`load_character`, `list_characters`) is strong. Must remove `rule_farmer.json` (Dwight placeholder), add original **Examiner** character, adapt `professor_anika.json` (Coach) and `dhaka_detective.json` (Practice Friend) for IELTS/fluency + Bangla greetings + memory fields + roles + "AI, can make mistakes" metadata, and ensure adding a 4th character requires zero code changes. |
| `engine/safety.py` | **REWORK** | Checks user & AI messages, but currently defaults `age_band="kid"`, has `kid_inappropriate_pattern`, and `CHARACTER_REDIRECT_MESSAGES` references `"rule_farmer"` and `"kabir_chowdhury"` (mismatch with `dhaka_detective`). Rework for 16+ learners while keeping core self-harm/violence/sexual/drugs/PII safety guards. |
| `engine/conversation.py` & `correction.py` | **REWORK** | Solid STT->Safety->LLM->Correction->Safety->TTS pipeline with 200-char TTS splitting (`_split_text`). Extend for IELTS Speaking Part 1/2/3, Learn vs. Mock mode, character memory (goal, weak points, last topic), and Bangla help. |
| `engine/placement.py` & `level.py` | **REWORK** | Heuristic A1-B2 placement & level estimator, referencing `"Reggie Rule Farmer"`. Rework into 4-skill IELTS diagnostic (band range estimate) + fluency level, keeping honesty rules for short inputs. |
| `engine/gamification.py`, `missions.py`, `vocabulary.py`, `shadowing.py`, `topics.py`, `scenarios.py` | **REWORK** | Good SQLite-backed `Asia/Dhaka` streaks, Leitner 5-box SRS, and JSON-loaded packs. Rework to power IELTS study plan ("Today"), 5-word Vocabulary Loop with Bangla stories & speaking/writing reuse, Pronunciation Ladder, and IELTS topics/real situations. |
| `engine/group_chat.py` | **RETIRE / KEEP BEHIND FLAG** | Experimental multi-character chat mentioning Farmer Reggie; keep disabled (`MULTI_CHARACTER_GROUP_CHAT=false`) or clean Reggie references. |
| `engine/device_transport.py` | **KEEP (UNUSED HOOK)** | Abstract `DeviceTransport` interface + stub. Document as the unused connection point for future physical hardware (Section 5.8). |
| `engine/auth_token.py`, `telemetry.py`, `experiments.py` | **KEEP / EXTEND** | Signed device tokens, crash/event telemetry, and stable bucketing work; extend telemetry for cost-per-user/per-feature logging and real error reporting. |

---

## 4. Backend Routes & Database (`backend/routes/`, `backend/repositories/`)

| Route / File | Status | Evidence & Reason |
|---|---|---|
| `routes/auth.py` | **REWORK** | Handles device auth, profile, and `set-parent-pin`/`verify-parent-pin`. Retire parent PIN routes after tagging (keeping DB data intact), and add IELTS target fields (`exam_type`, `target_band`, `exam_date`, `daily_minutes`, `bangla_help_enabled`, `onboarding_completed`). |
| `routes/parent.py` | **RETIRE** | Parent summary & child safety flags routes. Retire/unmount from `main.py` after tagging `before-v4` without dropping DB tables or deleting user data. |
| `routes/privacy.py` | **REWORK** | `export`, `delete`, `policy`, `parental-consent` work well (`DELETE /api/privacy/user/{user_id}`). Update policy copy from "children/parental" to 16+ IELTS/fluency learners while keeping zero raw audio storage & full delete-my-data. |
| `routes/conversation.py` | **REWORK** | Imports `Groq*Provider` and `Mock*Provider` directly (must move to AI plug room switchboard). Add IELTS Speaking Part 1/2/3 endpoints & band report endpoint. |
| `routes/characters.py` | **REWORK** | Imports `GroqTtsProvider` and `MockTtsProvider` directly (must use AI plug room `voice` switchboard). |
| `routes/debug.py` | **REWORK** | Imports `Groq*Provider` directly (must use AI plug room). |
| `routes/learning.py`, `usage.py`, `payment.py`, `health.py` | **REWORK / EXTEND** | Add cost/daily-limit tracking in `usage.py`, 30/60/90-day passes in `payment.py`, and IELTS skills/content/mock routes. |
| `repositories/sqlite_repo.py` | **REWORK / EXTEND** | 16 existing tables in WAL mode with `Asia/Dhaka` date helpers. Extend schema cleanly (additive migrations—never delete existing user data) for IELTS diagnostic, Reading/Listening/Writing/Speaking attempts, study plan, grammar path, content studio items with `draft`/`ai_checked`/`teacher_checked` status, AI cost logs, and backups. |
| *(New)* Content Studio, IELTS Reading/Writing/Listening/Mock/Grammar routes | **NEW** | Required by Phase 2 (Content Studio web page with owner login) and Phase 3 (Sections 5.1–5.7). |
