# Speakaboo 🦉
> **English Speaking Companion for Learners in Bangladesh**

Speakaboo is a spoken English practice mobile app (and future physical toy companion) designed for children, school students, and university learners across Bangladesh. The goal is building spoken fluency and daily speaking confidence by conversing with distinct AI character companions who reply in short, spoken turns, gently correct grammar slips in character, and keep learners engaged through streaks, XP, and daily missions.

The app works **fully standalone without the physical device**. Hardware toy support via Bluetooth Low Energy (BLE) is ready as an optional companion.

---

## 🎯 Hard Rules & Guiding Principles

1. **Clean Architecture**: one Expo (React Native) app in `/app` that runs on Android, iPhone and the web, and a Python FastAPI backend in `/backend`. API keys live **only** in the backend `.env`.
2. **Swappable AI Providers**: STT (`SttProvider`), LLM (`LlmProvider`), and TTS (`TtsProvider`) are abstract interfaces. Defaults use Groq Whisper Large v3 Turbo, Groq chat models (`llama-4-scout-17b-16e-instruct`), and PlayAI TTS, with mock implementations for offline development and testing.
3. **Short Spoken Turns**: AI replies are strictly constrained to **max 2 sentences** and **under 200 characters per TTS chunk** for natural conversational pacing, low latency (<2.5s turnaround), and high student speaking time.
4. **Kid Safety First**: All student and AI messages pass through real-time safety classification. Violence, sexual content, self-harm, drugs, and personal identifying data (address, school, phone) are blocked and gently redirected. **Raw voice audio is NEVER stored**.
5. **Original Characters Only**: Companion characters are defined as external JSON data files (e.g. `rule_farmer` - Farmer Reggie, `dhaka_detective` - Detective Kabir, `professor_anika` - Professor Anika).
6. **Timezone-Safe Streaks**: Daily rollover operates strictly in `Asia/Dhaka` (UTC+6) time.
7. **Monetization & Entitlements**: Payment integration (`PaymentGateway`) supports bKash and Nagad with mock sandbox flows and subscription/character unlock entitlements.
8. **60-30-10 Design System**: Follows the strict warm palette:
   - 60% Background: `#FBF8F5`
   - 30% Surface: `#F1E9E1`
   - 10% Accent: `#F26B21`
   - Text Primary: `#2A211B`

---

## 🏗️ Repository Structure

```
speakaboo/
├── app/                          # Expo app: Android + iPhone + website from one TypeScript codebase
│   ├── app/                      # Screens (Expo Router): (tabs)/, class/, practice/, sign-in
│   ├── src/                      # api/ (typed client), auth/, theme/, ui/ (component kit), features/, lib/
│   └── tests/                    # Unit tests (vitest)
├── backend/                      # FastAPI backend
│   ├── routes/                   # One file per URL area
│   ├── engine/                   # Rules: course/, ielts/, talk/, progress/, account/
│   ├── content/                  # Learner content as data: courses/, practice/, characters/
│   ├── providers/                # AI Plug Room (STT/LLM/TTS) + payment gateway
│   ├── repositories/, models/    # SQLite data layer
│   └── tests/                    # Grouped like engine/ (+ payments/, platform/)
├── docs/                         # Architecture, module map, API contract, rules, plans
├── scripts/                      # dev, verify_all, check_docs, validate_content, check_answer_keys, build_listening_audio
├── eval/                         # Live scoring evaluation
└── AGENTS.md                     # Start here
```

---

## ⚙️ Setup & Installation

### Prerequisites
- Python 3.11+
- Node.js 20+ (for the app and website)
- Git

### 1. Backend Setup

```bash
# Clone the repository
git clone https://github.com/your-org/speakaboo.git
cd speakaboo

# Create and activate Python virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
# Or via pyproject.toml:
pip install -e .
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

Key environment variables:
| Variable | Default | Purpose |
|----------|---------|---------|
| `GROQ_API_KEY` | `""` | Groq API key for Whisper STT and chat models (leave empty for offline mock mode) |
| `STT_PROVIDER` | `mock` | `mock` or `groq` |
| `LLM_PROVIDER` | `mock` | `mock` or `groq` |
| `TTS_PROVIDER` | `mock` | `mock` or `groq` |
| `DATABASE_URL` | `sqlite:///./speakaboo.db` | SQLite for development, Postgres for production |
| `MONTHLY_PLAN_PRICE_BDT` | `200` | Subscription price in BDT |
| `CHARACTER_UNLOCK_PRICE_BDT`| `350` | Individual companion unlock in BDT |
| `FREE_DAILY_MINUTES` | `10` | Daily practice limit on free tier |
| `BASIC_DAILY_MINUTES` | `30` | Daily practice limit on Pro tier |
| `MULTI_CHARACTER_GROUP_CHAT`| `false` | Enable multi-character dialogue engine |

