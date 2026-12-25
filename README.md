<div align="center">

<img src="assests/title_emblem.png" alt="Sarvam AI Inspection Bureau Emblem" width="140" />

# 🏛️ SARVAM AI INSPECTION BUREAU

> **Every Model Has a Case. Every Case Deserves an Inspection.**

*A playable, Japanese-inspired 2D pixel-art RPG and evidence-backed multi-product AI inspection platform built for the Sarvam Year-End Hackathon.*

<p>
  <img src="https://img.shields.io/badge/Next.js-15.5.31-1e1610?style=for-the-badge&logo=nextdotjs&logoColor=c99a4b" alt="Next.js 15" />
  <img src="https://img.shields.io/badge/Phaser-3.87-1e1610?style=for-the-badge&logo=phaser&logoColor=c99a4b" alt="Phaser 3" />
  <img src="https://img.shields.io/badge/FastAPI-0.115-1e1610?style=for-the-badge&logo=fastapi&logoColor=6d8c5d" alt="FastAPI" />
  <img src="https://img.shields.io/badge/SQLite-Evidence_Ledger-1e1610?style=for-the-badge&logo=sqlite&logoColor=f3ead8" alt="SQLite" />
  <img src="https://img.shields.io/badge/Sarvam_SDK-0.1.54a1-c99a4b?style=for-the-badge&labelColor=1e1610" alt="Sarvam SDK" />
  <img src="https://img.shields.io/badge/Products_Live--Verified-9%2F9-6d8c5d?style=for-the-badge&labelColor=1e1610" alt="9/9 Products Live Verified" />
  <img src="https://img.shields.io/badge/Tests-28%2F28_Passing-6d8c5d?style=for-the-badge&labelColor=1e1610" alt="28/28 Tests Passing" />
</p>

<img src="assests/title_background.png" alt="Sarvam AI Inspection Bureau — Japanese-inspired Research Institution" width="100%" />

</div>

---

## 🌸 Overview

**SARVAM AI INSPECTION BUREAU** replaces static AI demo dashboards with a calm, navigable, top-down pixel-art research institution. You step into the shoes of the **Chief AI Inspector**, explore connected wooden-and-shoji departments, meet division specialists, register investigation cases, and execute **genuine, persisted Sarvam AI API inspections** directly from in-world terminals.

**Core Principles:**
- 🔍 **No fake outputs or mock successes** — every product status in the registry is computed dynamically from real SQLite execution records.
- 🧾 **Traceable evidence** — API request IDs, latencies, HTTP statuses, warnings, WAV artifacts, uploaded PDFs, and JSON evidence files are persisted locally.
- ⚖️ **Honest evaluation** — requested generation parameters (`pace`, `pitch`, `loudness`, `intended_emotion`) are kept strictly separate from measured container properties (`duration`, `sample_rate_hz`, `file_size_bytes`). WER/CER are explicitly documented as text-discrepancy metrics, not direct pronunciation scores.
- 🔐 **Backend-only secrets** — `SARVAM_API_KEY` never leaves the FastAPI server.

---

## 🎮 The Playable Bureau (`66 × 26` Grid · `2112 × 832 px`)

Built on a crisp nearest-neighbor `32×32` tile placement grid (`pixelArt: true`, `antialias: false`, `roundPixels: true`, `zoom: 1.25`) with smooth rounded camera follow, foot-only Arcade Physics collision, bottom-centered depth sorting, subtle lantern flicker (respecting `prefers-reduced-motion`), and a typed `BureauEventBridge` between Phaser and React.

**Controls:** `WASD` / `Arrow Keys` Move (normalized diagonal) · `E` / `Enter` Interact · `Esc` Close terminal (preserves exact player position & locks movement while open)

### 🧭 Connected Departments & Staff

