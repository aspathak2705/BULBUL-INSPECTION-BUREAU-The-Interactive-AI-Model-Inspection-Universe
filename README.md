# SARVAM AI INSPECTION BUREAU

> Every Model Has a Case. Every Case Deserves an Inspection.

A 2D pixel-art adventure game and AI model inspection platform built for the Sarvam Year-End Hackathon.

The Bureau is a modular inspection platform styled as a calm, Japanese-inspired research institution. **Bulbul V4 Pro** (`bulbul:v4-pro`) is the first flagship inspection division. Future divisions (speech recognition, translation, language intelligence) are planned architecture slots only and are **not** implemented yet.

## Current Implementation Status (Day 1)

### Implemented
- Repository foundation, environment templates, and documentation.
- **Next.js + TypeScript** App Router frontend with landing/boot screen (`/`) and Bureau workspace (`/bureau`).
- **Phaser 3** client-only mount with pixel-art nearest-neighbor scaling, responsive container, proper teardown, and a minimal verification scene.
- **FastAPI** backend modular monolith with:
  - `GET /health`
  - `GET /api/v1/integrations/sarvam/bulbul/status`
  - `POST /api/v1/inspections/bulbul/generate`
  - `GET /api/v1/inspections`
  - `GET /api/v1/inspections/{inspection_id}`
  - `GET /api/v1/inspections/{inspection_id}/audio`
- **Real Sarvam Bulbul V4 Pro SDK adapter** (`sarvamai==0.1.54a1` → `client.text_to_speech.convert`) with strict input validation, bounded timeout (90s default), and explicit handling for missing key, 403 auth, 422 Pro-not-enabled, 429/503/504 availability, and malformed audio responses.
- **SQLite persistence** for inspection records, audio artifact metadata, and API metadata.
- **Local filesystem storage** for generated audio under `backend/storage/audio/` (excluded from Git).
- **Functional Day 1 Inspection Interface** on `/bureau` to run a real generation, play returned audio, and view inspection ID, request ID, warnings, and errors.

### Not Implemented Yet (Day 2+)
- Full title screen, narrative intro, Chief AI Inspector character, controls tutorial.
- Connected Bureau tilemap, living NPC staff, department rooms, and department heads.
- EmotionOS, Bulbul Breaker, Voice Passport, Prosody Studio, PronounceIQ, Voice Chaos Lab workflows.
- Central Inspection Authority dossier generation.
- Saaras (STT), Mayura (translation), and other non-Bulbul divisions.

## Tech Stack

- **Frontend:** Next.js 15, React 19, TypeScript, Phaser 3
- **Backend:** Python 3.10+, FastAPI, Uvicorn, Pydantic v2, `sarvamai==0.1.54a1`, HTTPX
- **Database:** SQLite (standard library `sqlite3`)
- **Storage:** Local filesystem (`backend/storage/`)

See [PROJECT_SCOPE.md](PROJECT_SCOPE.md) and [ARCHITECTURE.md](ARCHITECTURE.md) for concise scope and architecture docs.

## Repository Structure

```text
SARVAM AI INSPECTION BUREAU/
├── frontend/
│   ├── app/
│   │   ├── layout.tsx
│   │   ├── globals.css
│   │   ├── page.tsx              # Landing / boot screen
│   │   └── bureau/
│   │       └── page.tsx          # Phaser mount + Day 1 Bulbul verification tool
│   ├── components/
│   │   ├── game/
│   │   │   └── PhaserGame.tsx    # Client-only Phaser wrapper with safe cleanup
│   │   └── inspection/
│   │       └── BulbulInspector.tsx
│   ├── game/
│   │   ├── config/gameConfig.ts
│   │   └── scenes/BootVerifyScene.ts
│   ├── lib/
│   │   ├── api.ts
│   │   └── bulbulCatalog.ts
│   ├── types/inspection.ts
│   └── package.json
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/routes.py
│   │   ├── core/config.py
│   │   ├── core/database.py
│   │   ├── integrations/sarvam/client.py
│   │   ├── models/bulbul_catalog.py
│   │   ├── repositories/inspection_repo.py
│   │   ├── schemas/inspection.py
│   │   └── services/inspection_service.py
│   ├── storage/
│   │   ├── audio/.gitkeep
│   │   └── evidence/.gitkeep
│   ├── tests/
│   │   └── test_backend.py
│   └── requirements.txt
├── design (1).md                 # Game design document (source of truth)
├── .env.example
└── .gitignore
```

## Prerequisites

- Node.js 20+ (verified with v22.19.0)
- npm 10+ (verified with 11.1.0)
- Python 3.10+ (verified with 3.10.11)

## Setup & Run

### 1. Environment Variables

Copy `.env.example` to `.env` in the repository root and set your real `SARVAM_API_KEY`:

```powershell
Copy-Item .env.example .env
```

Never place `SARVAM_API_KEY` in `frontend/.env.local` or any `NEXT_PUBLIC_*` variable.

### 2. Backend Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Health check: `http://localhost:8000/health`

### 3. Frontend Setup

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`, enter the Bureau (`/bureau`), and verify:
1. The Phaser 3 pixel-art canvas boots cleanly.
2. The Bulbul V4 Pro API status card reflects actual credential/account state.
3. Submit text (<= 500 chars) with a verified language and compatible speaker.
4. On success, play the real audio from the backend and inspect saved evidence metadata.

## Running a Real Bulbul V4 Pro Generation

Via UI (`/bureau`) or directly via API:

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/inspections/bulbul/generate `
  -ContentType "application/json" `
  -Body '{"text":"Welcome to the Sarvam AI Inspection Bureau. Every model deserves a careful inspection.","target_language_code":"en-IN","speaker":"simran_en_customer"}'
```

## Known Limitations

- `bulbul:v4-pro` requires explicit Pro access enabled on your Sarvam account. HTTP 422 indicates Pro access is not enabled.
- An API key being present does **not** prove Pro access; `/api/v1/integrations/sarvam/bulbul/status` reports `configured_unverified` until a real generation verifies access.
- Text length is capped at 500 characters per the documented Bulbul V4 Pro REST limit.
- Audio streaming is **not** used in Day 1; REST synchronous generation is used.
- Only verified starter persona voices are listed in the Day 1 selector.

## Security Notes

- `SARVAM_API_KEY` stays strictly on the FastAPI server and is never sent to the browser, stored in SQLite, or written to logs.
- Generated audio files use UUID-based safe filenames validated against the storage root to prevent path traversal.
- SQLite databases (`*.db`) and generated audio (`backend/storage/audio/*`) are gitignored.
