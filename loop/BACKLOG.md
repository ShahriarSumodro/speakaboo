# Speakaboo v4 — Backlog

| ID | Task | Status | Proof / Notes |
|---|---|---|---|
| P1-01 | Baseline check (tests, live `/health`, `GAP.md`, `PLAN.md`, `before-v4` tag, `speakaboo-v4` branch) | done | `178` pytest pass, `dart analyze` clean, `60` flutter tests pass, `/health` 200 OK, tag & branch created |
| P2-01 | Retire child/parent features & remove `rule_farmer` (Dwight) placeholder; establish 3 original characters | done | `177` pytest pass, `dart analyze` clean, `59` flutter tests pass, `check_docs.py` pass; `examiner_tariq`, `professor_anika`, `dhaka_detective` active |
| P2-02 | AI plug room (`brain`, `ears`, `voice`, `pronunciation` switchboard, zero provider leaks, cost logging, rate-limit handling, swap test) | done | `183` pytest pass, `test_ai_plug_room.py` + `test_ai_plug_room_provider_isolation` pass, `test_echo` swap proven, zero `groq` outside `providers/` & `config.py` |
| P2-03 | DB migrations, offline-safe progress, dropped-connection resume, 16+ privacy/delete-my-data, backups, error reporting | done | `186` pytest pass, `check_docs.py` pass, `dart analyze` clean, `61` flutter tests pass |
| P2-04 | Data-driven Content System + Content Studio web UI (owner login, `draft`/`ai_checked`/`teacher_checked`) | done | `188` pytest pass (`test_content_studio.py` + `check_docs.py` pass); `/studio` UI + `/api/content/items` honest status badges |
| P2-05 | Sticker Pop design tokens, fonts (`Bricolage Grotesque`, `DM Sans`, `Hind Siliguri`), and shared component library + gallery | done | Zero `Color(0x` outside `lib/theme/`; `check_docs.py` pass; `dart analyze` clean; `59/59` flutter tests pass (`playful_components_test.dart` + `widget_test.dart` Light & Dark tokens/WCAG) |
| P2-06 | Sticker Pop Home screen (Light + Dark) + screenshots/recording for owner approval | done | `check_docs.py` pass; `dart analyze` clean; `60/60` flutter tests pass (`home_sticker_pop_test.dart` renders & visually verifies `home_v4_light.png`, `home_v4_dark.png`, `home_v4_light_lower.png`); Q8 logged for owner approval before P4-03 restyle |
| P3-01 | Start: 16+ onboarding, try-before-signup, 4-skill diagnostic (band range), adaptive "Today" study plan | done | `194` pytest pass (`test_diagnostic_and_study_plan.py`), `check_docs.py` pass, `dart analyze` clean, `63/63` flutter tests pass (`diagnostic_study_plan_test.dart` + `widget_test.dart`) |
| P3-02 | Speaking: Parts 1/2/3, Learn vs. Mock, 4-criteria report (honest pronunciation note), band 8 rewrite, compare attempts, mic check, real situations | done | `196` pytest pass (`test_ielts_speaking.py` + architecture guardrails), `check_docs.py` pass, `dart analyze` clean, `64/64` flutter tests pass (`ielts_speaking_test.dart`) |
| P3-03 | Writing: Academic T1, General T1, Task 2, timer, word count, draft saving, 2x T2 weighting, line-by-line fixes, rewrite & compare | done | `197` pytest pass (`test_ielts_writing.py`), `check_docs.py` pass, `dart analyze` clean, `65/65` flutter tests pass (`ielts_writing_test.dart`) |
| P3-04 | Listening: 4 parts, 40 Qs, plays once in mock, all official Q-types, synthesized multi-voice audio, transcripts & explanations | done | `199` pytest pass (`test_ielts_listening.py` verifies all 4x40=160 Qs, 10 Q-types, proving lines, mock plays-once lock), `check_docs.py` pass, `dart analyze` clean, `66/66` flutter tests pass (`ielts_listening_test.dart`) |
| P3-05 | Reading: Academic & General, 40 Qs, 60 min, all official Q-types, highlighting, notes, proving-sentence explanations | doing | |
| P3-06 | Book part: lessons/worked examples for all skill Q-types, error-linked Grammar path, 5-word Vocab Loop w/ Bangla & reuse, Pronunciation ladder | todo | |
| P3-07 | Exams & Progress: question bank, bookmarks, "my mistakes", 4 Academic + 4 General full mocks, band conversion/rounding, progress charts | todo | |
| P3-08 | Characters: data-driven Examiner/Coach/Practice Friend + onboarding mascot, memory, 4th-character zero-code test, physical device hook | todo | |
| P3-09 | Habit & Money: light streak/XP/repair, free daily allowance, 30/60/90-day passes, Play Billing compliance, sandbox mode, About/disclaimer | todo | |
| P4-01 | Content Loop audit across all lessons & 4+4 mock sets | todo | |
| P4-02 | Scoring Honesty Loop (`eval/` suite: 3x consistency <=0.5 band, weak < middle < strong, nonsense/short rejection) | todo | |
| P4-03 | Apply approved Sticker Pop design to all remaining screens, large-font & Bangla check, real-phone Light/Dark verification, `FINAL_REPORT.md` | todo | |
