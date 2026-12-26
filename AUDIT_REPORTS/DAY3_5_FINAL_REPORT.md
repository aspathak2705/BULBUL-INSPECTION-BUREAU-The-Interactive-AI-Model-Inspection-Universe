# SARVAM AI INSPECTION BUREAU — Day 3 to Day 5 Final Report

**Date:** 2026-12-26  
**Baseline HEAD:** `07be713` (`main`)

## A. Completed
- **Day 3 — Investigation Engine:**
  - Pure stdlib PCM acoustic measurements (`backend/app/services/inspection/audio_metrics.py`).
  - Voice Passport, PronounceIQ (Bulbul -> Saaras -> WER/CER + token diff), Voice Chaos Lab (7 bounded scenarios), Emotion Fade Investigation (Method A single call vs Method B sentence-by-sentence + batch Saaras + 1–5 human review persistence).
  - Additive SQLite tables: `voice_investigations`, `human_reviews`, `orchestration_runs`, `dossier_reports`, `case_events`.
- **Day 4 — Multi-Model Intelligence:**
  - Capability-aware `BureauOrchestratorService` (explicit skip of unsupported `bulbul:v4-pro` languages, zero silent fallbacks).
  - Cross-model chain (`Mayura` + `Sarvam-Translate` -> `Bulbul V4 Pro` -> `Saaras V4`) with per-stage evidence attribution.
  - Central Inspection Authority (`GET /api/v1/cases/{case_id}/dossier`) separating 5 evidence layers (Directly measured, Model-generated, Human ratings, Heuristics/warnings, Missing/limitations) with deterministic verdict rules (`bureau-verdict-v1.0.0`).
- **Day 5 — Final PDF Dossier & Frontend:**
  - Multi-page ReportLab PDF generator (`backend/app/services/inspection/pdf_report_service.py`), versioned under `backend/storage/reports/`, XML-escaped, path-traversal contained, served at `GET /api/v1/reports/{id}/download`.
  - React `CentralAuthorityPanel.tsx` mounted in `BureauWorkspace.tsx` with typed helpers in `frontend/lib/api.ts`.

## B. Real API Verification
- **Emotion Fade (`9bed237a-bea5-4209-ad7a-09d2a63e95eb`):**
  - Method A (`bulbul:v4-pro`, `en-IN`): `20261226_ce23eef2-fa93-4452-a7f9-6ddf357765e2` (`3.76s`)
  - Method B[0] (`bulbul:v4-pro`, `en-IN`): `20261226_d718fc25-8583-4dd3-bc94-37a8ae439e19`
  - Method B[1] (`bulbul:v4-pro`, `en-IN`): `20261226_ba5ec874-de83-43cb-8a76-8d2ecaa7c2d2`
  - Saaras V4 analysis (Method A): `20261226_a7ce325c-17ff-43be-853b-98ee7503e562` (`WER = 0.0`)
- **10/10 Indian Languages (`sarvam-translate:v1`):**
  - Previously verified: `hi-IN`, `ml-IN`, `od-IN`
  - Newly verified: `bn-IN` (`20261226_d5417bcc-a5b0-4977-9828-4dfb27cf2eac`), `gu-IN` (`20261226_7c71f33d-9c30-481a-90f8-f6ef5bd22cf9`), `kn-IN` (`20261226_ba4b293f-ade3-407c-b3f8-85e646428c54`), `mr-IN` (`20261226_e00932cb-7736-4fbe-baf8-e8ea61f7dc19`), `pa-IN` (`20261226_7e3a1f62-9b53-4012-a9c9-9f44aa7a6749`), `ta-IN` (`20261226_52e07484-da5f-4938-a60c-5588444ac746`), `te-IN` (`20261226_cc225d2b-3033-4f3c-a5ab-5c14da4f1057`)
- **Cross-Model Chain (`81404eec-0595-479c-b4dc-3919f685ef70`, `en-IN -> hi-IN`):**
  - `mayura_translation`: PASS (`20261226_118238d6-a305-4c85-8c5a-301157fdfb87`)
  - `sarvam_translate_formal`: PASS (`20261226_fd7f8a30-2dfe-463c-86d5-b2856ff72421`)
  - `bulbul_tts`: PASS (`20261226_eab2e31c-7d53-4022-a358-400966ddfb66`)
  - `saaras_stt`: PASS (`20261226_88c2c55c-7106-4ddd-ba64-c187cc490c51`)

## C. Central Inspection Authority PDF Dossier
- Case ID: `c02727e7-8890-45f4-bf89-e36fc56b6e9b`
- Report ID: `e5ef2f90-2f4c-4e63-8849-44c47ded95e0` (`v1`)
- Verdict: `PASS WITH WARNINGS` (`bureau-verdict-v1.0.0`)
- PDF: `backend/storage/reports/dossier_e5ef2f90-2f4c-4e63-8849-44c47ded95e0.pdf` (`3,811` bytes)

## D. Remaining Limitations
- Voice Agents (`voice_agents`) remains `BLOCKED` (config `READY_FOR_CONNECT`) pending Sarvam dashboard HTTPS tool registration + `@sarvam/voice-agents-embed` panel + live cloud tool call verification.
- `bulbul:v4-pro` remains unsupported for `ml-IN`, `od-IN`, `as-IN` (explicitly skipped by orchestrator).
- Permanent cloud deployment and demo video remain user-owned deliverables.
- Interactive browser walkthrough of the new `CentralAuthorityPanel` not executed in this sprint (build & typecheck verified).
