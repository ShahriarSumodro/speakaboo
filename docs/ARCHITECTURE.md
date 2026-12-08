# Speakaboo — System Architecture

## Overview
Speakaboo is a voice-first English speaking companion for learners in Bangladesh. It consists of:
1. **Expo App (`app/`)** (React Native + TypeScript; one codebase for Android, iPhone and the website): Records learner speech, streams/receives character replies + audio chunks, teaches the 90-day IELTS journey, renders corrections, and tracks streaks, vocabulary and band estimates.
2. **FastAPI Backend (`backend/`)**: Orchestrates STT -> Safety -> Level -> LLM -> Correction -> Safety -> TTS, persists state in SQLite (`speakaboo.db`), and exposes REST + SSE endpoints.

## Backend Layers
```
backend/main.py (FastAPI app, CORS, 120 req/min rate limiter, 10MB max upload, crash telemetry)
  └── backend/routes/ (HTTP endpoints, Pydantic schemas, Depends(get_current_user_id))
        ├── backend/engine/ (business logic, grouped: course/ · ielts/ · talk/ · progress/ · account/)
        ├── backend/content/ (learner content as data: courses/, practice/, characters/)
        ├── backend/providers/ (external adapters: groq_stt, groq_llm, groq_tts, payment, mock)
        └── backend/repositories/ (BaseRepository ABC + SqliteRepository with 16 tables, WAL mode)
              └── backend/models/ (dataclasses & enums: user.py, learning.py)
```

## App Layers
```
app/app/_layout.tsx (fonts, ThemeProvider, AuthProvider, navigation stack)
  ├── app/app/(tabs)/ (Today · Journey · Practice · Me; sidebar on laptops, bottom bar on phones)
  ├── app/app/class/[topicId].tsx, app/app/practice/*.tsx (a class; each practice skill)
  └── app/src/
        ├── features/ (shared screen pieces: question card, speak-and-mark, reports)
        ├── ui/ (the one component kit) and theme/ (light/dark palettes, fonts, layout hook)
        ├── auth/ (guest + email accounts; token kept in secure storage or localStorage)
        ├── api/ (typed client: base-URL detection, bearer token, one 401 retry, readable errors)
        └── lib/ (audio record/play, storage, journey helpers)
```

The same build runs as the website. `npm run build:web` exports it to `app/dist`; the backend serves that folder
(`WEB_DIST_DIR`), so one server hosts the website, the API and the same accounts as the phone apps.

## Physical companion device (backend only)

A future device is just another microphone/speaker: it connects over the WebSocket protocol in `backend/routes/device.py`
(see `docs/ai/01_conversation_pipeline.md`). There is no app pairing screen yet.
