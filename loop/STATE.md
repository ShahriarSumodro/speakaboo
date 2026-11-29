# Speakaboo Loop State

- **Current Phase:** Phase 4 — Final Blocked Gate (`P4-03` waiting on owner approval/assets)
- **Current Task:** Awaiting owner answers (`Q8` Sticker Pop Home approval before restyling remaining screens, `Q2` USB Android phone connection, `Q7` Groq Orpheus TTS terms, `Q3–Q5` pronunciation/calibration/pricing)
- **Next Exact Action:** Once the owner reviews `design/after/home_v4_light.png`, `home_v4_dark.png`, and `home_v4_light_lower.png` (**Q8**) and optionally connects their Android phone (**Q2**), restyle all remaining Flutter screens to Sticker Pop, verify large-font (`1.3x`) & Bangla toggles on-device in Light & Dark mode, and mark `P4-03` done.
- **Last Verified Baseline:**
  - Backend pytest: `211 passed` (`TEST_MODE=true`, 2026-11-29)
  - `check_docs.py`: `PASSED`
  - Flutter analyze: `No issues found!`
  - Flutter test: `69/69 passed` (`flutter test --no-pub`)
- **Open Blockers for Owner (non-blocking for Phase 3 logic/content):**
  - **Q8:** Approve Sticker Pop Home Light & Dark screenshots before styling remaining screens in P4-03
  - **Q1–Q7:** Reference image, USB phone, pronunciation provider choice, calibration answers, pass price approval, Groq Orpheus TTS terms acceptance
