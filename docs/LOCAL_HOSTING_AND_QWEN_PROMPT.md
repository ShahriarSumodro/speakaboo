# Speakaboo: fully local hosting, system description, and the Qwen build prompt

## 1. Can everything run locally?

**Yes in design, but this PC is too small for the AI part.**

Speakaboo already has swappable providers (`backend/providers/registry.py`, env vars `STT_PROVIDER`, `LLM_PROVIDER`, `TTS_PROVIDER`). Only three things call the cloud (Groq): speech-to-text, the language model, and text-to-speech. Everything else (accounts, 90-day course, IELTS content, progress, SQLite) is already local.

| Part | Local replacement | Runs on this PC (i5-1334U, 8 GB RAM, no GPU)? |
|---|---|---|
| Web/API server, SQLite, course content | already local | Yes |
| STT (Groq whisper-large-v3-turbo) | faster-whisper (`small` or `medium`, int8) | Yes for `small`, about 1-3 s per short clip |
| TTS (Groq Orpheus) | Piper or Kokoro (CPU voices) | Yes |
| LLM (Groq qwen3 / gpt-oss) | Qwen served by llama.cpp / Ollama / vLLM (OpenAI-compatible) | **No.** A 1.5-4B model runs at a few tokens/s with weak corrections; IELTS band scoring needs 14B+ |
| Public access | Tailscale Funnel or Cloudflare Tunnel | Yes (PC must stay on) |

**What it takes for real users:** one GPU machine (a 24 GB card such as an RTX 3090/4090 serves a quantised 14-32B Qwen to a modest number of simultaneous learners; use vLLM for batching). A rented GPU is the only cost. Faster-whisper and Piper can share that box or run on CPU.

**What changes in code:** add three provider adapters that speak OpenAI-compatible HTTP (`/v1/chat/completions` streaming, `/v1/audio/transcriptions`, `/v1/audio/speech`), register them, and set env vars. Keep prompts, scoring, safety, and the live pipeline unchanged. Re-run the voice and app simulations to compare quality.

**Risks to test before switching:**
- Live-turn latency (target: first audio under 2.5 s).
- Correction quality (`###` + JSON notes line must still parse).
- IELTS scoring must stay consistent (`eval/run_live_eval.py`).
- Crisis/safety replies must not degrade (fixed `CRISIS_REPLY` stays model-independent).

## 2. System description (as built)

**Product.** Speakaboo helps people speak English more. IELTS is a by-product. Learners talk to a character: Dr. Theo (3D human) or Zappo (purple pixel creature). A pixel-display device mirroring the character is a planned add-on. Target: 10,000 daily-active device customers in six months, from students and companionship users. Learners are 16+.

**Clients.** One Expo (React Native + TypeScript) app for Android, iPhone, and web: `app/app` (Expo Router screens), `app/src/api` (typed client), `src/auth`, `src/theme`, `src/ui`, `src/features`, `src/lib`, `src/avatar` (hands-free voice loop, 3D/pixel characters).

**Backend.** FastAPI + SQLite (`backend/`): `routes/` (one file per URL area) -> `engine/{course,ielts,talk,progress,account}/` (rules) -> `repositories/sqlite_repo.py`. Providers in `providers/` (Groq STT/LLM/TTS, mocks only for tests).

**Main features.**
- Voice conversation with the character: streamed LLM reply, spoken back with TTS, inline correction notes, slow mode, session mood, memory of past sessions, a next-day check-in, wake word, interrupt.
- Care and safety: wide crisis pattern, fixed crisis reply (with helpline), worst-mood memory, narrowed violence filter, echo/noise filters.
- 90-day course: 90 JSON classes (video-style lessons, question groups, flashcards, produce/writing step), XP (10 correct, 3 tried, 50 per first class completion), streaks, daily review (Leitner), flashcards into vocabulary, writing check, "say it out loud with the character".
- IELTS: Listening, Reading, Writing, Speaking tests (8 speaking sets), mocks per track, band scoring from AI against descriptors only (`rubric_scoring.py`, raises `ScoringUnavailable` if the AI fails; no fake scores).
- Practice: shadowing (26 scripts, 2 XP awards per script per day), vocabulary with search and meanings, listening and reading tests.
- Accounts: email/password, goal and level onboarding, per-user rate limiting, AI quota, data deletion, Free + IELTS Pass plans.
- Asia/Dhaka (UTC+6) for streaks, daily caps, and review dates.

