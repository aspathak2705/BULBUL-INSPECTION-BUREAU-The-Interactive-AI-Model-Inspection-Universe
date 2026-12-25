# PROJECT SCOPE — SARVAM AI INSPECTION BUREAU

> Every Model Has a Case. Every Case Deserves an Inspection.

## Product Positioning
A playable 2D Japanese-inspired pixel-art adventure game and evidence-backed AI model inspection platform built for the Sarvam Year-End Hackathon.

- **Platform:** SARVAM AI INSPECTION BUREAU (modular inspection institution).
- **Flagship Day 1–5 Division:** Bulbul V4 Pro (`bulbul:v4-pro`) text-to-speech inspection.
- **Future Divisions (Planned, Not Implemented):** Speech Recognition (Saaras), Translation (Mayura), Language Intelligence.

## In Scope — Day 1 (Implemented)
- Repository foundation, `.gitignore`, `.env.example`, `README.md`, `PROJECT_SCOPE.md`, `ARCHITECTURE.md`.
- Next.js 15 + TypeScript App Router landing (`/`) and verification workspace (`/bureau`).
- Phaser 3 client-only engine mount with pixel-art nearest-neighbor scaling and `BootVerifyScene`.
- FastAPI backend modular monolith with `GET /health`, `GET /api/v1/integrations/sarvam/bulbul/status`, `POST /api/v1/inspections/bulbul/generate`, `GET /api/v1/inspections`, `GET /api/v1/inspections/{id}`, `GET /api/v1/inspections/{id}/audio`.
- Official `sarvamai==0.1.54a1` SDK production adapter for `bulbul:v4-pro`.
- SQLite evidence persistence (`inspections`, `audio_artifacts`, `api_metadata`) and local WAV/MP3 storage under `backend/storage/audio/`.

## Planned — Day 2+ (Not Yet Implemented)
- Full title screen, opening narrative, Chief AI Inspector protagonist, controls tutorial.
- Connected Japanese-inspired Bureau tilemap, living NPC staff, department heads.
- Voice department workflows: Bulbul Breaker, EmotionOS, Voice Passport, Prosody Studio, PronounceIQ, Voice Chaos Lab.
- Evidence inventory UI and Central Inspection Authority final dossier.

## Explicitly Out of Scope
- Microservices, Redis, Kubernetes, vector databases.
- Combat, enemies, coins, multiplayer, 3D rendering.
- Fake/mocked production API responses or silent Flash fallback labeled as Pro.
