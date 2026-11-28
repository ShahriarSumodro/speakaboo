# Speakaboo Loop State

- **Current Phase:** Phase 3 — Features (Section 5 Order)
- **Current Task:** P3-06 — The "Book" part: lessons + worked examples for every skill & question type, error-linked Grammar path, 5-word Vocab Loop w/ Bangla + story + quiz + reuse + SRS, Pronunciation ladder
- **Next Exact Action:** Build `backend/engine/ielts_book.py` & `backend/routes/book_ielts.py` (data-driven book lessons covering Reading, Listening, Writing, Speaking strategies, worked examples, weak vs strong answers, guided practice, timed mini-test & review; user-mistake-linked Grammar path from `mistake_logs`; 5-word Vocabulary Loop sets with Bangla help, story, quiz, speaking/writing reuse check & Leitner SRS saving; 6-step Pronunciation Ladder: hear difference -> word -> phrase -> stress -> sentence -> talk), wire `ApiService`, Flutter `IeltsBookScreen`, `docs/MODULE_MAP.md`, and comprehensive tests.
- **Last Verified Baseline:**
  - Backend pytest: `201 passed` (2026-11-29)
  - `check_docs.py`: `PASSED`
  - Flutter analyze: `No issues found!`
  - Flutter test: `67/67 passed` (`flutter test --no-pub`)
- **Open Blockers for Owner (non-blocking for Phase 3 logic/content):**
  - **Q8:** Approve Sticker Pop Home Light & Dark screenshots before styling remaining screens in P4-03
  - **Q1–Q7:** Reference image, USB phone, pronunciation provider choice, calibration answers, pass price approval, Groq Orpheus TTS terms acceptance
