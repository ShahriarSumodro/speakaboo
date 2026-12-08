# Speakaboo v6 — Three-Lens Review & Launch Plan

Written 2026-12-08 against branch `speakaboo-v5` (commit `c0a6101`).
Status: **APPROVED and BUILT** (owner said go on 2026-12-08). What was done and what is still open: see the v6 section of `docs/ROADMAP.md` and `docs/KNOWN_ISSUES.md`. Owner decisions: 16+ IELTS-only; Free + IELTS Pass; Google sign-in postponed; no human teacher yet (AI checks content, only a human sets `teacher_checked`); phases 7-8 built as far as hardware/licences allow.

The three reviewers:
- **The Teacher (T)** — has taught English and other subjects for decades and knows learning science: memory, motivation, feedback, how to sequence material, and how to turn it into a digital course.
- **The Builder (B)** — senior app designer and developer. Covers layout, what belongs in the app, design systems, retention UX, security, and the structural problems that get more expensive the longer they wait.
- **The Operator (O)** — has built multi-million-user consumer apps. Covers market, pricing, habit loops and growth.

Every finding below was checked in the code. Each one gives a file or doc so it can be verified.

---

## 1. The Teacher's review

### What is genuinely good
- **Honest scoring.** Bands come from rubric-based AI with quoted evidence, and the app returns 503 instead of a fake number. That builds trust with learners, and most apps in this space don't do it.
- **The right building blocks exist.** There is Leitner spaced review, variant rotation (new questions on retry), mastery states (new/learning/weak/mastered), a "next up" reason, and capped AI "explain simpler / why was I wrong". Those are the right ingredients.
- **Short AI replies (≤200 chars)** keep the learner talking, which is what builds speaking fluency.
- **The Bangla support toggle** is right for the market. L1 scaffolding helps lower-level learners, and they can switch it off when they're ready.
- **One correction per turn** (accuracy mode) avoids flooding the learner with red marks.

