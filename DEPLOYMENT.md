# SARVAM AI INSPECTION BUREAU — Production Deployment Guide

Architecture: **Vercel (Next.js 15 + Phaser 3)** → **Render (FastAPI, 1 worker, Persistent Disk `/data`)** → **SQLite (`/data/bureau.db`)** + **Supabase Storage (private bucket `bureau-artifacts`)**.

---

## 1. Prerequisites
- GitHub repo pushed with latest `main`.
- **Sarvam AI API key** (`SARVAM_API_KEY`).
- **Supabase project** (for **Storage only** — do NOT migrate SQLite to Postgres).
- **Render account** (Starter plan or higher with **1 GB Persistent Disk**).
- **Vercel account**.

## 2. Supabase Private Storage Setup
1. Create a new Supabase project.
2. Go to **Storage → Create Bucket**:
   - Name: **`bureau-artifacts`**
   - Public bucket: **OFF (Private)**
3. Recommended folder layout (created automatically on upload):
   `audio/`, `documents/`, `dubbing/`, `evidence/`, `reports/`.
4. Copy from **Project Settings → API**:
   - `SUPABASE_URL` (`https://<project>.supabase.co`)
   - `SUPABASE_SERVICE_ROLE_KEY` (**backend Render secret ONLY — never put in Vercel or `NEXT_PUBLIC_`**).

## 3. Render Backend Setup
1. Deploy from GitHub using included [`render.yaml`](render.yaml) (or manually set):
   - **Root Directory:** `backend`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1`
   - **Health Check Path:** `/health`
   - **Persistent Disk:** Name `bureau-data`, Mount Path **`/data`**, Size **`1 GB`**
2. Set secret env vars in Render dashboard:
   - `SARVAM_API_KEY`
   - `SUPABASE_URL`
   - `SUPABASE_SERVICE_ROLE_KEY`
   - `FRONTEND_URL` (update right after Step 4 with exact `https://<app>.vercel.app`)
   - `BUREAU_VOICE_AGENT_TOOL_TOKEN` (optional)
3. Verify:
   - `GET https://<render-url>/health` → `{"status":"ok",...}`
   - `GET https://<render-url>/ready` → `{"status":"ready","database_ready":true,"storage_configured":true,...}`

## 4. Vercel Frontend Setup
1. Import repo in Vercel:
   - **Root Directory:** `frontend`
   - **Framework:** `Next.js`
   - **Env Var:** `NEXT_PUBLIC_API_BASE_URL=https://<render-url>` (NO secrets!)
2. Deploy, then copy the exact `https://<app>.vercel.app` URL into Render's `FRONTEND_URL` and redeploy Render so CORS matches.

## 5. Migrate Existing Local Artifacts to Supabase (Operator-Triggered)
Run from repo root with `SUPABASE_URL` & `SUPABASE_SERVICE_ROLE_KEY` exported:
```powershell
# 1. Safe dry-run (inventory + SHA-256 only, zero uploads)
backend/.venv/Scripts/python.exe backend/scripts/migrate_artifacts_to_supabase.py --dry-run

# 2. Execute idempotent upload + post-upload checksum verification
backend/.venv/Scripts/python.exe backend/scripts/migrate_artifacts_to_supabase.py --execute
```
Local originals are **never deleted**. Inspect `AUDIT_REPORTS/DEPLOYMENT/artifact_migration_manifest.json` after running.

## 6. SQLite Backup & Restore
```bash
# Consistent online backup (safe while app runs)
python -c "import sqlite3; s=sqlite3.connect('file:/data/bureau.db?mode=ro',uri=True); d=sqlite3.connect('/data/backups/bureau.db'); s.backup(d); s.close(); d.close()"
```
Restore: stop Render service → replace `/data/bureau.db` → run `PRAGMA integrity_check` → restart service → check `/ready`.

## 7. Rollback Procedure
- **Frontend:** Instant rollback to previous deployment in Vercel dashboard.
- **Backend:** Redeploy previous Git commit in Render dashboard (all SQLite migrations are additive; `/data/bureau.db` remains intact).
- **Storage:** Keep `ARTIFACT_STORAGE_BACKEND=local` fallback available until Supabase live migration manifest shows `failed: 0`.

## 8. Cost Estimate (Verify Current Provider Pricing)
- Vercel Hobby: `$0/mo` (demo/hackathon scale).
- Render Starter web service + 1 GB disk: approx. `$7–$8/mo`.
- Supabase Free tier: `$0/mo` (up to 1 GB storage).

## 9. Known Limitations
- SQLite is single-writer: keep Render `--workers 1` (single instance).
- Live Supabase uploads/downloads require operator credentials (`SUPABASE_URL` + `SUPABASE_SERVICE_ROLE_KEY`).
- `voice_agents` remains `BLOCKED` pending Sarvam dashboard HTTPS tool registration.
