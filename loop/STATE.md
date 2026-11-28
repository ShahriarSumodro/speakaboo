# Speakaboo Loop State

- **Current Phase:** Phase 2 — Foundation
- **Current Task:** P2-05 — Sticker Pop design tokens, fonts (`Bricolage Grotesque`, `DM Sans`, `Hind Siliguri`), and shared component library + gallery
- **Next Exact Action:** Implement Sticker Pop design tokens in `app/lib/theme/speakaboo_theme.dart` (Light `#F7F5EE`/`#FFFFFF`/`#121116`/`#55535C`, Dark `#1B1A21`/`#26242E`/`#F7F5EE`/`#BAB7C4`/`#F4F1E8`/`#000000`, accents `#E8641C`/`#D4F03C`/`#FFCC3D`/`#3FC0EA`, `Bricolage Grotesque` + `DM Sans` + `Hind Siliguri`, 2px outlines, `(4,5)` zero-blur offset shadows), build `lib/widgets/sticker/` (`StickerCard`, `PopButton`, `PillLabel`, `HighlightHeadline`, `DotBackground`, `CharacterStage`, `StatSticker`, `TopicTicker`, header, bottom nav, input, sheet, dialog, empty, loading, error), showcase in `DebugGalleryScreen`, verify with `dart analyze` + `flutter test`, and commit on `speakaboo-v4`.
- **Last Verified Baseline:**
  - Backend pytest: `188 passed` (2026-11-28)
  - `check_docs.py`: `PASSED`
  - Flutter analyze: `No issues found!`
  - Flutter test: `61/61 passed`
- **Open Blockers for Owner (non-blocking for Phase 2 Foundation & Phase 3 logic/content):**
  - `design/reference/reference.jpg` missing (using Section 9 written spec meanwhile)
  - Android phone not connected via USB (`adb devices` empty)
  - Accept Groq Orpheus TTS terms in Groq Console (`canopylabs/orpheus-v1-english`)
  - Pronunciation provider choice/key, 30+ examiner-marked calibration answers, pass price confirmation
