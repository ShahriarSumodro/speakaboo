# Speakaboo v4 — Third-Party Licenses & Assets

> Only free tools, fonts, and assets with commercial-use licences are permitted (Hard Rule 8).

## Fonts (`google_fonts`, SIL Open Font License 1.1 — Commercial Use Allowed)
| Font | Purpose | License | Verified |
|---|---|---|---|
| **Bricolage Grotesque** (Variable ExtraBold / Bold, bundled in `app/assets/fonts/BricolageGrotesque.ttf`) | Sticker Pop display headlines | SIL OFL 1.1 | Checked 2026-11-28 |
| **DM Sans** (Variable, bundled in `app/assets/fonts/DMSans.ttf`) | English body, UI, exam readability | SIL OFL 1.1 | Checked 2026-11-28 |
| **Hind Siliguri** (Regular/Bold, bundled in `app/assets/fonts/HindSiliguri-*.ttf`) | Bangla UI & help fallback | SIL OFL 1.1 | Checked 2026-11-28 |

## Flutter Packages (`app/pubspec.yaml`)
| Package | Purpose | License |
|---|---|---|
| `flutter` | UI framework | BSD-3-Clause |
| `cupertino_icons` | Icons | MIT |
| `http` | HTTP/SSE client | BSD-3-Clause |
| `record` | Microphone audio capture | BSD-3-Clause / Apache-2.0 |
| `audioplayers` | Audio playback | MIT |
| `provider` | State management | MIT |
| `path_provider` | Local file paths | BSD-3-Clause |
| `shared_preferences` | Local preferences & cache | BSD-3-Clause |
| `google_fonts` | Font loading | Apache-2.0 |
| `flutter_animate` | UI animations | MIT |
| `confetti` | Achievement celebration effects | MIT |
| `flutter_tts` | On-device TTS fallback | MIT |
| `flutter_lints` | Static analysis | BSD-3-Clause |

## Backend Python Packages (`backend/requirements.txt` & `pyproject.toml`)
| Package | Purpose | License |
|---|---|---|
| `fastapi` | Web API framework | MIT |
| `uvicorn` | ASGI server | BSD-3-Clause |
| `httpx` | Async HTTP client | BSD-3-Clause |
| `aiosqlite` | Async SQLite driver | MIT |
| `python-multipart` | Multipart file uploads | Apache-2.0 |
| `pydantic` | Data validation | MIT |
| `pytest` / `pytest-asyncio` | Automated testing | MIT / Apache-2.0 |

## Visual & Audio Assets
- Custom Flutter vector illustrations (`CustomPainter`) written originally for Speakaboo: **100% original, project-owned**.
- TTS audio: Generated at runtime via configured server `voice` provider (Groq `canopylabs/orpheus-v1-english` during development, subject to Groq terms; replaceable via AI Plug Room).
