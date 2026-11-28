# Speakaboo v4 — Master Plan

## Guiding Principles
- Build the **foundation first** (AI plug room, DB migrations, offline-safe progress, content schema + Content Studio, Sticker Pop design tokens + component gallery).
- Retire child/parent features (`parent_dashboard_screen.dart`, `routes/parent.py`, `kid` onboarding/prompts) and remove the Dwight/sitcom placeholder (`rule_farmer`) while keeping all existing DB data intact.
- Never copy external exam materials; write 100% original IELTS Academic & General Training content checked by the Content Loop (`draft` -> `ai_checked` -> `teacher_checked`).
- Label every AI score honestly as **"AI practice estimate"** (and Speaking as **"pronunciation not scored"** until a real pronunciation provider is connected and evaluated).

---

## Phase Overview

### Phase 1: Baseline & Audit (Done)
- Verified baseline tests (`178` backend pytest, `dart analyze` clean, `60` Flutter tests, live `/health` probe).
- Tagged `before-v4` at `b43fe66` and created branch `speakaboo-v4`.
- Produced `loop/GAP.md`, `loop/PLAN.md`, `loop/BACKLOG.md`, `loop/QUESTIONS.md`, `loop/DECISIONS.md`, `loop/LICENSES.md`.

### Phase 2: Foundation
1. **P2-01 — Retire Child/Parent & Dwight Placeholder:** Remove `rule_farmer`, unmount `routes/parent.py`, retire `parent_dashboard_screen.dart` and `kid` onboarding options without deleting user rows; replace with 3 original characters (`Examiner`, `Professor Anika` as Coach, `Detective Kabir` as Practice Friend).
2. **P2-02 — AI Plug Room:** Refactor `backend/providers/` into a strict switchboard (`brain`, `ears`, `voice`, `pronunciation`) reading settings (`config.py` + `providers/registry.py`). Zero provider names outside `backend/providers/` and `backend/config.py`. Add rate-limit queue/retry/TTS caching, cost logging per user & feature, daily limits, and a second test adapter swap proof.
3. **P2-03 — Reliability, Privacy & Backups:** Additive SQLite migrations, offline-safe progress sync & draft recovery after dropped connections, updated 16+ privacy policy + delete-my-data, structured error reporting, and automated SQLite backup utility.
4. **P2-04 — Content System & Content Studio:** Strict JSON/DB schema for lessons, question types, listening scripts, reading passages, writing prompts, speaking cue cards, mock sets, characters, and missions with status (`draft`, `ai_checked`, `teacher_checked`). Web-based Content Studio with owner login to add, edit, and review items.
5. **P2-05 — Sticker Pop Design System & Gallery:** Implement Section 9 color tokens (Light/Dark/System), `Bricolage Grotesque` + `DM Sans` + `Hind Siliguri` typography, dot grid, 2px outlines, `(4,5)` zero-blur shadows, and all shared components in `DebugGalleryScreen`.
6. **P2-06 — Sticker Pop Home Screen & Approval Gate:** Build the v4 Home screen (Light + Dark), verify on device/screenshots, and present to the owner for design approval before styling remaining screens. (Meanwhile continue backend/content/logic tasks.)

### Phase 3: Core IELTS & Fluency Features (Order per Section 5)
1. **P3-01 — Start (Onboarding, 4-Skill Diagnostic, Study Plan):** Exam type (data-driven), target band, exam date, daily minutes, Bangla toggle, try-before-signup, 4-skill diagnostic returning band range, and adaptive "Today" study plan.
2. **P3-02 — Speaking:** Full Part 1, Part 2 (1-min prep, up to 2-min talk), Part 3; Learn mode (hints, "Stuck?") & Mock mode (timed, no help); 4-criteria report (with "pronunciation not scored" honesty note), user-quote evidence, 1–3 fixes, band 8 version, "try again", compare attempts; mic/noise check; role-play, read aloud, shadowing, real-situation practice.
3. **P3-03 — Writing:** Academic Task 1 (charts/process/map data visuals), General Task 1 (letters), Task 2 (essays); timer, live word count, 150/250-word minimums, local draft auto-save; 4 criteria, line-by-line fixes, band 8 sample, rewrite & compare; Task 2 weighted 2x Task 1.
4. **P3-04 — Listening:** 4 parts, 40 questions, plays once in Mock mode, every official question type, original audio scripts synthesized via voice adapter (varied voices/accents where licensed), post-test transcript + explanations.
5. **P3-05 — Reading:** Academic & General, 40 questions, 60-min timer, every official question type (TFNG, YNNG, matching headings/info/features/endings, completions, diagram labels, short answer), text highlighting, notes, and proving-sentence explanations.
6. **P3-06 — The "Book" Part:** Lessons + strategy + worked example + weak vs. strong + guided practice + timed test + review for every skill & question type; Grammar path linked to user's own errors; 5-word Vocabulary Loop (collocations, story with Bangla help, quiz, reuse in speaking/writing, Leitner SRS); Pronunciation Ladder.
7. **P3-07 — Exams, Question Bank & Progress:** Filterable question bank, bookmarks, "my mistakes"; section mocks & 4 Academic + 4 General full mocks; approximate L/R band table + official overall half-band rounding; progress by skill, question type, error type, old vs. new answers, exam countdown.
8. **P3-08 — Data-Driven Characters & Device Hook:** Examiner, Coach, Practice Friend fully data-driven (prove temporary 4th character adds with zero code, then remove); memory of goal, weak points, last topic; "AI, can make mistakes" label; mascot for onboarding; documented unused physical device connection hook.
9. **P3-09 — Habit & Money:** Light streak, XP (separate from band!), daily missions, kind streak repair, reminders; free daily allowance + 30/60/90-day passes with configurable prices; Google Play Billing for Play Store (Bangladesh compliant) + sandboxed direct payment flow; no fake countdowns.

### Phase 4: Quality, Honesty & Final Polish
1. **P4-01 — Content Loop Pass:** Separate validation pass verifying all lessons and 4+4 full mocks for single unambiguous answers, text/audio provability, originality, natural English & Bangla.
2. **P4-02 — Scoring Honesty Loop (`eval/`):** Weak/middle/strong original answers across skills run 3x each; verify <=0.5 band variance, strict `weak < middle < strong` ordering, and rejection of nonsense/off-topic/copied-prompt/too-short inputs.
3. **P4-03 — Sticker Pop Full App Styling & Device Verification:** Apply approved Sticker Pop theme across all screens (calm mode for Reading/Writing/Listening/Mocks/Talk), check Bangla & large font scaling, verify on real phone in Light & Dark, and write `loop/FINAL_REPORT.md`.