| Division | Department ID | Wing / Theme | Lead Specialist | Primary Capability |
| :--- | :--- | :--- | :--- | :--- |
| <img src="frontend/public/assets/portraits/receptionist.png" width="44" /> **Reception & Atrium** | `reception` | South-Center · Stone & Warm Wood | **Hana Kobayashi** | Arrival hall, directory, navigation guide |
| <img src="frontend/public/assets/portraits/bulbul_head.png" width="44" /> **Bulbul Breaker** | `bulbul_breaker` | North-West · Light Wood | **Dr. Mei Takahashi** | Edge-case & stress TTS (`bulbul:v4-pro`) |
| <img src="frontend/public/assets/portraits/analyst.png" width="44" /> **EmotionOS** | `emotionos` | North-Center · Tatami | **Aiko Watanabe** | Emotion-intent TTS inspection (`bulbul:v4-pro`) |
| <img src="frontend/public/assets/portraits/engineer.png" width="44" /> **Prosody Studio** | `prosody_studio` | North-East · Dark Walnut | **Kenji Sato** | Pace/pitch/loudness TTS (`bulbul:v4-pro`) |
| <img src="frontend/public/assets/portraits/researcher.png" width="44" /> **Document Intelligence** | `document_intelligence` | East · Cream Tile | **Renji Mori** | PDF/PNG/JPEG OCR (`sarvam-vision-v1`) |
| <img src="frontend/public/assets/portraits/dictate.png" width="44" /> **Dictate Division** | `dictate_division` | South-East · Light Wood | **Haruto Fujimoto** | Clean dictation vs Saaras (`POST /v2/dictate`) |
| <img src="frontend/public/assets/portraits/lab_scientist.png" width="44" /> **Token Factory Lab** | `token_factory_lab` | Far-East · Dark Walnut | **Dr. Akira Nakamura** | Open-weight benchmarks vs `sarvam-105b` |

<div align="center">
  <img src="assests/chief_inspector_portrait.png" alt="Chief AI Inspector" width="120" /><br/>
  <sub><b>Chief AI Inspector</b> — Player protagonist with 4-direction idle & walk animations</sub>
</div>

---

## 🧩 Verified Sarvam AI Integrations (`9 / 9 LIVE_VERIFIED`)

All nine integrations execute real HTTP requests through the official **`sarvamai==0.1.54a1`** Python SDK and persist machine-readable evidence in SQLite (`backend/bureau.db`) and `backend/storage/`.

| # | Product | Model / Endpoint | SDK Method | Bureau Feature | Status |
| :---: | :--- | :--- | :--- | :--- | :---: |
| 1 | **Bulbul V4 Pro** | `bulbul:v4-pro` (`POST /text-to-speech`) | `text_to_speech.convert` | Playable voice departments + WAV artifacts | `LIVE_VERIFIED` |
| 2 | **Saaras V4** | `saaras:v4` (`POST /speech-to-text`) | `speech_to_text.transcribe` | Independent ASR verification + WER/CER | `LIVE_VERIFIED` |
| 3 | **Mayura** | `mayura:v1` (`POST /translate`) | `text.translate` | Conversational & code-mixed translation | `LIVE_VERIFIED` |
| 4 | **Sarvam-Translate** | `sarvam-translate:v1` (`POST /translate`) | `text.translate` | Formal translation side-by-side baseline | `LIVE_VERIFIED` |
| 5 | **Sarvam 105B** | `sarvam-105b` (`POST /v2/chat/completions`) | `chat.completions_v2` | Evidence analysis + ID verification filter | `LIVE_VERIFIED` |
| 6 | **Sarvam Prism** | `sarvam-prism` (`POST /v2/systemone`) | `decisions.create` | Structured verdict (`PASS`/`WARNING`/`FAILURE`/`INCONCLUSIVE`) | `LIVE_VERIFIED` |
| 7 | **Sarvam Vision** | `sarvam-vision-v1` (`POST /doc-ai/v1/job/parse`) | `doc_ai.parse` | PDF/PNG/JPEG parsing, page/block counts, phrase extraction | `LIVE_VERIFIED` |
| 8 | **Sarvam Dictate** | `dictate-v1-2026-11-11` (`POST /v2/dictate`) | `dictate.transcribe` | Clean dictation compared vs Saaras V4 | `LIVE_VERIFIED` |
| 9 | **Token Factory** | `qwen38-27b`, `gemma4`, `glm5.3-flash`, `deepseekv4.1-flash-1017` | `chat.completions_v2` | Live model discovery + 3 deterministic benchmarks vs `105B` | `LIVE_VERIFIED` |

