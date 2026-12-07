# Speakaboo Roadmap (v5)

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
JSON format + validator + PDF→JSON tooling + sample course. Waiting on your first book (`docs/BOOK_PIPELINE.md`).

## Phase 4 — Learn tab ✅
Course → Chapter → Topic screens with status per topic, lesson blocks, practice questions, AI explain.

## Phase 5 — Personalisation ✅ (rules-based, no AI cost)
Variant rotation, mastery, spaced review (Asia/Dhaka dates), next-up with reasons, teaching-style experiment per learner, daily-capped AI explanations.
Next: feed Writing/Speaking mistake types into `next_up` (the `my mistakes` data already exists), per-skill band trend.

## Phase 6 — Launch readiness 🟡
Done: mandatory `AUTH_SECRET_KEY` outside DEBUG, corrected `.env` examples.
To do (see `docs/LAUNCH_CHECKLIST.md`): real phone test (mic/audio) 🔒 · paid Groq tier or second provider · Google Play Billing / bKash merchant account 🔒 · privacy policy URL · store listing + IELTS non-affiliation line (already in About) · Postgres/Redis when users grow · crash reporting.

## Phase 7 — Characters + physical device ⬜ (design only)
Principles: characters are data (`backend/characters/*.json`); a new character needs zero code (tested).
- **Licensing:** Ross/Chandler/Barney/Ted and actor-like voices belong to studios — selling them needs a licence. Plan on *original* characters with a sitcom feel (humour style, catchphrases-in-spirit) and neutral licensed/AI voices.
- **Device contract (to implement when hardware exists):** device ⇄ phone over BLE for pairing + Wi-Fi/WebSocket for audio. Device sends push-to-talk audio (16 kHz mono PCM chunks), receives WAV/PCM chunks + LED/state events (`idle/listening/thinking/speaking`). The existing Talk pipeline (`/api/conversation/stream-turn`) is the backend; the device is just another microphone/speaker, so no backend changes are required beyond a WebSocket audio endpoint.
- Build order: character personality quality pass → TTS voice per character → hardware prototype (ESP32-S3 + mic + speaker) → pairing flow in the app.

## Phase 8 — Group chat + film-clip shadowing ⬜ (design only)
- **Group chat:** orchestrate N characters with a turn-taker (who speaks next, max 2 sentences each), shared transcript, one TTS voice per character. Needs per-turn cost limits (N× calls) — design with the daily AI spend ledger (`ai_cost_logs`) first.
- **Clip shadowing:** needs licensed clips; the existing Shadowing screen already scores repeat-after-me with real STT (WPM + word accuracy). Add subtitles + loop playback once clips are licensed.
