<div align="center">

<img src="assests/title_emblem.png" alt="Sarvam AI Inspection Bureau Emblem" width="132" />

# SARVAM AI INSPECTION BUREAU

> **Every Model Has a Case. Every Case Deserves an Inspection.**

*An interactive, Japanese-inspired 2D pixel-art RPG and evidence-backed multi-product AI inspection platform built for the Sarvam Year-End Hackathon (Beta Testers track).*

<p>
  <img src="https://img.shields.io/badge/Next.js-15.5.31-1e1610?style=for-the-badge&logo=nextdotjs&logoColor=c99a4b" alt="Next.js 15" />
  <img src="https://img.shields.io/badge/Phaser-3.87-1e1610?style=for-the-badge&logo=phaser&logoColor=c99a4b" alt="Phaser 3" />
  <img src="https://img.shields.io/badge/FastAPI-0.115-1e1610?style=for-the-badge&logo=fastapi&logoColor=6d8c5d" alt="FastAPI" />
  <img src="https://img.shields.io/badge/SQLite-Evidence_Ledger-1e1610?style=for-the-badge&logo=sqlite&logoColor=f3ead8" alt="SQLite" />
  <img src="https://img.shields.io/badge/Sarvam_SDK-0.1.54a1-c99a4b?style=for-the-badge&labelColor=1e1610" alt="Sarvam SDK" />
  <img src="https://img.shields.io/badge/Products_Local_Verified-10%2F10-6d8c5d?style=for-the-badge&labelColor=1e1610" alt="10/10 Local Verified" />
  <img src="https://img.shields.io/badge/Backend_Tests-46%2F46_Passing-6d8c5d?style=for-the-badge&labelColor=1e1610" alt="46/46 Passing" />
</p>

<img src="assests/title_background.png" alt="Sarvam AI Inspection Bureau — Japanese-inspired Research Institution" width="100%" />

