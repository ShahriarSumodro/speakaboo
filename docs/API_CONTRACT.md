# Speakaboo — API Contract

All REST and SSE endpoints exposed by `backend/routes/*.py` and consumed by the app's typed client (`app/src/api/index.ts`). The same endpoints serve the phone apps and the website.

## Health & Debug
- `GET /health` — Server + provider health (`ok` / `degraded`)
- `GET /api/debug/last_turns` — Last 20 turn diagnostics (timings, errors, costs)
- `GET /api/debug/last_requests` — Last 30 HTTP requests (when `DEBUG=true`)
- `POST /api/debug/diagnostics/{stage}` — Live diagnostic probe for `stt`, `llm`, `tts`

## Auth & Profile (`/api/auth`)
- `POST /api/auth/device` — Register/login a guest device, returns `user_id`, `token`, `auth_token`, `profile`
- `POST /api/auth/register` — Email account (`email`, `password` 8+ chars, optional `display_name`, optional `device_id`). If `device_id` is a guest, that learner and all progress carry over. 409 if the email exists
- `POST /api/auth/login` — Email + password, same response as `/device`. Same 401 for unknown email and wrong password
- `GET /api/auth/me` — `{user_id, has_account, email}` (lets the apps offer "Save your progress")
- `GET /api/auth/profile` — Get authenticated user's profile
- `PUT /api/auth/profile` — Update profile fields. `goal` is one of `ielts | everyday | school | job | company` (what the learner wants English for; only `ielts` learners see the IELTS tab) and `level` one of `beginner | intermediate | advanced`; other values are refused with 400

## Characters (`/api/characters`)
- `GET /api/characters/` — List all characters
- `GET /api/characters/{character_id}` — Get character details
- `GET /api/characters/{character_id}/preview-audio` — Synthesize or return cached greeting WAV

## Conversation (`/api/conversation`)
- `POST /api/conversation/start` — Start/resume conversation (enforces locked character 2-min trial)
- `POST /api/conversation/turn` — Synchronous multipart turn (`conversation_id`, `audio`, `audio_format`)
- `POST /api/conversation/stream-turn` — SSE streaming turn (`transcript`, `reply_start`, `audio_chunk`, `tts_error`, `error`, `turn_complete`)
- `POST /api/conversation/hint` — Sentence starter, model answer, vocabulary hints
- `POST /api/conversation/summary` — End-of-session coaching metrics & tomorrow hook
- `GET /api/conversation/mistakes/{user_id}` — Top recurring mistake patterns

## Progress, Vocabulary, Shadowing, Referrals (`/api/learning`)
- `GET /api/learning/progress/{user_id}` — XP, level, current/longest streak, freezes
- `GET /api/learning/shadowing` & `GET /api/learning/shadowing/scripts` — List scripts
- `POST /api/learning/shadowing/evaluate` — Evaluate transcript + duration vs target script. The learner is the signed-in one (a `user_id` in the body is ignored); XP only for the first 2 attempts per script per day (anonymous calls earn none)
- `POST /api/learning/shadowing/evaluate-audio` — Transcribe recorded audio via STT & evaluate vs script (sign-in required: it spends speech-recognition quota)
- `GET /api/learning/vocabulary/{user_id}` — Full vocabulary notebook
- `GET /api/learning/vocabulary/{user_id}/due` — Due Leitner review cards
- `POST /api/learning/vocabulary/{user_id}` — Add word/phrase
- `POST /api/learning/vocabulary/{user_id}/review/{item_id}` — Submit review (`remembered: bool`)
- `GET /api/learning/referral/{user_id}` / `POST /api/learning/referral/claim`

## Usage (`/api/usage`)
- `GET /api/usage/{user_id}/daily` — Daily spoken minutes, turns, limit, remaining

## Payments (`/api/payment`)
- `GET /api/payment/plans` — Available plans & pricing
- `POST /api/payment/checkout` — Create payment intent
- `POST /api/payment/verify` — Idempotent payment verification + entitlement grant
- `POST /api/payment/webhook` — Asynchronous gateway webhook
- `POST /api/payment/manual-verify` — Manual TrxID verification (globally unique TrxID)
- `GET /api/payment/entitlements/{user_id}` — Active entitlements
- `GET /api/payment/restore/{user_id}` — Restore active entitlements

## Privacy (`/api/privacy`)
- `GET /api/privacy/policy` — Privacy policy markdown
- `GET /api/privacy/export/{user_id}` — Full JSON data export (`raw_audio_stored: false`)
- `DELETE /api/privacy/user/{user_id}` — Irreversible full user purge

## Reliability & Checkpoints (`/api/reliability`)
- `POST /api/reliability/error-report` — Client error reporting
- `PUT /api/reliability/checkpoint/{user_id}` — Save draft/session checkpoint
- `GET /api/reliability/checkpoint/{user_id}/{session_key}` — Load checkpoint for dropped-connection resume
- `DELETE /api/reliability/checkpoint/{user_id}/{session_key}` — Clear checkpoint