> **Competition Scoring Note:** In the hackathon form, *Mayura / Sarvam Translate* share one grouped checkbox (`8/11` eligible categories = **55 verified product points** under `3 × 10 + 5 × 5`). `Voice Agents`, `Content Studio`, and `Cowork` are honestly **not implemented** (`Cowork` has no public REST API).

---

## 🌐 Indian Language Coverage

All **10 Indian languages** (`hi-IN`, `bn-IN`, `gu-IN`, `kn-IN`, `ml-IN`, `mr-IN`, `od-IN`, `pa-IN`, `ta-IN`, `te-IN`) plus **English (India)** (`en-IN`) are supported across Bureau divisions:

- **Bulbul V4 Pro** (`bulbul:v4-pro`): verified native speakers configured for `en-IN`, `hi-IN`, `bn-IN`, `gu-IN`, `kn-IN`, `mr-IN`, `pa-IN`, `ta-IN`, `te-IN`.
- **Translation (`mayura:v1` / `sarvam-translate:v1`), Saaras V4, Dictate & Document AI:** all 10 Indian languages including **Malayalam (`ml-IN`)** and **Odia (`od-IN`)**, both live-verified via `sarvam-translate:v1`. *(Note: `as-IN` is explicitly excluded from `bulbul:v4-pro` after live API verification.)*

---

## 🏗️ System Architecture

```mermaid
flowchart LR
  subgraph Client["Browser · Next.js 15 + Phaser 3"]
    P["Phaser 3 BureauScene<br/>(66×26 Tilemap · Player · NPCs)"]
    B["Typed BureauEventBridge"]
    UI["Department Terminals &<br/>Product Registry (React 19)"]
    P <--> B <--> UI
  end

  subgraph Server["FastAPI Backend · Modular Monolith"]
    R["Routes: Day 1 · Day 2 · Stage 3 ·<br/>Phase B · Phase C"]
    S["Inspection Services &<br/>Deterministic Evaluators"]
    A["Sarvam SDK Adapters<br/>(sarvamai==0.1.54a1)"]
    DB[("SQLite<br/>backend/bureau.db")]
    FS["Local Storage<br/>audio/ · evidence/ · documents/"]
    R --> S --> A
    S --> DB
    S --> FS
  end

  UI -- "HTTP JSON (no secrets)" --> R
  A -- "api-subscription-key" --> API["Sarvam AI Cloud API<br/>(api.sarvam.ai)"]
```

---

## 🔌 Key API Endpoints

| Area | Method & Path | Purpose |
| :--- | :--- | :--- |
| System | `GET /health` | Backend, SQLite, and storage readiness |
| Registry | `GET /api/v1/catalog/products` | Live DB-derived product verification status |
| Cases | `POST /api/v1/cases`, `GET /api/v1/cases`, `GET /api/v1/cases/{id}` | Register cases bound to `bulbul:v4-pro` & view history |
| Voice Depts | `POST /api/v1/departments/{department_id}/inspect` | Execute `bulbul_breaker`, `emotionos`, `prosody_studio` |
| Bulbul (Day 1) | `POST /api/v1/inspections/bulbul/generate`, `GET /api/v1/inspections/{id}/audio` | Generate & stream inline WAV/MP3 |
| Saaras V4 | `POST /api/v1/inspections/{id}/saaras/transcribe` | Transcribe Bulbul audio + compute WER/CER |
| Dictate | `POST /api/v1/inspections/{id}/dictate`, `POST /api/v1/dictate/upload` | Clean dictation + side-by-side Saaras comparison |
| Translation | `POST /api/v1/translations/compare`, `GET /api/v1/translations/test-cases` | Compare `mayura:v1` vs `sarvam-translate:v1` |
| 105B / Prism | `POST /api/v1/inspections/{id}/analysis`, `POST /api/v1/inspections/{id}/classify` | Evidence analysis & Prism decision verdict |
| Document AI | `POST /api/v1/documents/inspect`, `GET /api/v1/documents/{id}/download` | Validate & parse PDF/PNG/JPEG, safe download |
| Token Factory | `GET /api/v1/token-factory/{models,benchmarks}`, `POST /api/v1/token-factory/{run,compare}` | Open-weight benchmarks vs `sarvam-105b` |

