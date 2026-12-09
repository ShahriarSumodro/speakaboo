# Speakaboo — Domain Rules

1. **Pedagogy & Corrections:**
   - Replies stay brief (1-2 sentences, <=200 chars) to maximize learner talk time.
   - Accuracy mode picks at most ONE high-priority error (`tenses_and_verbs` > `subject_verb_agreement` > `prepositions` > `articles` > `word_choice`).
   - Fluency mode sets `correction: null` and recasts naturally in the reply.
2. **Safety & Privacy:**
   - Every user message and AI reply passes `check_content_safety()`. Unsafe AI replies raise `SafetyError` and are replaced with safe fallbacks.
   - Kid band (`age_band == "kid"`) additionally filters mild profanity (`inappropriate_language`).
   - Raw audio is NEVER stored; `DELETE /api/privacy/user/{user_id}` purges all 16 user-scoped tables.
3. **Entitlements & Caps (v6):** only IELTS Passes (30/60/90 days) are sold; an active pass unlocks every character. Daily AI marks (Asia/Dhaka day): free = 1 Writing, 1 Speaking, 6 recordings, 6 conversations, 4 group replies; pass = 6 / 10 / 40 / 30 / 40. Re-marking a task already marked today is free (max 2). Nothing unlocks from a typed TrxID until the owner approves it. Referral rewards are paid only after the friend practises in 3 different lessons.
3b. **IELTS journey (`ielts_journey_v1`):** one class per day, read in order like a book (see `docs/COURSE_90_DAY_PLAN.md`). A day is done when every auto-marked question group of that class has been answered at least once; the next class is the first written day that is not done. Classes are taken in order: a day cannot be opened or answered until every earlier written day is done (HTTP 403 `finish_previous`; the app shows these as locked nodes on the path). Days 1-14 (Part 1) are free; later days need an active IELTS Pass (HTTP 402 otherwise). Each finished class adds its notebook card. Only full Speaking answers (Part 1/2/3) may be AI-marked inside a class (`ai_mark`); short writing tasks are self-checked against a checklist and a model answer, never given a fake band.
3a. **Legacy caps:**
   - Daily limits (Asia/Dhaka UTC+6): `FREE` = 10 min, `BASIC` (or active `plan` entitlement) = 30 min, `PREMIUM` = 120 min.
   - Locked characters allow a 120-second (2-minute) free trial before requiring unlock.
4. **Gamification & SRS:**
   - Streaks roll over at midnight `Asia/Dhaka` (UTC+6); 1-day miss can be saved by `streak_freeze_count`, otherwise the streak restarts at 1.
   - Leitner SRS intervals: Box 1 = 1d, Box 2 = 3d, Box 3 = 7d, Box 4 = 14d, Box 5 = 30d.
5. **Payments:**
   - Verification is idempotent on `payments.status == "completed"`.
   - Manual TrxID verification enforces global uniqueness of `transaction_id`.

## Care and topic safety (every talk path: live, `/conversation/turn`, group chat)
One function decides, `safety_with_care()` in `backend/engine/talk/care.py`:
- **Crisis** (wide pattern `CRISIS_PATTERN`: "don't want to live", "not wanting to live", "wish I was dead", "can't go on"…): the learner is always
  answered with care plus the Kaan Pete Roi helpline (09612-119911) and 999, never with a topic redirect. If the AI is unavailable, a fixed `CRISIS_REPLY`
  is spoken instead. The rest of that conversation stays gentle (no corrections, no catchphrases), the saved mood is the worst of the conversation, and the
  next greeting first asks how they are feeling.
- **Low** (sad, lonely, stressed): listening, no corrections, never a canned redirect even if a word trips the topic filter.
- **Topic filter** (`safety.py`): violence means violence against others ("kill someone", "how to make a bomb"), not ordinary words ("my heart hurts",
  "this exam is killing me", "a fight with my sister"). These rules came from a real simulated conversation in which "setbacks can hurt a lot", inside a
  disclosure of suicidal thoughts, got "let's keep our chat friendly".
- **Characters** never invent news or current events, stay neutral on politics, elections and religion, never claim a life outside their description,
  never write homework (they help the learner talk it through), and say honestly that they are AI characters.

## Corrections in live talk
Only real mistakes reach the learner (`clean_correction()` in `live.py`): never while the learner is low, never for answers under 4 words, never for
spelling, contractions ("It's" -> "It is") or one re-spelled name or acronym (speech-to-text errors, not the learner's).

## Rewards and review (90-day course)
- XP and streak: the first answer to each question earns 10 XP if right, 3 if wrong (trying counts); the first completion of a class adds 50 XP and saves
  the class's flashcard words to the learner's word list. Retaking a class or answering another variant of a question already answered earns nothing.
- Daily review answers (`style: "review"`) earn 2 XP, up to 10 answers a day, and count for the streak. Shadowing earns XP for the first 2 attempts per
  script per day. Nothing here may be farmed by repeating.
- Advertised class minutes are computed from the class (`engine/course/timing.py`); a test fails when they drift. They are for a typical B1 learner.
- Typed answers are compared with `engine/answer_norm.py` everywhere (course, listening, reading): case, spaces, trailing punctuation, apostrophes,
  hyphens and `7` vs `7.0` do not matter.
- Writing feedback (`/api/course/check-writing`) is never a band score and the learner's text is not stored.
- Requests are rate limited per signed-in learner (240 a minute), per address only for anonymous calls (120). Owner testing mode switches the limit off.
## Accounts (website + app)
- A learner is a guest (device id) or has an email account. Registering from a guest device keeps that learner and all progress; logging in on another device or on the website returns the same learner.
- Passwords are stored only as scrypt hashes. Login errors never reveal whether an email exists. An email maps to exactly one learner, and a device that already has an account cannot be re-claimed by a new registration.

## Owner testing mode
`REVIEW_UNLOCK_ALL=true` (set by `scripts/dev.ps1`) removes every limit: daily conversation/marking/recording quotas, the daily minutes and cost caps, the
2-minute trial on locked characters, the extra-explanation cap, the IELTS Pass lock on course days, the in-order lock and the request rate limit. Code: `backend/engine/account/testing_mode.py`.
Never enable it on a deployment with paying learners.
