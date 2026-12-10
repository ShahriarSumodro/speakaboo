# The animated character (Dr. Theo) and the synchronized display

The product's core goal is to get people talking English more and more ([[ROADMAP]]). The home screen is therefore a
conversation with a character who is already in the room when the app opens. IELTS is a separate section (the IELTS tab).

## Character
`backend/content/characters/dr_theo.json`: an ORIGINAL character (a warm, nerdy museum palaeontologist: sweater vest, round
glasses, "Fun fact!", "Okay, okay, here's the thing..."). Not a likeness of any real person or TV character. Further characters
are a JSON file plus a model; nothing else changes.

## Feelings, lips and body (2026-12-10)
- **Five basic emotions** (happy, sad, angry, surprised, afraid, plus neutral). The server picks one per spoken line (`pick_emotion` in
  `engine/talk/avatar.py`) and sends `emotion: {name, level}` in the performance, so every screen feels the same. When the learner seems low or in
  crisis the face is soft and concerned and cheering/laughing gestures are removed. The feeling lingers about 3.5 s after the line, then fades.
- **Face channels** are shared (`app/src/avatar/emotion.ts`); each character draws them its own way. **Lip shapes** come from the words
  (`visemes.ts`), advancing only while the voice makes sound; mouth and brow outlines are shared (`face.ts`).
- Dr. Theo is drawn **anime-style** (`avatar_style: human_anime`): layered SVG line art with cel shading in `AnimeStage.tsx` (springs, blinking),
  `AnimeHead.tsx`, `AnimeBody.tsx`, `AnimeRoom.tsx`; hand placement and idle habits in `animePose.ts`. The older 3D version (`Theo.tsx`,
  `human_3d`) is still in the code; change `avatar_style` in `dr_theo.json` to switch back.
  Zappo: `Zappo.tsx` (sprite and effects), `BlockWorld.tsx`.
- **Preview** every emotion and gesture without the AI: Characters tab > "Try expressions" (`/avatar-lab`).

## One timeline for every screen
The server owns the character. A **performance** is one spoken line: `start_at_ms` (SERVER clock), `audio_offset_ms`, `duration_ms`,
`events` (state changes), `gestures` (timed: wave, walk_in, hold_on, fun_fact, excited, celebrate, sigh, adjust_glasses,
adjust_tie, laugh, tilt, nod) and `mouth` (openness 0-100 at 25 fps, **measured from the actual TTS audio**, so lips match the voice).
Engine: `backend/engine/talk/avatar.py`. Client: `app/src/avatar/performance.ts` (`Director`, `ClockSync`), `pose.ts`, `Theo.tsx`, `Stage.tsx`.

Each screen estimates the gap between its own clock and the server's (WebSocket ping/pong, quickest round trip wins) and plays the
timeline at `start_at_ms`, so a phone and a physical display move, talk and gesture together. Unit tests assert that two devices with
different clock offsets show the same frame at the same server moment.

