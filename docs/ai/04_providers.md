# Spec 04: AI Plug Room (`backend/providers/`)

## Purpose
One interface per job (`brain`, `ears`, `voice`, `pronunciation`), wired solely by `registry.py` reading `backend/config.py`. Zero provider names appear in `routes/`, `engine/`, `models/`, or `repositories/`.

## Rules & Invariants
1. `PronunciationProvider` defaults to `UnconnectedPronunciationProvider` (`PRONUNCIATION_PROVIDER=none`), setting `scored=False` and `"Pronunciation not scored — speaking estimate excludes pronunciation."` on Speaking reports until a real provider is connected.
2. `TestEcho*` (`second_test_adapter.py`) provides a full second adapter swapped solely via settings (`test_echo`).
3. `ResilientBrain`, `ResilientEars`, `ResilientVoice` (`resilience.py`) provide bounded concurrency queues, retries on `RateLimitError`, kind error messages, and `VoiceAudioCache` (memory + disk).
4. Per-user & per-feature AI costs are logged in `ai_cost_logs` and capped by `daily_user_cost_limit_usd`.
