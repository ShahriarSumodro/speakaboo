# Speakaboo Loop State

- **Current Phase:** Phase 3 — Features (Section 5 Order)
- **Current Task:** P3-08 — Characters: Examiner/Coach/Practice Friend + Onboarding Mascot from JSON data, memory of goal/weak points/last topic, goals & target words per chat, "AI, can make mistakes" badge, zero-code temporary 4th character proof test, and documented unused hardware connection hook
- **Next Exact Action:** Add `mascot` onboarding helper entry (`speakaboo_mascot.json` or mascot metadata endpoint), verify character memory + per-chat goals/target words wiring in `conversation.py` & UI, document physical companion connection point in `docs/ARCHITECTURE.md` & `device_pairing_screen.dart`, add automated pytest creating and hot-loading a temporary 4th character JSON with zero code changes then deleting it, and verify/commit P3-08.
- **Last Verified Baseline:**
  - Backend pytest: `203 passed` (2026-11-29)
  - `check_docs.py`: `PASSED`
  - Flutter analyze: `No issues found!`
  - Flutter test: `69/69 passed` (`flutter test --no-pub`)
- **Open Blockers for Owner (non-blocking for Phase 3 logic/content):**
  - **Q8:** Approve Sticker Pop Home Light & Dark screenshots before styling remaining screens in P4-03
  - **Q1–Q7:** Reference image, USB phone, pronunciation provider choice, calibration answers, pass price approval, Groq Orpheus TTS terms acceptance