## API
- `GET /api/avatar/time`: server clock.
- `POST /api/avatar/welcome` `{character_id?, conversation_id?}`: open the app. Starts a conversation (the character's memory gives a "welcome back,
  continue about X" greeting) or resumes the saved one (no extra quota). Returns the greeting performance with audio.
- `WS /api/avatar/stream?token=&conversation_id=[&audio=1]`: every screen watching a conversation. Messages: `hello`, `performance`
  (audio, one merged WAV, only for `audio=1` watchers), `state` (`listening` | `thinking` | `idle`), `pong`. Send `{"type":"ping"}` to measure the clock gap.
- `POST /api/conversation/turn` now also returns `performance`; the same performance is broadcast to every watcher. A turn that starts from
  the physical device (`WS /api/device/stream`) is broadcast silently to the phone/website, so they animate while the device speaks.

## The pixel display (hardware)
The display is just another watcher: connect to `WS /api/avatar/stream?token=...&conversation_id=...` (`audio=1` if the display's speaker
plays the voice; otherwise the phone does). Draw a pixel-art sprite for each `state` and `gesture`, and pick the mouth frame from
`mouth.values` at `((now_server - start_at_ms - mouth.offset_ms) / 1000) * mouth.fps`. **Not built yet**: it needs the display size and chip.

## The 3D character
`Theo.tsx` is built in code (tapered head with chin, eyes with lids, brows, nose, ears, lips and teeth, neck, torso, jointed arms with
hands and fingers, legs). It runs on Android, iPhone and the web through `@react-three/fiber` (`expo-gl` on phones), with no model file.
A professionally modelled glTF with face blend-shapes can replace it later; the pose maths (`pose.ts`) is independent of the mesh.
Verified in headless Chrome only; not yet on a physical phone.

## Hands-free conversation (voice mode)
Tap the big mic once; then it is fully hands-free: you speak, a pause (about 1.1 s) ends your turn, Dr. Theo answers, then listens again,
until you tap End. Built in `app/src/avatar/useAvatar.ts` with `vad.ts` (voice activity detection on the microphone level, adaptive to room
noise, ignores coughs and short pauses between words). The microphone is off while he speaks, so he never hears himself; tap the screen to
interrupt him. Mute pauses listening. A turn that takes over 45 s is cancelled and listening resumes.
Latency is dominated by the AI providers (about 6 s when healthy; up to 20-60 s when Groq is rate-limited). Streaming replies (`/api/conversation/stream-turn`) is the next speed-up.

## Phones and three.js
three.js's CommonJS build calls Node's `process.emitWarning` and crashes on phones. `app/metro.config.js` always resolves `three` to its ES module build.

## Characters tab and the second character (Zappo)
The **Characters** tab lists every character; picking one makes the Talk tab open with them (`app/src/lib/character.ts`, saved on the device).
`avatar_style` in the character JSON chooses how they are drawn: `human_3d` (Dr. Theo), `pixel_block` (Zappo) or `none` (voice-only portrait, for the older
coaches). `Zappo` (`backend/content/characters/zappo.json`) is an ORIGINAL small electric creature (purple, yellow bolt tail and ear tips) in a 2D
block-world scene (`app/src/avatar/Stage2D.tsx`, SVG rectangles, same server timeline: hop-in, mouth from the voice, gestures, sparks). He speaks short A2-B1 English,
treats practice as quests and XP, and ends replies with a question. His squeaky voice is the TTS voice `hannah` pitched up 1.5x (`voice_pitch` in the JSON,
`backend/engine/talk/voice.py`); adding a character needs only a JSON file, plus art if it should be animated.

**Only two characters ship:** Dr. Theo and Zappo. The older coaches (Tariq, Anika, Kabir, Rafi, Tania, Mina) were removed on 2026-12-09; lesson stories may still use first names like Rafi and Tania as fictional people, but they are not selectable characters.

## Wake by name
A switch on the Talk screen ("Wake by name", off by default, remembered). While it is on and the Talk screen is open, the mic listens for short bursts of speech (the same
voice-activity detector as conversation mode). Each burst under 7 s is sent to `POST /api/avatar/wake`, which transcribes it and checks whether a character was called
(`backend/engine/talk/wake.py`: each character lists `wake_words` in its JSON, including spellings speech-to-text tends to produce, such as "Jappo" for "Zappo"; the name must be
within the first few words, so a sentence merely mentioning Theo does not wake him). If a character is called, they answer with one of their `wake_replies` and the conversation
starts hands-free; if it is the other character, the screen switches to them first. After 60 s of nobody talking, the conversation ends and wake listening resumes.
Adding a character: add `wake_words` and `wake_replies` to its JSON; no code. Privacy: audio leaves the device only while the switch is on; the transcript is not stored; 40 checks per minute per user.

## Live turns (low latency), memory and care (2026-12-09)
- **Live turns** (`POST /api/avatar/turn`, `backend/engine/talk/live.py`): the AI reply is streamed; the first complete sentence goes to the voice at once and is
  published as its own timed `performance` segment while the rest is generated. Then `turn_done` (with `ends_at_ms`) or `turn_error`. The app uses this whenever the
  shared WebSocket is connected and falls back to `POST /api/conversation/turn`. Measured in Chrome on Groq's free tier: about 3 s from the end of speech to the character
  talking (was about 6 s when healthy). True sub-second needs a self-hosted streaming stack (speech-to-text, LLM and voice on one GPU server).
- **Memory** (`backend/engine/talk/memory.py`, table `learner_notes`): every 3 turns (and whenever the learner seems low) a small AI pass updates up to 25 short notes about
  the learner's life and one follow-up. Shared by every character, injected into the prompt, and used for a personal greeting when the app opens. Deleted with the account.
- **Care** (`backend/engine/talk/care.py`): sad or stressed learners get listening, not teaching (no corrections that turn). Possible crisis (self-harm words or the AI's mood
  tag): the character answers warmly and the app always adds the Kaan Pete Roi helpline (09612-119911) and 999. Speakaboo is a friend to talk to, not therapy;
  re-confirm helpline details before launch.

## What 15 simulated learners taught us (2026-12-09)
`scripts/simulate_learners.py` plays real conversations: an AI plays a learner from `scripts/sim/personas.json`, the Windows voice speaks the line, and it
goes through the real `/api/avatar/turn` and stream; every turn is checked and an AI reviewer scores the transcript (reports in `scripts/sim/out/`, not
committed). Run one at a time: `python scripts/simulate_learners.py --only p03`. Fixes that came from it:
- **Model choice under the free tier** (`providers/groq_llm.py`): reasoning models had spent the whole reply budget "thinking" (replies shrank to
  "Zap! You"); thinking is now off for live speech (`reasoning_params`). When a model is rate limited, the next free model is used at once; when all are,
  only the first one to free up is awaited; when all need minutes (daily token limit), the learner is told how long ("I need a short rest... about 3
  minutes") and hands-free listening pauses. Live speech has its own slots, so it never queues behind memory updates.
- **Prompt and format**: the teaching-notes line is kept by showing earlier replies in the full format and a short reminder beside the learner's words;
  only the last ~3,000 characters of history are sent (older facts come from memory notes); a reply that just repeats the learner is caught before any
  voice is made and asked again once.
- **Conversation**: characters have a small consistent life to answer "what's your favourite book?"; they follow what the learner wants (interview
  practice, not the default "five sentences" goal), let people go when they say goodbye or need to study, switch to light topics for one-word answers,
  never repeat their greeting question, and never treat the profile's IELTS default as the learner's goal.
- **Slow mode**: "you talk slow, yes?" turns on very short, simple sentences and a slower device voice for the rest of the conversation.
- **Speech-to-text hint**: the learner's notes and common Bangladeshi names (Shakib, Mirpur, Sylhet...) are passed to Whisper.
- **Server restarts**: the app sends `character_id` with each turn and stream connection, so a conversation lost in a restart is picked up again under
  the same id instead of "Conversation not found".
- **Personal greeting**: given room for a reasoning model (80 tokens returned an empty greeting from gpt-oss-120b).
- **Limits found**: Groq's free tier allows ~8,000 tokens a minute per model and a daily token allowance per model; one day of 15 simulated learners used
  the daily allowance of all three models. Real users need a paid tier or a self-hosted model.

## When the server voice runs out (free tiers)
Groq's free TTS has a quota; when it is used up it answers "retry in ~26 minutes". The voice layer now fails fast (no long sleeps in `groq_tts.py` or
`ResilientVoice`), pauses itself (`voice_available()` in `backend/engine/talk/voice.py`) and marks lines `voice_fallback` with the character's `device_voice`
(pitch, rate). The app then speaks them with the phone's own voice (`speakQueued` in `app/src/lib/audio.ts`): free, unlimited, and the conversation never stalls.
Every voice call also has a time budget (12 s; 8 s for the welcome).