---

## 📂 Repository Structure

```text
SARVAM AI INSPECTION BUREAU/
├── assests/                         # Original pixel-art sprite sheets & portraits (preserved)
├── backend/
│   ├── app/
│   │   ├── api/                     # routes, day2_routes, stage3_routes, phase_b_routes, phase_c_routes
│   │   ├── core/                    # config.py, database.py (additive SQLite migrations)
│   │   ├── integrations/sarvam/     # client, common, catalog, saaras, dictate, translate, vision, token_factory
│   │   ├── models/bulbul_catalog.py # Verified languages & bulbul:v4-pro native speakers
│   │   ├── repositories/            # case_repo, inspection_repo, execution_repo
│   │   ├── schemas/                 # Pydantic v2 contracts
│   │   └── services/                # Department, speech, dictate, translation, vision, 105B, prism, TF
│   ├── storage/                     # audio/, evidence/, documents/ (gitignored artifacts)
│   ├── tests/                       # 28 bounded unit & mocked-transport tests
│   └── requirements.txt
├── frontend/
│   ├── app/                         # Next.js 15 App Router (/, /bureau)
│   ├── components/
│   │   ├── game/PhaserGame.tsx      # Client-only Phaser mount + HUD + terminal overlay
│   │   └── inspection/              # BulbulInspector, BureauDivisions, Department/Doc/Dictate/TF panels
│   ├── game/                        # config, events/bureauBridge, player, systems, world, scenes
│   ├── lib/                         # api.ts, bulbulCatalog.ts
│   ├── public/assets/               # Nearest-neighbor staged sprites & portraits
│   └── types/inspection.ts
├── ARCHITECTURE.md
├── PROJECT_SCOPE.md
├── design (1).md                    # Locked game design document (source of truth)
└── .env.example
```

---

## 🚀 Setup & Run

### Prerequisites
- **Node.js 20+** & **npm 10+**
- **Python 3.10+**
- A valid **Sarvam AI API key** (`SARVAM_API_KEY`)

### 1. Configure Environment
```powershell
Copy-Item .env.example .env
# Edit .env and set your real SARVAM_API_KEY (never place it in frontend/.env.local)
```

### 2. Start Backend (FastAPI)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
Health check: `http://localhost:8000/health`

### 3. Start Frontend (Next.js + Phaser 3)
```powershell
cd frontend
npm install
npm run dev
```
Open **`http://localhost:3000`** → **Enter the Bureau** (`/bureau`).

### 4. Bounded Verification
```powershell
# Backend tests (28 passed)
cd backend; .\.venv\Scripts\python.exe -m pytest tests -v --tb=short

# Frontend typecheck & production build
npm --prefix frontend run typecheck
npm --prefix frontend run build
```

---

## 🔐 Security & Reliability
- `SARVAM_API_KEY` stays strictly server-side; zero keys in `NEXT_PUBLIC_*`, SQLite, logs, or frontend bundles.
- `.env`, `*.db`, `backend/storage/audio/*`, `backend/storage/evidence/*`, and `backend/storage/documents/*` are gitignored.
- Uploads enforce extension allowlists, PDF/PNG/JPEG magic-byte signatures, 10 MB size cap, UUID filenames, and `Path.resolve()` directory containment.
- Empty Document AI extractions are explicitly marked `failed` (`empty_extraction`) and never displayed as `LIVE_VERIFIED`.
- Non-whitelisted / Provisioned-Throughput Token Factory models (`deepseekv4-pro`, `kimi-k3.1-pro`) are rejected with HTTP `400`.
- CORS restricted to configured `FRONTEND_URL` (`localhost` / `127.0.0.1`).

---

## 📚 Additional Documentation
- [PROJECT_SCOPE.md](PROJECT_SCOPE.md) — product scope and boundaries
- [ARCHITECTURE.md](ARCHITECTURE.md) — modular monolith & data-flow design
- [design (1).md](design%20(1).md) — locked Japanese pixel-art RPG design document

---

<div align="center">
  <sub>Built for the <b>Sarvam Year-End Hackathon</b> · Every Model Has a Case. Every Case Deserves an Inspection.</sub>
</div>