### What is wrong from a learning point of view
1. **No single learning path, only a menu.** Home has 6 IELTS tiles, 4 fluency tiles, a mission, a plan and characters (`home_screen.dart:400-521`). Learners, beginners especially, don't know what to do next. Giving them a menu instead of a path is the biggest reason self-study apps lose learners.
2. **There are two "books"**: the new course in **Learn** and the legacy **IELTS Book** (`ielts_book.py`, 707 lines). They teach overlapping things in different formats, which splits the learner's attention.
3. **There is almost no content.** The course has 4 sample topics (`backend/content/courses/ielts_foundation_sample`). Reading passages are about 200 words and listening scripts about 1,000 characters (KNOWN_ISSUES #5). Real IELTS passages run 700–900 words. Practising short texts gives false confidence.
4. **No retrieval warm-up.** A session should start by recalling yesterday's material (spaced retrieval), then add new material. Right now the review queue sits on a separate Vocabulary screen.
5. **Mistakes don't feed back into teaching.** The "my mistakes" data exists, but `next_up` ignores Writing/Speaking errors (ROADMAP Phase 5 "Next"). Learners keep making the same mistakes.
6. **No visible progress on the skill itself.** There are XP and streaks, but no per-skill band trend over time. Adult exam learners stay motivated by seeing their competence grow, not by collecting points.
7. **Writing feedback ends with the score.** Good teaching asks for a **rewrite**: fix the one weakest paragraph and get it re-marked. A learner improves the most in that revision step.
8. **Speaking feedback has no repeat step.** After feedback, the learner should say the same answer again using the suggested upgrade, which is the shadowing idea applied to their own answer. Shadowing currently lives on a separate screen.
9. **The diagnostic is too thin to place anyone.** It asks for one short reading answer, one listening answer, 25 words of writing and *typed* "speaking" (`onboarding_screen.dart:159-185`). Typing doesn't measure speaking, so the speaking estimate isn't real.

### What the Teacher wants
A fixed **daily lesson loop** of about 15 minutes, the same shape every day:
**Recall** (3 spaced-review items) → **Learn** (one micro-concept, worked example) → **Practise** (retrieval questions, with feedback right away) → **Produce** (speak or write using the concept) → **Fix** (one correction, then redo) → **Reflect** (what improved, what's due tomorrow).

---

## 2. The Builder's review

### Design and structure
- **Home is overloaded.** It has about 15 tappable destinations of equal visual weight. A home screen should answer one question: what should I do now? One big **Today** card, a progress strip, and a short "More practice" list below.
- **4 tabs are right**, but **Learn** and the IELTS tiles on Home compete. Proposal: **Today · Learn · Practice · Me**. Today is the daily loop, Learn is the course, Practice holds the 4 skills, mocks and free talk, and Me is progress and settings.
- **Duplicate features to remove or merge** (KNOWN_ISSUES #6): Topics, Scenarios, Missions backend, `placement.py` / `level.py` (duplicates of `diagnostic.py`), the legacy IELTS Book, and the `debug_gallery_screen.dart` reachable in release builds. Every screen we keep costs maintenance, QA and learner attention.
- **Raw errors reach the learner.** Messages such as `Text('Diagnostic check failed: $e')` (`onboarding_screen.dart:273`, `profile_screen.dart:136`) show stack text. Replace them with friendly messages and a retry button, and log the details.
- **The daily reminder is fake.** `NotificationService` only saves the time to SharedPreferences and never schedules a notification. There's no notifications package in `pubspec.yaml`. The Settings screen says "reminder set", so it breaks the "no fake features" rule, and it removes the main retention lever.
- **The visual style** (the warm 60-30-10 "Sticker Pop" palette) is a good base. The fix is about hierarchy, not colour: one primary action per screen, more whitespace, and fewer cards.

### Security — fix before any real user or any real money
| # | Severity | Finding | Where |
|---|---|---|---|
| S1 | **Critical** | All 8 payment routes have **no authentication**. Checkout and manual-TrxID take `user_id` from the request body, so anyone can buy for or as anyone. | `routes/payment.py` |
| S2 | **Critical** | `POST /api/payment/refund` is unauthenticated. **Anyone can revoke anyone's paid pass.** | `routes/payment.py:376` |
| S3 | **Critical** | The webhook accepts any JSON with no signature check. Once live, a forged webhook grants premium. | `routes/payment.py:306` |
| S4 | High | `GET /entitlements/{user_id}` is readable by anyone (data leak). | `routes/payment.py:343` |
| S5 | **High (money)** | The expensive AI routes have no auth and no per-user quota: `writing/evaluate-combined`, `speaking/evaluate`, `speaking/transcribe`, `listening/part-audio` (TTS), `conversation/start, turn, stream-turn, hint, summary`. A short script can spend the whole Groq budget. | `routes/ielts_writing.py:84`, `routes/conversation.py:340`, … |
| S6 | High | **Account = device ID.** Reinstalling the app or changing phones loses all progress and **paid passes**. There's no recovery, which will cause refunds, 1-star reviews and support load. It also allows unlimited new accounts, so referral rewards can be farmed. | `routes/auth.py`, `auth_storage.dart` |
| S7 | Medium | `PAYMENT_SANDBOX_MODE` defaults to **true**. A production deploy that forgets the variable runs a fake gateway that approves payments. The default should be false in production, with startup failing loudly if it's misconfigured. | `config.py:269` |
| S8 | Medium | Rate limits and conversation state are in memory and per process (KNOWN_ISSUES #8). They break with more than one worker. | `main.py:44` |
| S9 | Medium | The device-token lifetime is 1 year with no revocation (ADR-002). Use shorter tokens with refresh tokens. | `engine/account/auth_token.py` |
| S10 | Low | `allow_headers=["*"]` with `allow_credentials=True`. Tighten it to the headers actually used. | `main.py:83-88` |

### Engineering health
- Good: layering rules, route-parity check, 232 + 72 tests, and a provider registry that can swap AI vendors.
- Missing for launch: crash reporting, minimal privacy-safe product analytics (D1/D7 can't be measured today), a Postgres migration path, and CI that runs `verify_all.ps1` on every push.

---

## 3. The Operator's review

### Market reality
- The real buyers are **16–30-year-olds in Bangladesh preparing for IELTS** for study abroad or migration. They have a deadline and real motivation, and they pay for results. IELTS runs about 48 test dates a year across 10 cities in Bangladesh (IDP Bangladesh).
- The strongest local competitor, 10 Minute School, sells **video courses with mock tests** (25 lectures, 10 Reading + 10 Listening mocks). Videos and mocks are easy to copy. **Individual speaking and writing feedback is not**, and it's what learners currently pay human tutors for. **That is the gap Speakaboo can win:** "An IELTS examiner in your pocket for Speaking and Writing, at about 1/20th the cost of a tutor."
- **Positioning conflict to fix now.** `LAUNCH_CHECKLIST.md` declares the target audience as children aged 6–12 with an Everyone rating, while the app says 16+ and sells IELTS. Listing it under Play's Families policy brings strict rules (no third-party analytics SDKs, more review) for an audience the app doesn't serve. **Declare 16+ and drop the kids framing.** A kids app could be a separate product later.

### Habit and retention
- The north-star metric should be **weekly learners who complete at least 3 daily lessons**. XP is a means, not the goal.
- **First-session magic:** within 90 seconds of install, the learner should **speak one Part 1 answer and get a band estimate with one concrete upgrade**. That "aha" moment converts. A 4-section form doesn't.
- **Working reminders** (local notifications at the learner's chosen time, at most 1 a day, with useful content such as "Your 3 review words are due"). Duolingo reports streak features improving D7 retention by double digits (Duolingo engineering blog). The streak exists, so the reminder that protects it has to exist too.
- **An exam-date countdown** turns a vague goal into urgency: "41 days to your test, and this week's focus is Writing Task 2."
- A **weekly progress report** (in-app plus a share card): band trend per skill, words learned and streak.

### Money
- **Pricing is muddled.** The monthly plan is 200 BDT, the 30-day pass 299 BDT, and a single character unlock 350 BDT (more than a month of the full plan) (`config.py:114-118`). That is too many products, and the prices contradict each other.
- Proposal: **Free**, which is the daily lesson plus 1 Speaking and 1 Writing mark per day, then **IELTS Pass** for 30, 60 or 90 days, which gives more marks, full mocks and all characters. **Drop separate character unlocks for launch.**
- **Show the paywall at the moment of value**, right after the learner sees their first marked essay or speaking feedback and wants more. Don't show it on a menu.
- **Payments must actually work.** Google Play Billing for the Play build, and bKash through a licensed aggregator (SSLCommerz or AamarPay) for the direct APK. These are owner actions (🔒).

### Growth
- **A shareable band card** ("Speaking estimate went 5.5 → 6.5 in 3 weeks") for Facebook and Messenger, where Bangladeshi students share things.
- **Referral rewards only after the friend completes 3 lessons**, and only for recoverable (signed-in) accounts. This stops farming (S6).
- **Bangla UI** for onboarding, the paywall and errors. Most of the market reads Bangla first.
- Later: a **coaching-centre (B2B) dashboard**. Centres in Dhaka would pay per seat for marked homework. That's a distribution channel, but only after B2C retention is proven.

---

## 4. The round table — where they disagreed and how it was resolved

**1. "Delete Free Talk and the characters. It's an IELTS app." (T) vs "Characters are the brand and the emotional hook." (O)**
→ **Resolved:** Keep characters, but each one gets a **job inside the learning loop**. Dr. Tariq is the examiner for mocks and band marking. Prof. Anika is the coach who runs the daily lesson. Kabir is the fluency friend for free talk, which is a reward after the daily lesson. No separate paid character unlocks at launch. The B (Builder) note: characters stay data-only (`backend/content/characters/*.json`).

**2. "Build Phase 7/8 (device, group chat, film clips) now. That's what makes it unique." (O) vs "No. Every dependency there is unresolved: hardware, licensing, cost." (B)**
→ **Resolved:** Freeze phases 7 and 8 until the product shows **D7 ≥ 20% and paying users**. Uniqueness at launch is the examiner-in-pocket.

**3. "Gamify everything: leagues, gems, hearts." (O) vs "Adult exam learners find that childish, and extrinsic points can crowd out real motivation." (T)**
→ **Resolved:** Keep streak, freeze and XP for consistency. **Headline the band trend.** No leagues and no hearts or energy limits (punishing mistakes works against learning). Celebrate *competence* ("You fixed article errors 3 times in a row") more than points.

**4. "Make the paywall aggressive, with a timer." (O) vs "That breaks trust, and the store copy already promises no fake urgency." (T, B)**
→ **Resolved:** No fake countdowns. Paywall at the value moment, plus a single honest exam-date offer ("Pass until your test date").

**5. "Wait for the full book before launching." (T) vs "Ship and learn from real users." (O)**
→ **Resolved:** Launch a **closed beta** with the course that exists plus the AI-generated, teacher-checked topics from the pipeline. That means about 30 topics covering the core question types, flagged as drafts until a human checks them. Move to an **open launch** once the owner's book is converted.

**6. "Security can wait until there are users." (O) vs "S1–S5 are 1–2 days of work now and a disaster later." (B)**
→ **Resolved unanimously:** Security goes first. One script against `/refund` or `/writing/evaluate-combined` on launch day could end the business.

---

## 5. The plan — phases (to be executed only after owner says GO)

Each phase ends with `scripts/verify_all.ps1` green and its own commit.

### Phase A — Make it safe (Builder) · ~2 days
- A1 Require `get_current_user_id` on every payment route. Take `user_id` from the token, never from the body. (S1)
- A2 Make `/refund` studio-owner (admin) only. (S2)
- A3 Webhook signature verification interface. Unsigned webhooks are rejected when not in sandbox. (S3)
- A4 Entitlements are readable only by their owner. (S4)
- A5 Auth on all AI routes plus a **per-user daily AI quota** (Dhaka day) for writing marks, speaking marks, TTS and conversation, tied to the plan. Return 429 with a friendly message. (S5)
- A6 Default `PAYMENT_SANDBOX_MODE=false` when `DEBUG=false`. Refuse to start in production if sandbox is on. (S7)
- A7 Tighten CORS headers. (S10)
- A8 A test per finding, so none of them come back.

### Phase B — Focus (Builder and Teacher) · ~3 days
- B1 New navigation: **Today · Learn · Practice · Me**.
- B2 Rebuild Home as **Today**: one daily-lesson card, a streak and exam-countdown strip, and "Continue where you left off".
- B3 **Practice** tab: Speaking, Writing, Reading, Listening, Full mocks and Free talk, as one clean list.
- B4 Remove Topics, Scenarios, Missions (backend), `placement.py` / `level.py`, and the debug gallery from release builds. Move the IELTS Book's unique parts (vocab loop, grammar path) into the course format, then delete it.
- B5 Friendly error widget everywhere instead of `$e`.
- B6 Fix the audience: 16+ in the launch checklist and store copy. Remove the kids and Families declarations.

### Phase C — The learning loop (Teacher) · ~5 days
- C1 **Daily lesson engine**: Recall (SRS) → Learn → Practise → Produce → Fix-and-redo → Reflect. Built from course topics, with `next_up` choosing the topic.
- C2 **Mistake notebook feeds `next_up`**: Writing and Speaking error types schedule targeted micro-topics.
- C3 **Writing rewrite loop**: after marking, the learner rewrites the weakest paragraph and gets a re-mark showing the before → after change.
- C4 **Speaking redo**: after feedback, the learner re-records with the upgrade phrase, and the app shows the difference.
- C5 **Per-skill band trend** (stored per mark, shown as a simple line on Me).
- C6 **Better diagnostic**: real recorded speaking (mic + STT + rubric), a longer reading/listening sample, and a placement that sets the starting topic.
- C7 Content: run the pipeline to produce about 30 draft topics covering every IELTS question type. A human teacher checks them (`teacher_checked`) — 🔒 owner/teacher time.

### Phase D — Habit and first-session magic (Operator and Builder) · ~3 days
- D1 **Real local notifications** (`flutter_local_notifications`): at most 1 a day, at the learner's time, with content-specific text. Off by default until the learner opts in, which also asks for Android 13+ permission.
- D2 **New onboarding**: goal → exam date → target band → **speak one Part 1 answer and get an instant estimate with one upgrade** → start lesson 1. Under 2 minutes.
- D3 Exam-date countdown and weekly focus.
- D4 Weekly progress report plus a share card.
- D5 Competence celebrations (streak of a fixed mistake type and similar).

### Phase E — Accounts and money (Operator and Builder) · ~4 days, plus 🔒 owner accounts
- E1 **Account recovery**: Google Sign-In (and/or phone OTP later), linked to the existing device account so no progress is lost. Passes follow the account. (S6)
- E2 Shorter access tokens plus refresh tokens. (S9)
- E3 **Simplify pricing**: Free plus IELTS Pass for 30, 60 or 90 days. Remove character unlocks and the separate monthly plan. Prices stay in config.
- E4 Paywall at the value moment (after the free daily mark is used), honest copy in Bangla and English.
- E5 Google Play Billing integration (Play build) with server-side purchase verification. 🔒 Play merchant account.
- E6 bKash/Nagad through a licensed aggregator for the direct APK. 🔒 merchant approval.
- E7 Referral reward only after the friend completes 3 lessons on a signed-in account.

### Phase F — Launch infrastructure (Builder) · ~3 days
- F1 Crash reporting and minimal first-party analytics events (install, lesson_complete, mark_requested, paywall_view, purchase) through the existing `telemetry` route. Collect no personal content.
- F2 Postgres support behind the repository interface, and Redis for rate limits and conversation state (S8). This can stay switched off until needed.
- F3 CI (GitHub Actions) running `verify_all.ps1`.
- F4 Bangla UI strings for onboarding, the paywall, errors and settings.
- F5 Privacy policy URL, Data Safety form and store listing. Real phone test of mic and audio. 🔒 owner.
- F6 Paid Groq tier, or a second LLM provider in the AI Plug Room. 🔒 owner.

### Frozen until the metrics gate (D7 ≥ 20% and first 100 paying users)
Phase 7 (physical device), Phase 8 (group chat, film-clip shadowing), the B2B coaching dashboard, and leagues.

---

## 6. Launch gates
| Gate | Target |
|---|---|
| Closed beta (about 50 learners) | Phases A–D done, real phone tested, AI quota working |
| Open launch on Play Store | Phase E billing live, F done, D1 ≥ 35%, D7 ≥ 15% in beta |
| Scale spend on marketing | D7 ≥ 20%, paid conversion ≥ 2% of weekly active learners, AI cost per learner below revenue per learner |

## 7. Decisions only the owner can make
1. Approve **16+ IELTS-only** positioning (drop the kids audience)?
2. Approve **pricing: Free + IELTS Pass for 30, 60 or 90 days** (remove character unlocks and the monthly plan)?
3. Approve **Google Sign-In** as the account-recovery method?
4. Who is the **human teacher** who checks content (`teacher_checked`)?
5. Approve **freezing phases 7 and 8** until the metrics gate?

## Sources used for market points
- IDP Bangladesh — test dates and locations: https://ielts.idp.com/bangladesh/about/ielts-test-dates-fees-locations
- 10 Minute School IELTS course: https://10minuteschool.com/en/product/ielts-course
- Duolingo — how streaks affect retention: https://making.duolingo.com/how-streaks-keep-duolingo-learners-committed-to-their-language-goals
- App retention benchmarks (Userpilot / UXCam 2026): https://userpilot.com/blog/mobile-app-retention/
