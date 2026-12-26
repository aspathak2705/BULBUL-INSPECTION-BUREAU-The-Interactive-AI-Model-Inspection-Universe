# HACKATHON DEMO DEPLOYMENT GUIDE (Render Free + Vercel Free + Supabase Storage)

> **Honest notice:** Render Free has **NO persistent disk**. SQLite on Render Free is **ephemeral** — it may reset on restart/redeploy. All artifacts and **encrypted SQLite backups** are stored in your **private Supabase Storage bucket (`bureau-artifacts`)**.

```text
Users → Vercel Free (Next.js 15 + Phaser 3)
          ↓ HTTPS API
       Render Free (FastAPI, 1 worker, DEPLOYMENT_MODE=demo)
          ├─ SQLite (ephemeral local file: ./bureau.db)
          └─ Supabase Storage (private bucket: bureau-artifacts)
               ├─ audio/   documents/   dubbing/   evidence/   reports/
               └─ backups/ (Fernet-encrypted SQLite snapshots + manifests)
```

## 1. Supabase Setup (Private Bucket)
1. Create project → **Storage → New bucket**:
   - Name: **`bureau-artifacts`**
   - Public: **OFF (Private)**
2. Copy `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` (**backend only** — never in Vercel).

## 2. Generate Backup Encryption Key
```powershell
backend/.venv/Scripts/python.exe -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```
Save safely as `DEMO_BACKUP_ENCRYPTION_KEY` in Render & local `.env` (never commit!).

## 3. Render Free Backend Settings (`render.yaml` ready)
- **Plan:** `Free` (**no persistent disk**)
- **Root Directory:** `backend`
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1`
- **Health Check:** `/health` (plus `GET /ready` showing `deployment_mode: "demo"`, `ephemeral_database: true`)
- **Env Vars:** `ENVIRONMENT=production`, `DEPLOYMENT_MODE=demo`, `BUREAU_DATABASE_URL=sqlite:///./bureau.db`, `ARTIFACT_STORAGE_BACKEND=supabase`, `SUPABASE_STORAGE_BUCKET=bureau-artifacts`, `SARVAM_API_KEY`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `DEMO_BACKUP_ENCRYPTION_KEY`, `FRONTEND_URL`

## 4. Vercel Free Frontend Settings
- **Root Directory:** `frontend` · **Framework:** `Next.js`
- **Env Var:** `NEXT_PUBLIC_API_BASE_URL=https://<your-render-service>.onrender.com`

## 5. Encrypted Backup & Restore Commands (Operator-Only)
```powershell
# Create & upload encrypted SQLite backup + manifest (verified via round-trip SHA-256)
backend/.venv/Scripts/python.exe backend/scripts/demo_db_backup.py backup

# List available encrypted backups
backend/.venv/Scripts/python.exe backend/scripts/demo_db_backup.py list

# Restore (requires explicit --confirm; auto-creates .pre-restore-*.bak safety snapshot first)
backend/.venv/Scripts/python.exe backend/scripts/demo_db_backup.py restore <backup-id> --confirm
```
**When to back up:** before deploy, before major demo, after successful demo, before schema changes.

## 6. Upgrade Path to Durable Production
Switch Render plan from `free` → `starter`, attach a `1 GB` persistent disk at `/data`, set `DEPLOYMENT_MODE=production` and `BUREAU_DATABASE_URL=sqlite:////data/bureau.db`.
