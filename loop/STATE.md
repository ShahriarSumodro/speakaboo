# Speakaboo Loop State

- **Current Phase:** Phase 3 — Features (Section 5 Order)
- **Current Task:** P3-09 — Habit & Money: light streak/XP & kind streak repair, reminder settings, configurable 30/60/90-day passes + free daily allowance, zero fake countdowns, Play Billing compliance for Bangladesh vs direct APK sandbox mode, and mandatory "Speakaboo is not affiliated with or endorsed by the IELTS owners" disclaimer in About & store metadata
- **Next Exact Action:** Configure 30/60/90-day pass prices in `backend/config.py`, expose dynamic pass tiers & sandbox-only checkout for `pass_30d`/`pass_60d`/`pass_90d` in `backend/routes/payment.py` (with Play Billing compliance notes), verify/wire About & store disclaimer in `settings_screen.dart` & `docs/STORE_COPY.md`, test streak repair + pass grants + disclaimers, verify & commit P3-09.
- **Last Verified Baseline:**
  - Backend pytest: `204 passed` (2026-11-29)
  - `check_docs.py`: `PASSED`
  - Flutter analyze: `No issues found!`
  - Flutter test: `69/69 passed` (`flutter test --no-pub`)
- **Open Blockers for Owner (non-blocking for Phase 3 logic/content):**
  - **Q8:** Approve Sticker Pop Home Light & Dark screenshots before styling remaining screens in P4-03
  - **Q1–Q7:** Reference image, USB phone, pronunciation provider choice, calibration answers, pass price approval, Groq Orpheus TTS terms acceptance
