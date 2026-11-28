# Speakaboo Loop State

- **Current Phase:** Phase 2 — Foundation
- **Current Task:** P2-01 — Retire child/parent features & remove `rule_farmer` (Dwight) placeholder; establish 3 original characters
- **Next Exact Action:** Unmount `routes/parent.py`, retire `parent_dashboard_screen.dart` & `kid` age band from active UX (preserving all DB data), replace `rule_farmer.json` with original Examiner (`examiner_tariq.json`), update `professor_anika.json` (Coach) & `dhaka_detective.json` (Practice Friend), update safety/tests, and commit on `speakaboo-v4`.
- **Last Verified Baseline:**
  - Backend pytest: `178 passed` (2026-11-28)
  - Flutter analyze: `No issues found!` (2026-11-28)
  - Flutter test: `60/60 passed` (2026-11-28)
  - Live `/health` probe: `200 OK` (`users: 243`)
- **Open Blockers for Owner (non-blocking for Phase 2 backend/foundation work):**
  - `design/reference/reference.jpg` missing (using Section 9 written spec meanwhile)
  - Android phone not connected via USB (`adb devices` empty)
  - Pronunciation provider choice/key, 30+ examiner-marked calibration answers, pass price confirmation
