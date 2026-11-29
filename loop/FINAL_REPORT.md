# Speakaboo v4 — Build & Verification Report

## What Is Built & Verified Today
Every automated check passed on branch `speakaboo-v4` (backed up from tag `before-v4`):
- **Backend tests (`pytest`):** `211/211 passed`
- **API & doc parity (`scripts/check_docs.py`):** `PASSED`
- **Flutter code check (`dart analyze lib test`):** `No issues found!`
- **Flutter app tests (`flutter test --no-pub`):** `69/69 passed`

### Major Milestones Completed
1. **Honest Foundation & Cleanup (`P2-01` – `P2-04`)**
   - Retired child/parent features and removed the `rule_farmer` placeholder.
   - Built the 4-slot **AI Plug Room** (`brain`, `ears`, `voice`, `pronunciation`) behind one settings switchboard (proven swap test + zero vendor leaks), retry/queue resilience, voice caching, daily AI spend tracking, SQLite backups, and Content Studio (`/studio`) with honest `draft` / `ai_checked` / `teacher_checked` labels.
2. **Sticker Pop Design Base & Home Screen (`P2-05` – `P2-06`)**
   - Bundled `Bricolage Grotesque`, `DM Sans`, and `Hind Siliguri` fonts cleanly offline, built 16 shared Sticker Pop components, rebuilt Home Light & Dark (`design/after/home_v4_light.png`, `home_v4_dark.png`, `home_v4_light_lower.png`), and switched `MainShell` navigation.
3. **Complete 4-Skill IELTS + Fluency Suite (`P3-01` – `P3-09`)**
   - **Start:** 16+ onboarding, Academic/General tracks, try-before-signup, 4-skill diagnostic (honest Band range), and adaptive Asia/Dhaka "Today" study plan.
   - **Speaking:** Full Parts 1, 2 (60s prep + 120s talk), and 3 in Learn (`Stuck?` hints) vs. Mock mode, mic check, read-aloud, real-situation builder, verbatim transcript quotes, Band 8 rewrites, and explicit *"Pronunciation not scored"* notice.
   - **Writing:** 4 Academic Task 1 (chart, process, map, table), 4 General Task 1 letters, and 8 Task 2 essays with timers, word counts (150/250+), draft checkpoint saving, Task 2 2x weighting, and line-by-line fixes.
   - **Listening & Reading:** 4 Listening papers (160 original Qs, plays-once Mock lock, multi-voice scripts) + 4 Academic & 4 General Reading papers (320 original Qs, 60m timer, highlights/notes, proving-sentence evidence), all labelled *approximate*.
   - **The "Book" & Exams/Progress:** 7-stage lessons, error-linked Grammar Path, 5-word Vocabulary Loops with Bangla + active reuse + Leitner SRS, 6-step Pronunciation Ladder, Question Bank & Bookmarks, "My Mistakes", 4 Academic + 4 General Full Mocks with official half-band rounding, and Progress Analytics separating Effort (XP/streak) from Band estimates.
   - **Characters, Habit & Monetization:** Examiner (`Dr. Tariq Rahman`), Coach (`Professor Anika`), Practice Friend (`Detective Kabir`), Onboarding Mascot (`Mina`), learner memory, zero-code 4th-character addition proof, reserved physical hardware hook docs, configurable 30/60/90-day passes in sandbox mode, Google Play Billing Bangladesh compliance note, and *"Speakaboo is not affiliated with or endorsed by the IELTS owners"* in About & Store copy.
4. **Content Loop Audit & Scoring Honesty (`P4-01` – `P4-02`)**
   - Audited all 480 Listening/Reading questions, 14 Writing Band 8 samples (150+/250+ words verified), Speaking sets, Book & Characters.
   - Verified 3x repeatability (`<= 0.5` band spread), monotonic `weak < middle < strong` scoring, and honest refusal on empty/short/gibberish/copied-prompt submissions (`eval/test_samples.json`).

---

## Remaining Items Blocked On Your Input (`loop/QUESTIONS.md`)
All automated backend, content, and app logic work is done. Only the tasks below need your decision, account click, or hardware before finalizing `P4-03` & live release:

1. **Q8 (Blocking remaining UI restyle `P4-03`):** Approve the new Sticker Pop Home screen screenshots (`design/after/home_v4_light.png`, `home_v4_dark.png`, `home_v4_light_lower.png`) so I can roll that style onto all remaining screens.
2. **Q2 (Blocking live phone test):** Plug in your Android phone via USB with USB debugging enabled so we can verify mic/audio and take live device screenshots/recordings.
3. **Q7 (Blocking live AI voice audio):** Accept `canopylabs/orpheus-v1-english` terms in your Groq Console (free to accept).
4. **Q3 (Future spend):** Choose when to enable a paid pronunciation scoring service (recommended: Azure AI Speech at ~$1.00–$1.30/audio hour pay-as-you-go).
5. **Q4:** Provide 30+ real examiner-marked Speaking/Writing scripts when available to move scores from *"AI practice estimate"* to teacher-calibrated validation.
6. **Q5:** Confirm final 30/60/90-day pass prices (currently 299 / 499 / 699 BDT in sandbox mode) and Play Billing vs direct APK billing before disabling sandbox mode.
7. **Q1:** Optional visual reference picture at `design/reference/reference.jpg`.
