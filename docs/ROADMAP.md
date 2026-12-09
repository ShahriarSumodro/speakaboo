# Speakaboo Roadmap (v6)

Status legend: ✅ done · 🟡 started / partly · ⬜ not started · 🔒 needs something from the owner

## Phase 1 — Clean up ✅
Removed process clutter, A/B-testing, group chat, BLE stub, ops scripts, Missions tab, device pairing screen. Tabs are now Home · Learn · Talk · Profile.
Still to remove when usage proves them unused: see Known Issues #6.

## Phase 2 — Fix what was broken ✅ (needs real-world calibration 🔒)
- Writing/Speaking marking is now rubric-based AI (`rubric_scoring.py`) — evidence quotes verified, bands snapped, 503 instead of fake scores.
- IELTS Speaking has a real microphone + STT transcript.
- Listening audio is built once to WAV files and actually plays.
- 🔒 Calibrate with 30+ examiner-marked scripts (see Known Issues #2).

## Phase 3 — Content pipeline ✅ (extraction untested on a real PDF 🔒)
JSON format + validator (the PDF→JSON tooling was removed later; content is written directly as course JSON).

## Phase 4 — Learn tab ✅
Course → Chapter → Topic screens with status per topic, lesson blocks, practice questions, AI explain.

## Phase 5 — Personalisation ✅ (rules-based, no AI cost)
Variant rotation, mastery, spaced review (Asia/Dhaka dates), next-up with reasons, teaching-style experiment per learner, daily-capped AI explanations.
Next: feed Writing/Speaking mistake types into `next_up` (the `my mistakes` data already exists), per-skill band trend.

## Phase 6 — Launch readiness 🟡
Done: mandatory `AUTH_SECRET_KEY` outside DEBUG, corrected `.env` examples.
To do (see `docs/LAUNCH_CHECKLIST.md`): real phone test (mic/audio) 🔒 · paid Groq tier or second provider · Google Play Billing / bKash merchant account 🔒 · privacy policy URL · store listing + IELTS non-affiliation line (already in About) · Postgres/Redis when users grow · crash reporting.

## Phase 7 — Characters + physical device ⬜ (design only)
Principles: characters are data (`backend/content/characters/*.json`); a new character needs zero code (tested).
- **Licensing:** Ross/Chandler/Barney/Ted and actor-like voices belong to studios — selling them needs a licence. Plan on *original* characters with a sitcom feel (humour style, catchphrases-in-spirit) and neutral licensed/AI voices.
- **Device contract (to implement when hardware exists):** device ⇄ phone over BLE for pairing + Wi-Fi/WebSocket for audio. Device sends push-to-talk audio (16 kHz mono PCM chunks), receives WAV/PCM chunks + LED/state events (`idle/listening/thinking/speaking`). The existing Talk pipeline (`/api/conversation/stream-turn`) is the backend; the device is just another microphone/speaker, so no backend changes are required beyond a WebSocket audio endpoint.
- Build order: character personality quality pass → TTS voice per character → hardware prototype (ESP32-S3 + mic + speaker) → pairing flow in the app.

## Phase 8 — Group chat + film-clip shadowing ⬜ (design only)
- **Group chat:** orchestrate N characters with a turn-taker (who speaks next, max 2 sentences each), shared transcript, one TTS voice per character. Needs per-turn cost limits (N× calls) — design with the daily AI spend ledger (`ai_cost_logs`) first.
- **Clip shadowing:** needs licensed clips; the existing Shadowing screen already scores repeat-after-me with real STT (WPM + word accuracy). Add subtitles + loop playback once clips are licensed.


---

# v6 — three-lens review and launch plan (see docs/V6_PLAN.md)

| Phase | What | Status |
|---|---|---|
| A. Safety | Auth on all payment/AI routes, owner-only refunds, signed webhooks, sandbox off by default, daily AI quota, manual TrxID needs owner approval, CORS tightened | ✅ |
| B. Focus | Today · Learn · Practice · Me; Home hub, Scenarios, Topics, debug gallery removed; friendly errors; 16+ audience | ✅ |
| C. Learning loop | Daily 6-step plan, mistake/rubric-driven next-up, free redo of a marked task, per-skill band trend, 30 original AI-checked draft topics | ✅ (content needs a human teacher check 🔒) |
| D. Habit | Opt-in reminders (one a day, Dhaka time), 3-step onboarding ending in a spoken band estimate, exam countdown, honest share text | ✅ (reminders untested on a real phone 🔒) |
| E. Accounts and money | One paywall (IELTS Pass 30/60/90), pass unlocks every character, 30-day tokens, abuse-proof referrals | 🟡 Google sign-in postponed by owner; Google Play Billing and a live bKash/Nagad gateway need owner accounts 🔒 |
| F. Launch | Product events + owner metrics (D1/D7), crash reporting, CI, Bangla strings for onboarding/paywall/errors/settings | 🟡 Postgres/Redis not done (see Known Issues) |
| 7. Characters + device | Two original sitcom-style characters; WebSocket audio protocol for a device (`/api/device/stream`) | 🟡 backend done and tested; no hardware or app pairing screen yet 🔒 |
| 8. Group chat + clips | Group-chat turn-taker with per-speaker cost control (flag off by default) | 🟡 backend done and tested; no app screen yet; film-clip shadowing blocked on licensed clips 🔒 |
| Web + app | The Flutter app was replaced by one Expo (React Native) codebase for Android, iPhone and the website, with a new editorial design (light/dark, sidebar on laptops), email accounts and a backend-served web build | ✅ Chrome-tested; phone test pending 🔒 |
| Journey | 90-day IELTS journey read like a book (Parts → Chapters → one class a day, notebook, Part 1 free); all 90 days written. The Learn tab became the Journey tab; the older overlapping features were removed: the old Learn course list and `ielts_core_v1`/sample courses, next-up, the 6-step daily plan, the roadmap screen, the 4-skill diagnostic + adaptive study plan, the old Book lessons and the empty Content Studio | 🟡 Days 15–90 are `draft`: blind answer-key check, then human review 🔒 |

## Next
1. Real phone test of mic, audio and reminders (Phase D/6).
2. A human teacher reads journey Days 1–14, then sets `teacher_checked`.
3. Choose and open the real payment path (Play Billing, or a licensed bKash aggregator) and set `MANUAL_BKASH_NUMBER` for now.
4. Turn `MULTI_CHARACTER_GROUP_CHAT=true` after building the group-chat screen.
5. Read `GET /api/reliability/metrics` (owner login) weekly; the launch gates are in docs/V6_PLAN.md.


## Avatar home (2026-12-09)
Home is now a conversation with Dr. Theo (original animated character); IELTS moved to its own tab. Done: shared timeline engine, welcome/resume, lip-sync from audio,
procedural 3D character and room (web verified). Next: test on a physical phone, pixel-display sprite client (needs display size and chip), a modelled glTF, more characters,
a "text instead of mic" option, and a speaking-minutes streak. See [AVATAR.md](AVATAR.md).
