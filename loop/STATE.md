# Speakaboo Loop State

- **Current Phase:** Phase 3 — Features (Build in Section 5 Order; waiting on Q8 Home design approval before Sticker Pop restyle of remaining screens in P4-03)
- **Current Task:** P3-01 — Start: 16+ onboarding, try-before-signup, 4-skill diagnostic (band range), adaptive "Today" study plan
- **Next Exact Action:** Design and implement backend `/api/diagnostic/*` & `/api/study-plan/*` (exam track academic/general, target band, exam date, daily minutes, Bangla toggle, try-before-signup guest session, 4-skill diagnostic returning an honest IELTS band range e.g. `5.5 - 6.0` + weak points, and adaptive "Today" plan generator using `Asia/Dhaka` timezone), plus update `app/lib/screens/onboarding_screen.dart` & `ApiService` + tests.
- **Last Verified Baseline:**
  - Backend pytest: `188 passed` (2026-11-28)
  - `check_docs.py`: `PASSED`
  - Flutter analyze: `No issues found!`
  - Flutter test: `60/60 passed` (`flutter test --no-pub`)
  - Home Light & Dark screenshots captured and visually verified (`design/after/home_v4_light.png`, `home_v4_dark.png`, `home_v4_light_lower.png`).
- **Open Blockers for Owner (non-blocking for Phase 3 logic/content):**
  - **Q8:** Approve Sticker Pop Home Light & Dark screenshots before styling remaining screens in P4-03
  - **Q1:** `design/reference/reference.jpg` missing
  - **Q2:** Android phone not connected via USB (`adb devices` empty)
  - **Q7:** Accept Groq Orpheus TTS terms in Groq Console (`canopylabs/orpheus-v1-english`)
  - **Q3–Q5:** Pronunciation provider choice/key, 30+ examiner-marked calibration answers, pass price confirmation
