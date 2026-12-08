# Speakaboo — Known Issues & Tech Debt

1. **Groq free-tier limits:** LLM ~8,000 tokens/min (a Writing/Speaking marking call is ~2k tokens) and TTS ~1,200 characters/min. Fine for development; a paid tier (or a second provider via the AI Plug Room) is required before real users. Listening audio must be pre-built with `scripts/build_listening_audio.py`.
2. **Scoring quality is unproven against examiners:** AI marking is an *estimate*. `eval/run_live_eval.py` checks ordering and repeatability only. Collect 30+ examiner-marked scripts to calibrate (see docs/ROADMAP.md).
3. **Pronunciation is not scored** (no provider connected; the app says so).
4. **Legacy hand-written IELTS content** (`ielts_book.py`, `ielts_writing.py`, `ielts_speaking.py`, `exams_and_progress.py`, `backend/content/practice/*`) still lives in Python/JSON outside the course format. Migrate into `backend/content/courses/` as the book content arrives.
5. **Reading passages are ~200 words, Listening scripts ~1,000 characters** — shorter than real IELTS (700–900 words / 4–5 minutes). Replace with longer original passages.
6. **Overlapping legacy features:** removed in the cleanup (Topics, Scenarios, Missions, placement test, word of the day, weekly recap, streak repair, the PDF pipeline). Shadowing stays as a practice tool.
7. **No live payment gateway.** Outside sandbox, `/checkout` and `/verify` refuse (503). The only real path today is *manual TrxID*: the learner pays your bKash/Nagad number, submits the TrxID, and you approve it (`POST /api/payment/manual-approve/{id}`, studio-owner login). Google Play Billing and a licensed bKash/Nagad aggregator are still to build and need your accounts.
8. **In-memory state:** conversation state and rate limits are per-process; multi-worker deployment needs Redis.
9. **`TEST_MODE=true` bypasses login and is exempt from AI quotas** (`get_current_user_id` returns `test-user`). Never set it on a deployed server. `AUTH_SECRET_KEY` is now mandatory when `DEBUG=false`.
10. **SQLite is file-based.** Fine for early launch; move to Postgres when concurrent users grow.
11. **Flutter features not yet in the new app:** reminders (push notifications), offline sync and session checkpoints, product-event analytics, the share-progress card, character detail/preview-voice screen, the live diagnostics screen and the end-of-session summary sheet. The backend for all of them is intact.
12. **Account = device.** Losing the phone or reinstalling loses progress and the pass. Google sign-in was postponed by the owner; until then support must be able to look a payment up by TrxID (`payments` table) and re-grant by hand.
13. **Postgres and Redis not done.** The repository is ~2,000 lines of SQLite SQL; porting is its own project. AI quotas live in the database (safe for one server). Rate limits and group-chat sessions are in memory (single worker).
14. **Content is AI-drafted.** The IELTS journey (`ielts_journey_v1`, Days 1–14) was written by the AI and its answer keys were blind-checked by the AI (`ai_checked` or `draft`). No human has read it. The app labels it as not teacher-checked.
15. **The new app is tested in Chrome, not yet on a physical phone.** Both phone bundles compile (`expo export`) and `expo-doctor` passes, but microphone, recording and audio playback on a real Android/iPhone are untested. Recording formats differ by platform (webm in Chrome, m4a on phones); the server's speech-to-text accepts both.
16. **Legacy content outside the course format:** listening/reading tests and drills are still hand-written Python/JSON (`backend/content/practice/`, `engine/ielts/`), not in the course schema.
17. **Group chat and the device stream have no app UI.** They are backend-only until you decide to ship them.