**Live Frontend (Vercel):** [bulbul-inspection-bureau-the-intera.vercel.app](https://bulbul-inspection-bureau-the-intera.vercel.app/)  
**Live Backend (Render Free · Demo Mode):** [bulbul-inspection-bureau-the-interactive.onrender.com/health](https://bulbul-inspection-bureau-the-interactive.onrender.com/health)  
**Demo Tour Video:** [Watch on YouTube](https://youtu.be/jumMTky_cqk) *(1280×720 · 30 fps · H.264 · silent · 2m 36s)*

</div>

---

## Problem Statement

Evaluating AI models — especially Indian-language speech, translation, document parsing, and reasoning models — usually happens through scattered notebooks or opaque dashboards that mix real API outputs with unverified guesses. Teams lose request IDs, confuse requested generation parameters with measured outputs, skip human listening reviews, and struggle to produce traceable verdicts.

## Solution & Product Overview

**SARVAM AI INSPECTION BUREAU** turns model evaluation into a calm, navigable, top-down pixel-art inspection bureau. You play as the **Chief AI Inspector**, walk through connected wooden-and-shoji departments, speak with nine specialized coordinators via RPG-style typewriter dialogues, register investigation cases, execute **genuine Sarvam AI API calls**, persist machine-readable evidence, and generate versioned **ReportLab PDF dossiers** at the **Central Inspection Authority**.

**Why it is useful beyond a demo:**
- Every evaluation is tied to a unique **Case ID**, **Inspection ID**, or **Execution ID** with API request IDs, HTTP status, latency, and warnings.
- **No fabricated outputs or mocked successes:** Product Registry statuses are computed directly from persisted SQLite execution rows.
- **Strict evidence separation:** Directly measured metrics (`WER`, `CER`, duration, sample rate, byte size, page/block counts), model-generated assessments (`sarvam-105b`, `sarvam-prism`, Token Factory), human listener ratings (`1–5`), deterministic warnings, and missing-evidence limitations are kept separate.
- **Backend-only secrets:** `SARVAM_API_KEY`, Supabase credentials, encryption keys, and Voice Agent bearer tokens never enter browser bundles.

---

## Game Experience & Controls

Built on a crisp nearest-neighbor **`66 × 36` tilemap (`2112 × 1152 px`)** rendered with Phaser 3 (`pixelArt: true`, `antialias: false`, `roundPixels: true`, `zoom: 1.8`), bottom-centered depth sorting, foot-only Arcade Physics collision, smooth rounded camera follow, lantern flicker (respecting `prefers-reduced-motion`), an outdoor **Sakura Courtyard** entrance, and a typed `BureauEventBridge` connecting Phaser to React 19.

### Controls
- **Move:** `WASD` or `Arrow Keys` (normalized diagonal movement)
- **Run:** Hold `Shift`
- **Interact / Advance Dialogue:** `E` or `Enter`
- **Close Dialogue / Terminal:** `Esc` (restores exact player position and unlocks movement)
- **Mobile:** On-screen touch D-pad and `E · Interact` button under `900px` viewport width
- *Reactive World:* Floor beacons in front of department terminals update live (`green` completed · `crimson` failed · `brass` blocked · `teal` in progress) from real SQLite case verdicts.

### Departments & Coordinators (9 NPCs)

| Division | Room / Wing | Coordinator | Responsibility |
| :--- | :--- | :--- | :--- |
| **Reception & Atrium** | South-Center · Stone & Warm Wood | **Hana Kobayashi** | Arrival hall, Bureau orientation, room directory |
| **Bulbul Breaker** | North-West · Light Wood | **Dr. Mei Takahashi** | Edge-case & stress TTS (`bulbul:v4-pro`) |
| **EmotionOS** | North-Center · Tatami | **Aiko Watanabe** | Emotion-intent TTS inspection & Emotion Fade (`bulbul:v4-pro`) |
| **Prosody Studio** | North-East · Dark Walnut | **Kenji Sato** | Pace, pitch & loudness TTS inspection (`bulbul:v4-pro`) |
| **Document Intelligence** | East · Cream Tile | **Renji Mori** | PDF/PNG/JPEG parsing (`sarvam-vision-v1`) |
| **Dictate Division** | South-East · Light Wood | **Haruto Fujimoto** | Clean dictation vs Saaras V4 (`POST /v2/dictate`) |
| **Token Factory Lab** | Far-East · Dark Walnut | **Dr. Akira Nakamura** | Open-weight benchmarks vs `sarvam-105b` |
| **Content Studio** | Far-East South · Framed Tatami | **Mayura Tanaka** | Multilingual audio dubbing (`POST /dubbing/jobs`) |
| **Central Operations** | South-East Lower · Dark Walnut | **Director Takeshi Ono** | Case dossier aggregation, verdicts, Emotion Fade, cross-model chains, PDF export |

**Right Rail (Hero Card + Collapsible Drawers):**
0. **HERO SHOWCASE CARD** — Above-the-fold active case verdict + `Download PDF` + `Open Dossier`, or 1-click **`Run Live Quick Demo (Real APIs)`** when DB is empty
1. **FLAGSHIP DIVISION** — Bulbul V4 Pro TTS, real PCM `<canvas>` waveform visualizer, and inline audio playback (`BulbulInspector`)
2. **MULTI-PRODUCT INSPECTION ENGINE** — Compact Product Registry cards, Saaras V4 with LCS word-level diff, Mayura & Sarvam-Translate (10 Indic languages), Central Authority (105B / Prism), Research Library (Vision)
3. **CENTRAL INSPECTION AUTHORITY** — Case dossier, verdicts, Emotion Fade, Translation → Bulbul → Saaras chain, versioned PDF dossiers (`CentralAuthorityPanel`)
4. **VOICE AGENT** — Official `@sarvam/voice-agents-embed@1.0.0` launcher (memory-only temporary session key) + 8 bearer-auth-protected read-only tool endpoints (`VoiceAgentPanel`)
5. **SARVAM BETA FEEDBACK** — 1-click **`Run Live Beta Stress Probe`** across 5 real models + copyable Markdown report for the Sarvam team (`BetaFeedbackCard`)

---

## Sarvam AI Product Integrations (10 Implemented + 1 Ready for Cloud Connect)

All 10 implemented products call real Sarvam endpoints via **`sarvamai==0.1.54a1`**, persist outputs/metadata in SQLite and artifact storage, and render results in the Bureau UI.

> **Important Status Distinction:**
> - **Local SQLite DB (`backend/bureau.db`):** All **10/10** implemented products have real persisted `succeeded` API executions.
> - **Live Render Free DB (ephemeral):** Currently empty (`[]` cases), so `/api/v1/catalog/products` on Render honestly reports `live_verified: false` (`IMPLEMENTED`) until cases are run or an encrypted backup is restored.

| # | Product | Model / Endpoint | Role & Bureau Location | Input → Output | Evidence Persisted | Local DB Status |
| :---: | :--- | :--- | :--- | :--- | :--- | :---: |
| 1 | **Bulbul V4 Pro** | `bulbul:v4-pro` (`POST /text-to-speech`) | Flagship TTS in Bulbul Breaker, EmotionOS, Prosody Studio, Flagship Terminal | Text, language, speaker, pace/pitch/loudness → WAV/MP3 audio | `inspections`, `audio_artifacts`, `api_metadata`, WAV file | `LIVE_VERIFIED` (9 succeeded; 3 expected `invalid_parameters` for `as-IN`/`ml-IN`/`od-IN`) |
| 2 | **Saaras V4** | `saaras:v4` (`POST /speech-to-text`) | Independent ASR inspection in Saaras Division & chains | Saved Bulbul audio, mode → Transcript | `product_executions`, WER/CER metrics, JSON evidence | `LIVE_VERIFIED` (5 succeeded) |
| 3 | **Mayura** | `mayura:v1` (`POST /translate`) | Conversational & code-mixed translation in Translation Division | Source text, lang pair, mode → Translated text | `product_executions`, JSON evidence | `LIVE_VERIFIED` (2 succeeded) |
| 4 | **Sarvam-Translate** | `sarvam-translate:v1` (`POST /translate`) | Formal translation baseline side-by-side vs Mayura | Source text, lang pair → Formal translation | `product_executions`, JSON evidence (10 Indian languages verified) | `LIVE_VERIFIED` (11 succeeded) |
| 5 | **Sarvam 105B** | `sarvam-105b` (`POST /v2/chat/completions`) | Evidence analysis in Central Authority & Token Factory baseline | Persisted inspection evidence → Structured summary/findings | `product_executions`, linked evidence IDs | `LIVE_VERIFIED` (4 succeeded) |
| 6 | **Sarvam Prism** | `sarvam-prism` (`POST /v2/systemone`) | Structured verdict classification in Central Authority | Inspection evidence → `PASS`/`WARNING`/`FAILURE`/`INCONCLUSIVE` + probabilities | `product_executions` (disclaimer attached) | `LIVE_VERIFIED` (1 succeeded) |
| 7 | **Sarvam Vision** | `sarvam-vision-v1` (`POST /doc-ai/v1/job/parse`) | Document AI parsing in Document Intelligence & Research Library | PDF/PNG/JPEG (≤10 MB) → Pages, blocks, text, extracted phrases | `document_artifacts`, `product_executions`, stored doc | `LIVE_VERIFIED` (2 succeeded) |
| 8 | **Sarvam Dictate** | `dictate-v1-2026-11-11` (`POST /v2/dictate`) | Clean dictation vs Saaras V4 in Dictate Division | Bulbul WAV or uploaded clip → Clean text + Saaras agreement | `product_executions`, JSON evidence | `LIVE_VERIFIED` (1 succeeded) |
| 9 | **Token Factory** | `qwen38-27b`, `gemma4`, `glm5.3-flash`, `deepseekv4.1-flash-1017` (`POST /v2/chat/completions`) | Deterministic head-to-head duels & 3-prompt suite vs `sarvam-105b` | Controlled prompt + model ID → Output, latency, `WIN`/`LOSS`/`DRAW`/`INCONCLUSIVE` | `product_executions`, benchmark comparison | `LIVE_VERIFIED` (1 succeeded) |
| 10 | **Content Studio (Dubbing)** | `dubbing-api` (`POST /dubbing/jobs`) | Multilingual evidence dubbing in Content Studio | Saved Bulbul WAV + target langs → Dubbed WAV export | `dubbing_jobs`, `product_executions`, exported WAV | `LIVE_VERIFIED` (1 succeeded, 1 failed) |
| 11 | **Voice Agents (Samvaad)** | `samvaad-voice-agent` (`@sarvam/voice-agents-embed@1.0.0` + 8 read-only tool routes) | Browser voice widget launcher (memory-only key) + 8 read-only Bureau query tools | Bearer-auth GET queries → Real SQLite JSON records | Tool endpoints verified `401` on missing/bad token; SDK integrated | `READY_FOR_CONNECT` |

> **Language Coverage Note:**
> - **Translation (`mayura:v1` / `sarvam-translate:v1`):** All 10 Indian languages verified in local SQLite (`bn-IN`, `gu-IN`, `hi-IN`, `kn-IN`, `ml-IN`, `mr-IN`, `od-IN`, `pa-IN`, `ta-IN`, `te-IN`).
> - **Bulbul V4 Pro (`bulbul:v4-pro`):** Verified speakers for `en-IN`, `hi-IN`, `bn-IN`, `gu-IN`, `kn-IN`, `mr-IN`, `pa-IN`, `ta-IN`, `te-IN`. Live API confirmed `as-IN`, `ml-IN`, and `od-IN` return `invalid_parameters` on `bulbul:v4-pro`.

---

## Multi-Product Workflows, Central Authority & PDF Dossier

- **Case Management:** Create and select investigation cases bound to `bulbul:v4-pro` (`POST /api/v1/cases`, persisted in SQLite & `localStorage`).
- **Voice Investigation Engine:** Voice Passport (`GET /api/v1/voice/passport/{id}`), PronounceIQ, Voice Chaos Lab, and **Emotion Fade Investigation** (Method A vs Method B + optional Saaras V4 analysis + human listener review `1–5`).
- **Cross-Model Orchestration:** `POST /api/v1/workflows/translation-speech-chain` runs **Mayura / Sarvam-Translate → Bulbul V4 Pro → Saaras V4** end-to-end and logs every stage to `orchestration_runs`.
- **Central Inspection Authority:** Aggregates case-linked evidence into 5 explicit layers:
  1. Directly measured evidence
  2. Model-generated assessments (not ground truth)
  3. Human assessments
  4. Heuristics & warnings
  5. Missing evidence & limitations
- **Deterministic Verdict Rule (`bureau-verdict-v1.0.0`):** Produces `INCONCLUSIVE`, `FAILURE`, `NEEDS REVIEW` (`WER > 0.35`), `PASS WITH WARNINGS`, or `PASS` — never forces a `PASS` without complete evidence.
- **Versioned PDF Dossiers:** Generated with **ReportLab**, stored under `backend/storage/reports/dossier_<uuid>.pdf` (UUID-named, path-traversal protected, HTML-escaped). Local sample dossier `dossier_e5ef2f90-2f4c-4e63-8849-44c47ded95e0.pdf` verified (`3811` bytes, valid `%PDF-1.4` header & `%%EOF`).

---

## Architecture & Storage

```mermaid
flowchart LR
  subgraph Client["Vercel · Next.js 15 + Phaser 3"]
    P["Phaser 3 BureauScene<br/>(66×36 Tilemap · 9 Coordinators)"]
    B["Typed BureauEventBridge"]
    UI["Terminals, Divisions &<br/>Central Authority (React 19)"]
    P <--> B <--> UI
  end

  subgraph Server["Render Free · FastAPI (Demo Mode)"]
    R["61 OpenAPI Routes<br/>(Day 1 · Day 2 · Stage 3 · Phases B–F)"]
    S["Services & Deterministic Evaluators"]
    A["Sarvam SDK Adapters<br/>(sarvamai==0.1.54a1)"]
    DB[("SQLite<br/>(ephemeral on Render Free)")]
    ST["ArtifactStorage<br/>(local or Supabase private bucket)"]
    R --> S --> A
    S --> DB
    S --> ST
  end

  UI -- "HTTPS JSON (CORS restricted)" --> R
  A -- "api-subscription-key" --> API["Sarvam AI Cloud API"]
```

- **Frontend:** Next.js `15.5.31`, React `19`, TypeScript, Phaser `3.87`, deployed on Vercel.
- **Backend:** FastAPI, Pydantic v2, Python `3.11.11` (pinned for Render builds), Uvicorn (single worker for SQLite safety), ReportLab, `cryptography` (Fernet), deployed on Render Free (`DEPLOYMENT_MODE=demo`).
- **Database:** SQLite (`backend/bureau.db` locally; **ephemeral filesystem on Render Free** — NOT durable across restarts/redeploys).
- **Artifact Storage:** Pluggable `ArtifactStorage` (`local` in dev, `supabase` private bucket `bureau-artifacts` in demo/prod) supporting `audio/`, `documents/`, `dubbing/`, `evidence/`, `reports/`, and encrypted `backups/`.
- **Encrypted Backup/Restore:** `backend/scripts/demo_db_backup.py` (`backup`, `list`, `restore <backup-id> --confirm`) encrypts SQLite snapshots with Fernet (`DEMO_BACKUP_ENCRYPTION_KEY`) and verifies SHA-256 + `PRAGMA integrity_check` + `PRAGMA foreign_key_check`.

---

## Security Design

- Zero secrets in `frontend/` source or compiled `.next/static/*.js` bundles (verified by regex scan).
- `SARVAM_API_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `DEMO_BACKUP_ENCRYPTION_KEY`, and `BUREAU_VOICE_AGENT_TOOL_TOKEN` live strictly server-side.
- Voice Agent tool endpoints are read-only, use constant-time `hmac.compare_digest`, fail closed (`503`) if unconfigured, and return `401` on missing/invalid bearer token.
- CORS restricted to configured `FRONTEND_URL` (no wildcard `*`). `main.py` strips whitespace and supports comma-separated origins.
- Uploads validate extension allowlist, magic bytes (PDF/PNG/JPEG), 10 MB cap (50 MB dubbing export cap), UUID filenames, and `Path.resolve()` containment.
- All SQLite queries are parameterized; foreign keys enforced (`PRAGMA foreign_key_check` clean).

---

## Environment Variable Names (No Values)

| Variable | Side | Purpose |
| :--- | :--- | :--- |
| `SARVAM_API_KEY` | Backend | Sarvam AI API authentication |
| `SARVAM_API_BASE_URL` | Backend | Default `https://api.sarvam.ai` |
| `SARVAM_BULBUL_MODEL` | Backend | Default `bulbul:v4-pro` |
| `SARVAM_REQUEST_TIMEOUT_SECONDS` | Backend | Default `90.0` |
| `ENVIRONMENT` | Backend | `development` or `production` |
| `DEPLOYMENT_MODE` | Backend | `local`, `demo`, or `production` |
| `BUREAU_DATABASE_URL` | Backend | SQLite URL (default `sqlite:///./bureau.db`) |
| `STORAGE_PATH` | Backend | Local storage path (default `./storage`) |
| `FRONTEND_URL` | Backend | Allowed CORS origin(s), e.g. `https://bulbul-inspection-bureau-the-intera.vercel.app` (no trailing slash; comma-separated supported) |
| `ARTIFACT_STORAGE_BACKEND` | Backend | `local` or `supabase` |
| `SUPABASE_URL` | Backend | HTTPS Supabase project URL |
| `SUPABASE_SERVICE_ROLE_KEY` | Backend | Private Storage service-role key |
| `SUPABASE_STORAGE_BUCKET` | Backend | Default `bureau-artifacts` |
| `DEMO_BACKUP_ENCRYPTION_KEY` | Backend | Fernet key for encrypted SQLite backups |
| `SARVAM_VOICE_AGENT_ORG_ID` | Backend | Samvaad Org ID |
| `SARVAM_VOICE_AGENT_WORKSPACE_ID` | Backend | Samvaad Workspace ID |
| `SARVAM_VOICE_AGENT_APP_ID` | Backend | Samvaad App ID |
| `BUREAU_VOICE_AGENT_TOOL_TOKEN` | Backend | Bearer token for the 8 read-only Voice Agent tools |
| `NEXT_PUBLIC_API_BASE_URL` | Frontend | Public FastAPI base URL (no secrets) |

---

## Demo Video

- **[Watch the Complete Tour on YouTube](https://youtu.be/jumMTky_cqk)** — Silent Playwright walkthrough (`1280×720`, `30 fps`, H.264, `2m 36.8s`) recorded against the live local FastAPI + Next.js production build.
- Shows Title Screen (`/`), `WASD` movement, **Reception & Atrium**, **Main Corridor**, **Document Intelligence**, **Dictate Division** (**Haruto Fujimoto** dialogue + `[E] Dictate Console` prompt), right-rail **Flagship Division** (`OK · DB Ready`, `Verified (Pro Active)`), all 5 **Multi-Product Inspection Engine** tabs, **Central Inspection Authority**, and **Bureau Voice Inspector** (`VoiceAgentPanel` expanded with 8 read-only tools).

---

## Local Setup & Verification

### Prerequisites
- **Node.js 20+** and **npm 10+**
- **Python 3.11** (backend supports `3.10+`; Render is pinned to `3.11.11`)
- A valid **Sarvam AI API key** (`SARVAM_API_KEY`) for live API inspections

### 1. Clone & Configure Environment

**Windows (PowerShell):**
```powershell
git clone https://github.com/aspathak2705/BULBUL-INSPECTION-BUREAU-The-Interactive-AI-Model-Inspection-Universe.git
cd BULBUL-INSPECTION-BUREAU-The-Interactive-AI-Model-Inspection-Universe
Copy-Item .env.example .env
# Edit .env and set SARVAM_API_KEY (never put secrets in frontend/.env.local)
```

**macOS / Linux:**
```bash
git clone https://github.com/aspathak2705/BULBUL-INSPECTION-BUREAU-The-Interactive-AI-Model-Inspection-Universe.git
cd BULBUL-INSPECTION-BUREAU-The-Interactive-AI-Model-Inspection-Universe
cp .env.example .env
# Edit .env and set SARVAM_API_KEY (never put secrets in frontend/.env.local)
```

For local frontend → backend requests, create `frontend/.env.local`:
```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

### 2. Start Backend (FastAPI)

**Windows (PowerShell):**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**macOS / Linux:**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Verify readiness: open `http://localhost:8000/health` (expect `{"status":"ok","database_ready":true,"storage_ready":true}`).

### 3. Start Frontend (Next.js 15 + Phaser 3)
Open a second terminal at the repo root:
```bash
cd frontend
npm install
npm run dev
```
Open **`http://localhost:3000`** → click **Enter Bureau** (`/bureau`).

### 4. Bounded Verification Commands
```bash
# Backend test suite (46 passed)
cd backend && python -m pytest tests -q --tb=short

# Frontend TypeScript check
npm --prefix frontend run typecheck

# Frontend production build
npm --prefix frontend run build
```

---

## Latest Verification Results (Final Release Gate)

- **Backend tests:** `46 passed, 2 warnings` (`pytest tests -q`).
- **Frontend typecheck:** `tsc --noEmit` exit `0`.
- **Local SQLite (`backend/bureau.db`):** `PRAGMA integrity_check = ok`, `foreign_key_check = []`; `2` cases, `12` inspections (`9` succeeded, `3` expected invalid-language failures), `9` audio artifacts, `29` product executions, `2` documents, `1` dubbing job, `1` dossier PDF, `1` orchestration run, `1` voice investigation.
- **Live Render Backend:** `/health` `200`, `/ready` `200` (`deployment_mode: demo`, `ephemeral_database: true`, `storage_backend: supabase`, `storage_configured: true`, `sarvam_key_configured: true`), `/api/v1/voice-agent/status` `200` (`READY_FOR_CONNECT`, 0 missing env vars), `61` OpenAPI routes, Voice Agent tool auth returns `401` on missing/invalid bearer token.
- **Live Vercel + Playwright (Edge/Chromium):** `/` loads `200` with `0` overflow across `1280×800`, `1440×900`, `1920×1080`, `390×844`; settings modal opens/closes via `Esc`; `/bureau` renders `1` crisp `<canvas>`, HUD unclipped (`hudBottom: 784 <= 800`), `WASD`/`Arrows` move player (`624,704 → 624,604 → 570,604 → 631,604`), `E` opens Hana Kobayashi dialogue, movement locked while open, `Esc` closes cleanly; Central Authority case selector width `326px` (fixed).
- **Security Scan:** `0` secret references in `frontend/` source; `0` secret hits in freshly built `frontend/.next/static/*.js` (`21` files scanned).

---

## Live Deployment

- **Frontend (Vercel):** [https://bulbul-inspection-bureau-the-intera.vercel.app/](https://bulbul-inspection-bureau-the-intera.vercel.app/)
- **Backend API (Render):** [https://bulbul-inspection-bureau-the-interactive.onrender.com/health](https://bulbul-inspection-bureau-the-interactive.onrender.com/health)
- **Demo Tour Video:** [https://youtu.be/jumMTky_cqk](https://youtu.be/jumMTky_cqk)

---

## Hands-On Sarvam Beta Feedback (Track: Beta Testers)

Real engineering observations collected while building and testing against live Sarvam APIs:

| Product | Finding | Bureau Handling |
| :--- | :--- | :--- |
| **Bulbul V4 Pro** (`bulbul:v4-pro`) | `as-IN`, `ml-IN`, and `od-IN` return HTTP `400 (invalid_parameters)` | Explicitly excluded from selectable TTS pairs |
| **Sarvam Dictate** (`/v2/dictate`) | Live API returns `dictate-v1-2026-11-11` vs fallback catalog label `dictate-v2` | Persists exact returned runtime model ID |
| **Voice Agents (Samvaad)** | `sarvamai==0.1.54a1` excludes Voice Agents; `@sarvam/voice-agents-embed@1.0.0` takes a browser `apiKey` instead of a short-lived signed session token | Memory-only temporary key input; zero secrets bundled |
| **Sarvam Vision** (`sarvam-vision-v1`) | Empty extraction payloads can return HTTP `200` | Marked `failed (empty_extraction)` — never fake success |
| **Translation** | All 10 Indic languages verified (`bn`, `gu`, `hi`, `kn`, `ml`, `mr`, `od`, `pa`, `ta`, `te`) | Full side-by-side Mayura vs Sarvam-Translate comparison |
| **Observed Latencies** | `saaras:v4` ~210 ms · `sarvam-105b` ~235 ms · `sarvam-translate` ~567 ms · `mayura:v1` ~642 ms · `dictate` ~1.26 s · `vision` ~2.57 s · `qwen38-27b` ~3.11 s | Recorded per execution in `product_executions` |

---

## Hackathon Track Alignment & Demo Walkthrough

**Track:** Beta Testers / Build with Sarvam  
**Core Demo Flow (3–4 min):**
1. Open the Title Screen (`/`) → click **Enter the Bureau**.
2. Walk with `WASD`/`Arrows` to Reception Desk → press `E` → meet **Hana Kobayashi**.
3. Walk north to **Bulbul Breaker**, **EmotionOS**, or **Prosody Studio** → register/select a case → run a real `bulbul:v4-pro` inspection → play WAV inline.
4. Open **Multi-Product Inspection Engine** → show **Product Registry**, run **Saaras V4** (`WER/CER`), compare **Mayura vs Sarvam-Translate**, and inspect **Document AI / Dictate / Token Factory / Content Studio**.
5. Open **Central Inspection Authority** → show 5-layer evidence separation, deterministic verdict (`bureau-verdict-v1.0.0`), **Emotion Fade**, **Translate → Bulbul → Saaras** chain, and download the versioned PDF dossier.

---

## Preserved Documentation
- [ARCHITECTURE.md](ARCHITECTURE.md) — modular monolith & data-flow design
- [design (1).md](design%20(1).md) — locked Japanese pixel-art RPG design document

<div align="center">
  <sub>Built for the <b>Sarvam Year-End Hackathon</b> · Every Model Has a Case. Every Case Deserves an Inspection.</sub>
</div>
