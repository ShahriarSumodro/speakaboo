# Speakaboo — Known Issues & Tech Debt

1. **Groq free-tier limits:** LLM ~8,000 tokens/min (a Writing/Speaking marking call is ~2k tokens) and TTS ~1,200 characters/min. Fine for development; a paid tier (or a second provider via the AI Plug Room) is required before real users. Listening audio must be pre-built with `scripts/build_listening_audio.py`.
2. **Scoring quality is unproven against examiners:** AI marking is an *estimate*. `eval/run_live_eval.py` checks ordering and repeatability only. Collect 30+ examiner-marked scripts to calibrate (see docs/ROADMAP.md).
3. **Pronunciation is not scored** (no provider connected; the app says so).
4. **Legacy hand-written IELTS content** (`ielts_book.py`, `ielts_writing.py`, `ielts_speaking.py`, `exams_and_progress.py`, `backend/data/*`) still lives in Python/JSON outside the course format. Migrate into `backend/content/courses/` as the book content arrives.
5. **Reading passages are ~200 words, Listening scripts ~1,000 characters** — shorter than real IELTS (700–900 words / 4–5 minutes). Replace via the content pipeline.
6. **Overlapping legacy features still present:** Topics/Scenarios/Shadowing vs. IELTS Speaking; `placement.py`/`level.py`/`diagnostic.py`; Missions backend (the Missions tab was removed). Remove once usage data shows what learners ignore.
7. **Payments are sandbox only** (`MockBkashGateway`/`MockNagadGateway`). Real bKash/Nagad or Google Play Billing is required before charging.
8. **In-memory state:** conversation state and rate limits are per-process; multi-worker deployment needs Redis.
9. **`TEST_MODE=true` bypasses login** (`get_current_user_id` returns `test-user`). Never set it on a deployed server. `AUTH_SECRET_KEY` is now mandatory when `DEBUG=false`.
10. **SQLite is file-based.** Fine for early launch; move to Postgres when concurrent users grow.
11. **PDF extraction (`pipeline/extract_pdf.py`) is untested on a real book** (PyMuPDF was not installable in the build session). Everything after extraction is covered by tests.