## Owner sign-in (`/api/studio`, `backend/routes/owner.py`)
- `POST /api/studio/login` — Owner login; the token unlocks payment review and metrics (`require_studio_owner`). Course content is edited as JSON in `backend/content/courses/`

## Course / IELTS journey (`/api/course`)
- `GET /api/course/{course_id}/topics/{topic_id}` — Lesson blocks ordered by the learner's best teaching style + ONE rotated variant per question group (answers never sent)
- `POST /api/course/answer` — Grade `mcq/tfng/ynng/fill` (case, spaces, a trailing full stop and `7` vs `7.0` do not matter: `engine/answer_norm.py`); records progress; returns correct answer + explanation, plus `xp_earned` (10 for a right first answer to a question, 3 for trying, +50 the first time a class is completed; none for repeats), `day_completed` and `words_added` (the class flashcards go into the learner's word list on completion). `style: "review"` marks a daily-review answer (2 XP, up to 10 a day, counts for the streak). `speak/write` groups return 400 (they go to the AI examiner screens)
- `GET /api/course/{course_id}/review?count=8` (auth) — Daily review: questions from classes the learner has finished (missed recently first, then longest unseen, at most 2 per class), same shape as class questions plus `topic_id`, `day`, `title`
- `POST /api/course/check-writing` (auth) — AI feedback on a class's short writing task: the class checklist, up to 2 strengths and 3 fixes, never a band; 6 a day
- `POST /api/course/explain` — AI re-explanation (`simpler | example | why_wrong`), capped at 8/day per learner (auth)

## IELTS AI marking (v5 behaviour)
- `POST /api/ielts-writing/evaluate`, `/evaluate-combined`, `POST /api/ielts-speaking/evaluate` — Rubric-based AI marking (`engine/ielts/rubric_scoring.py`). If the AI marker is unavailable the API returns **503** `{"code": "scoring_unavailable"}`; it never returns a made-up band.
- `POST /api/ielts-speaking/transcribe` — Multipart audio → real STT transcript + duration
- `POST /api/ielts-listening/part-audio` — Returns `audio/wav` for one part (built once, cached on disk; Mock mode plays once)


## v6 additions
- `GET /api/course/{course_id}/journey` (optional auth) — journey courses only: Parts/Chapters outline (all 90 days), written days with `done` / `locked` / `upcoming` (an earlier class is not finished yet), `done_count`, `next_day`, `next_topic_id`, and the learner's notebook cards. Client: `ApiService.getJourney`
- `GET /api/course/{course_id}/topics/{topic_id}` also returns `day`, `kind` (lesson | mixed | checkpoint) and `class_plan` (warm-up, worked example, guided steps, flashcards, produce task, notebook card, hook) for journey classes; listening variants carry `audio_script`. Journey days past `free_days` return **402** `{"detail": {"code": "pass_required", "message": ...}}` without an active IELTS Pass. Classes are taken in order: opening a day (or `POST /api/course/answer` for it) before every earlier written day is done returns **403** `{"detail": {"code": "finish_previous", "open_day": N, "message": ...}}`
- `GET /api/progress/band-trend` (auth) — Speaking/Writing band estimates over time
- `POST /api/reliability/events` (auth) — product events (allow-listed names only)
- `GET /api/reliability/metrics` (studio owner) — D1/D7 retention and event counts
- `POST /api/payment/manual-trxid` (auth) — queue a bKash/Nagad TrxID for review (grants nothing)
- `GET /api/payment/manual-pending`, `POST /api/payment/manual-approve/{payment_id}?approve=true|false` (studio owner)
- `POST /api/payment/refund` is studio-owner only; `/checkout`, `/verify`, `/entitlements/*`, `/restore/*` need login and ownership
- `POST /api/payment/webhook` requires `X-Signature` (HMAC-SHA256 of the body with `PAYMENT_WEBHOOK_SECRET`) outside sandbox
- Quota errors are `429 {"detail": {"code": "quota_exceeded", "feature", "limit", "paid", "message"}}`
- `POST /api/group/start`, `POST /api/group/turn` (feature flag `MULTI_CHARACTER_GROUP_CHAT`)
- `WS /api/device/stream?token=&conversation_id=` — push-to-talk audio protocol documented in `backend/routes/device.py`


## Avatar (the animated character) — see [AVATAR.md](AVATAR.md)

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/avatar/time` | Server clock in ms, for syncing screens |
| POST | `/api/avatar/welcome` | Open the app: start or resume the conversation; returns the greeting performance (timeline + audio). With `practice: {title, can_do, words}` it starts a NEW conversation whose goal is that finished class |
| WS | `/api/avatar/stream?token&conversation_id[&audio=1]` | Every screen watching a conversation receives `performance` and `state` messages. A `performance` carries `emotion: {name: neutral|happy|sad|angry|surprised|afraid, level: 0..1}` |
