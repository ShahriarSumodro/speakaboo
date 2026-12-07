# Speakaboo — API Contract

All REST and SSE endpoints exposed by `backend/routes/*.py` and consumed by `app/lib/services/api_service.dart`.

## Health & Debug
- `GET /health` — Server + provider health (`ok` / `degraded`)
- `GET /api/debug/last_turns` — Last 20 turn diagnostics (timings, errors, costs)
- `GET /api/debug/last_requests` — Last 30 HTTP requests (when `DEBUG=true`)
- `POST /api/debug/diagnostics/{stage}` — Live diagnostic probe for `stt`, `llm`, `tts`

## Auth & Profile (`/api/auth`)
- `POST /api/auth/device` — Register/login device, returns `user_id`, `token`, `auth_token`, `profile`
- `GET /api/auth/profile` — Get authenticated user's profile
- `PUT /api/auth/profile` — Update profile fields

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
- `POST /api/conversation/placement` — Spoken CEFR placement evaluation (A1-B2)
- `GET /api/conversation/mistakes/{user_id}` — Top recurring mistake patterns

## Learning, Gamification, Vocabulary, Shadowing (`/api/learning`)
- `GET /api/learning/progress/{user_id}` — XP, level, current/longest streak, freezes
- `POST /api/learning/freeze/{user_id}` — Add streak freeze
- `POST /api/learning/streak/repair` — Repair lost streak
- `GET /api/learning/missions/{user_id}` — Daily missions
- `POST /api/learning/missions/{user_id}/claim/{mission_id}` — Claim completed mission XP
- `GET /api/learning/scenarios` / `GET /api/learning/scenarios/{scenario_id}` / `POST /api/learning/scenarios/{scenario_id}/complete/{user_id}`
- `GET /api/learning/topics` / `GET /api/learning/topics/{topic_id}`
- `GET /api/learning/shadowing` & `GET /api/learning/shadowing/scripts` — List scripts
- `POST /api/learning/shadowing/evaluate` — Evaluate transcript + duration vs target script
- `POST /api/learning/shadowing/evaluate-audio` — Transcribe recorded audio via STT & evaluate vs script
- `GET /api/learning/vocabulary/{user_id}` — Full vocabulary notebook
- `GET /api/learning/vocabulary/{user_id}/due` — Due Leitner review cards
- `POST /api/learning/vocabulary/{user_id}` — Add word/phrase
- `POST /api/learning/vocabulary/{user_id}/review/{item_id}` — Submit review (`remembered: bool`)
- `GET /api/learning/word-of-the-day` — Daily word with Bengali meaning
- `GET /api/learning/weekly-recap/{user_id}` — 7-day recap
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

## Content System & Owner Studio (`/studio`, `/api/studio`, `/api/content`)
- `GET /studio` — Owner Content Studio web page
- `POST /api/studio/login` — Owner login for Content Studio
- `GET /api/studio/items` / `POST /api/studio/items` / `DELETE /api/studio/items/{kind}/{item_id}` — Content CRUD
- `POST /api/studio/items/{kind}/{item_id}/ai-check` — Run structural Content Loop check
- `GET /api/content/items` / `GET /api/content/items/{kind}/{item_id}` — Public student feed with honest `review_status` & `review_badge`

## Course / Learn tab (`/api/course`) — v5
- `GET /api/course/list` — Installed courses
- `GET /api/course/{course_id}` — Chapters → topics with per-learner status (`new/learning/weak/mastered`) when logged in
- `GET /api/course/{course_id}/next-up` — Adaptive "what next" (weak → due review → continue → new) with a plain-language reason (auth)
- `GET /api/course/{course_id}/topics/{topic_id}` — Lesson blocks ordered by the learner's best teaching style + ONE rotated variant per question group (answers never sent)
- `POST /api/course/answer` — Grade `mcq/tfng/ynng/fill`; records progress; returns correct answer + explanation. `speak/write` groups return 400 (they go to the AI examiner screens)
- `POST /api/course/explain` — AI re-explanation (`simpler | example | why_wrong`), capped at 8/day per learner (auth)

## IELTS AI marking (v5 behaviour)
- `POST /api/ielts-writing/evaluate`, `/evaluate-combined`, `POST /api/ielts-speaking/evaluate` — Rubric-based AI marking (`engine/rubric_scoring.py`). If the AI marker is unavailable the API returns **503** `{"code": "scoring_unavailable"}`; it never returns a made-up band.
- `POST /api/ielts-speaking/transcribe` — Multipart audio → real STT transcript + duration
- `POST /api/ielts-listening/part-audio` — Returns `audio/wav` for one part (built once, cached on disk; Mock mode plays once)


## v6 additions
- `GET /api/course/{course_id}/daily-plan` (auth) — today's 6-step loop with inferred completion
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
