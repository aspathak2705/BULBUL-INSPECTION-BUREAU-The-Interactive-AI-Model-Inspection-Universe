# ARCHITECTURE — SARVAM AI INSPECTION BUREAU

## Style
Modular monolith: Next.js + Phaser 3 frontend communicating over HTTP JSON with a FastAPI + SQLite backend.

```text
Browser (Next.js 15 + Phaser 3)
  │
  │  HTTP JSON (no Sarvam secrets in browser)
  ▼
FastAPI Backend (backend/app/)
  ├── api/routes.py               # HTTP transport & status routes
  ├── services/inspection_service.py  # Orchestration & safe artifact storage
  ├── integrations/sarvam/client.py   # Official sarvamai==0.1.54a1 SDK adapter
  ├── repositories/inspection_repo.py # SQLite persistence
  ├── models/bulbul_catalog.py        # Verified languages & starter speakers
  ├── schemas/inspection.py           # Pydantic v2 contracts
  └── core/{config,database}.py       # Env settings & SQLite schema init
  │
  ├── SQLite (backend/bureau.db)
  └── Local Storage (backend/storage/audio/<inspection_id>.<ext>)
  │
  ▼
Sarvam AI API (bulbul:v4-pro via sarvamai==0.1.54a1)
```

## Separation of Responsibilities
- **Phaser 3** owns rendering, input, scenes, depth sorting, and pixel-art viewport (`pixelArt: true`, `antialias: false`, `roundPixels: true`).
- **Next.js** owns routing, boot screen, and Day 1 verification UI (`BulbulInspector`).
- **FastAPI** owns authoritative API calls, validation (<= 500 chars, verified speaker/language pairs), error mapping, and evidence persistence.

## Data Model (SQLite)
- `inspections`: `id`, `model`, `status`, `text`, `target_language_code`, `speaker`, `generation_settings_json`, `api_request_id`, `error_code`, `error_message`, `created_at`.
- `audio_artifacts`: `id`, `inspection_id`, `storage_path`, `mime_type`, `file_size_bytes`, `created_at`.
- `api_metadata`: `id`, `inspection_id`, `http_status`, `api_request_id`, `warnings_json`, `response_metadata_json`, `duration_ms`, `error_details_json`, `created_at`.

## Sarvam Integration Contract
- Adapter: `backend/app/integrations/sarvam/client.py` using `sarvamai==0.1.54a1`.
- Method: `client.text_to_speech.convert(text=..., language_code=..., speaker=..., model="bulbul:v4-pro", speech_sample_rate=..., output_audio_codec=...)`.
- Timeout: bounded at 90s (`SARVAM_REQUEST_TIMEOUT_SECONDS`).
- Status mapping:
  - Missing key → `blocked` (`credentials_missing`)
  - HTTP 403 → `blocked` (`auth_failed`)
  - HTTP 422 → `blocked` (`pro_access_restricted`)
  - HTTP 400 → `failed` (`invalid_parameters`)
  - HTTP 429/503/504 → `failed` (`rate_limited`/`service_unavailable`/`gateway_timeout`)
  - Missing/invalid base64 audio → `failed` (`missing_audio_response`/`invalid_audio_response`)

## Security Boundaries
- `SARVAM_API_KEY` lives only in backend `.env` / environment; never exposed to `NEXT_PUBLIC_*`, SQLite, or logs.
- Audio filenames use server-generated UUIDs validated with `Path.resolve()` inside `backend/storage/audio/`.
- `BUREAU_DATABASE_URL` isolates SQLite config from any unrelated system `DATABASE_URL`.