**Rules that must survive any rewrite.** No mocks in product code; no swallowed errors; engine/models/repositories/providers never import routes; app `src/api` and `src/lib` never import UI; every app URL has a backend route; TTS chunks at most 200 characters (applies to Orpheus; check the new engine's limit); listening audio is pre-built; only a human sets `teacher_checked`; no keyword/length heuristic scores.

**Testing.** 333 backend tests, `tsc`, 41 vitest tests, `scripts/verify_all.ps1`. 15 voice-persona simulations (`scripts/simulate_learners.py`) and 20 app-learner simulations (`scripts/simulate_app.py`); results in `docs/TEST_SUBJECTS.md`.

**Known open items.** Thin explanations in about 1,100 questions and 33 classes with guessable options (AI rewrite jobs wait for model quota); few listening tests and mocks per track; no everyday/job-interview course; helpline number to reconfirm before launch.

## 3. Prompt for Qwen (paste as the first message)

```
You are a senior engineer. Work inside the existing repository at F:\Speakaboo.
Read AGENTS.md first, then docs/ARCHITECTURE.md, docs/DATA_FLOW.md,
docs/DOMAIN_RULES.md, and docs/LOCAL_HOSTING_AND_QWEN_PROMPT.md.

GOAL
Make Speakaboo run with NO paid or cloud AI service. Replace the Groq providers
with self-hosted open models, without changing product behaviour:
  - LLM: Qwen (instruct, 14B or larger when a GPU exists; 4B only for dev) served
    by an OpenAI-compatible server (llama.cpp server, Ollama, or vLLM).
  - STT: faster-whisper (small/medium) behind an OpenAI-style
    /v1/audio/transcriptions endpoint.
  - TTS: Piper or Kokoro behind /v1/audio/speech returning WAV.
Everything else (accounts, course, IELTS, SQLite) stays as is.

STEPS (do them in order; commit after each; run tests after each)
1. Read backend/providers/{base.py,registry.py,groq_llm.py,groq_stt.py,groq_tts.py}
   and backend/config.py. Write a short plan listing exactly which files change.
2. Add providers/local_llm.py (streaming, same interface as groq_llm incl. the
   RateLimitError / fail-fast behaviour for live speech and wait-allowed
   behaviour for background calls), local_stt.py, local_tts.py. Add
   LLM_PROVIDER=local, STT_PROVIDER=local, TTS_PROVIDER=local and env vars
   LOCAL_LLM_URL, LOCAL_LLM_MODEL, LOCAL_STT_URL, LOCAL_TTS_URL, LOCAL_TTS_VOICE
   in config.py and .env.example. Keep Groq providers working.
3. Handle model differences: Qwen thinking mode (disable it for live speech;
   see reasoning_params in groq_llm.py), TTS max characters per request, audio
   formats the app already plays.
4. Add a docker-compose.yml (or scripts/local_stack.ps1) that starts the model
   server, the STT/TTS server, and the backend. Document hardware needs.
5. Tests: unit tests for each new provider using a fake local HTTP server
   (not a product-code mock). Keep all 333+ existing tests green.
6. Quality gates, run against the local stack and report numbers:
   - python scripts/simulate_learners.py (voice personas) and
     python scripts/simulate_app.py (20 app learners); compare with
     docs/TEST_SUBJECTS.md.
   - eval/run_live_eval.py: IELTS scoring order and repeatability.
   - Latency: time from end of speech to first audio byte; target under 2.5 s.
   - The live notes line (### + JSON) must parse in at least 98% of turns.
   - Crisis messages must always return CRISIS_REPLY.
7. Write docs/LOCAL_STACK.md: how to run, hardware sizing (how many
   simultaneous learners per GPU), and how to expose it (Tailscale Funnel or
   Cloudflare Tunnel; HTTPS is required for phones).

RULES
- Follow AGENTS.md exactly: no mocks in product code, no swallowed errors,
  layering boundaries, Asia/Dhaka dates, no fake scores.
- Do not change prompts, scoring rubrics, or safety text unless a test shows the
  local model needs it; if so, change the smallest thing and explain why.
- Do not invent results. If something fails or you cannot test it (no GPU),
  say so plainly.
- Run: powershell -ExecutionPolicy Bypass -File scripts/verify_all.ps1 before
  finishing, and report its real output.

DELIVER: the code, the docs, a table of before/after quality and latency
numbers, and a list of anything still unverified.
```
