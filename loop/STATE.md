# Speakaboo Loop State

- **Current Phase:** Phase 2 — Foundation
- **Current Task:** P2-06 — Sticker Pop Home screen (Light + Dark) + screenshots/recording for owner approval
- **Next Exact Action:** Rebuild `app/lib/screens/home_screen.dart` in Sticker Pop (`DotBackground`, `StickerHeader` + greeting pill, `HighlightHeadline` with one orange underlined focus word, stacked primary + secondary `PopButton`s, `CharacterStage` with real `StatSticker`s for Streak/XP/Band Range/Countdown, `TopicTicker`, 4-skill `StickerCard`s + "Today" study plan card, `StickerBottomNav`), update Home widget tests, verify `dart analyze` + `flutter test`, render & save Light + Dark Home screenshots into `design/after/`, commit P2-06, and notify the owner to review Home while continuing unblocked Phase 3 backend/logic work.
- **Last Verified Baseline:**
  - Backend pytest: `188 passed` (2026-11-28)
  - `check_docs.py`: `PASSED`
  - Flutter analyze: `No issues found!`
  - Flutter test: `59/59 passed` (`flutter test --no-pub`)
- **Open Blockers for Owner (non-blocking for Phase 2 Foundation & Phase 3 logic/content):**
  - `design/reference/reference.jpg` missing (using Section 9 written spec meanwhile)
  - Android phone not connected via USB (`adb devices` empty)
  - Accept Groq Orpheus TTS terms in Groq Console (`canopylabs/orpheus-v1-english`)
  - Pronunciation provider choice/key, 30+ examiner-marked calibration answers, pass price confirmation