### 3. Run Backend (Windows PowerShell)

```powershell
# Start FastAPI backend server on port 8000
python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```
Interactive API documentation is accessible at `http://localhost:8000/docs` and health check at `http://localhost:8000/api/health`.

### 4. Run the app and the website (one command)

```powershell
powershell -ExecutionPolicy Bypass -File scripts/dev.ps1
```

This starts the backend on port 8000 and the Expo dev server. In the Expo window:

- press **`w`** to open the app in **Chrome** (it reloads in about a second when you save a file);
- or install **Expo Go** on your phone (same Wi-Fi as your computer) and **scan the QR code**.

The app finds the backend by itself (same address as Expo, port 8000), so there is nothing to type. Add `-Offline` to run the backend with the built-in test providers when you have no AI keys. To point the app somewhere else, set `EXPO_PUBLIC_API_URL`, or use *Me → Server address*.

### 4b. Publish the website

```powershell
cd app
npm run build:web      # writes app/dist
```

The backend serves `app/dist` automatically (or the folder in `WEB_DIST_DIR`), so one server hosts the website, the API and the same accounts as the phone app. Set `CORS_ORIGINS` to your site's address if the website is hosted on a different domain from the API.

### 5. Docker Deployment (Containerized Production)

Run the containerized backend with Docker Compose:

```bash
# Build and start container in the background
docker compose up -d --build

# View container logs
docker compose logs -f

# Check health probe
curl http://localhost:8000/api/health
```

### 6. Build the phone apps

The phone apps are built with EAS (Expo's build service), which also handles the Play Store and App Store uploads:

```powershell
cd app
npx eas-cli build --platform android     # or ios
```

---

## 🧪 Testing & Verification

### Run Backend Tests (pytest)
```bash
# Run full backend test suite
python -m pytest backend/tests/ -v
```

### Run App Checks
```bash
cd app
npx tsc --noEmit      # type-check
npx vitest run        # unit tests
npx expo-doctor       # project health
```

### Run Everything
```powershell
powershell -ExecutionPolicy Bypass -File scripts/verify_all.ps1
```

### Interactive CLI Chat
Hold a spoken or text conversation directly in the terminal:
```bash
# Text chat with Farmer Reggie:
python -m backend.cli_chat

# Audio file turn test:
python -m backend.cli_chat --audio sample.wav
```

### Run Concurrency Load Test
```bash
python -m backend.scripts.load_test --turns 50 --concurrency 10
```

### Operational & Analytics Scripts
- **Automated Reality Audit:** `python tools/reality_audit.py`
- **Provider Verification:** `python backend/scripts/verify_providers.py`
- **Retention & Daily Habits Report:** `python backend/scripts/retention_report.py`
- **Revenue & Unit-Cost Analytics:** `python backend/scripts/revenue_report.py`
- **Automated Database Backup:** `python backend/scripts/backup_db.py`

---

## 📱 Hardware Toy Companion (Bluetooth LE)

Speakaboo supports an optional physical companion toy using standard Bluetooth Low Energy:
- **Audio RX (Microphone)**: 16kHz 16-bit mono Opus streaming over BLE L2CAP / GATT.
- **Audio TX (Speaker)**: Companion response playback on the physical device.
- **Push-to-Talk Button & RGB LED**: Hardware event notifications for hands-free child practice.
- Full protocol specification documented in [`ARCHITECTURE.md`](./ARCHITECTURE.md).

---

## 🔒 Privacy & Kid Safety Compliance

- **No Voice Retention**: Voice audio is converted to text in-memory and discarded immediately.
- **COPPA & Digital Security**: No student location, school name, phone number, or photo is ever requested.
- **Data Deletion**: Complete, irreversible user data purge available via `DELETE /api/privacy/user/{user_id}` or from Settings in the app.

---

## 📄 License
Copyright © 2026 Speakaboo. All rights reserved.
