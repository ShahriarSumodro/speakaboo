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

## Accounts (website + app)
- A learner is a guest (device id) or has an email account. Registering from a guest device keeps that learner and all progress; logging in on another device or on the website returns the same learner.
- Passwords are stored only as scrypt hashes. Login errors never reveal whether an email exists. An email maps to exactly one learner, and a device that already has an account cannot be re-claimed by a new registration.

## Owner testing mode
`REVIEW_UNLOCK_ALL=true` (set by `scripts/dev.ps1`) removes every limit: daily conversation/marking/recording quotas, the daily minutes and cost caps, the
2-minute trial on locked characters, the extra-explanation cap, the IELTS Pass lock on course days and the in-order lock. Code: `backend/engine/account/testing_mode.py`.
Never enable it on a deployment with paying learners.
