"""Idempotent operator CLI to migrate local Bureau artifacts to Supabase Storage.

Never deletes local originals. Computes SHA-256 checksums, skips already-verified
remote objects, and writes a manifest JSON report.

Usage (from repo root):
  backend/.venv/Scripts/python.exe backend/scripts/migrate_artifacts_to_supabase.py --dry-run
  backend/.venv/Scripts/python.exe backend/scripts/migrate_artifacts_to_supabase.py --execute
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List
import argparse
import hashlib
import json
import mimetypes
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings
from app.storage.artifact_storage import ALLOWED_PREFIXES, SupabaseArtifactStorage


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run_migration(*, execute: bool, manifest_path: Path) -> Dict[str, Any]:
    settings = get_settings()
    storage_root = settings.storage_root.resolve()
    items: List[Dict[str, Any]] = []
    counts = {"total": 0, "skipped_existing": 0, "uploaded_verified": 0, "failed": 0, "dry_run": 0}

    remote: SupabaseArtifactStorage | None = None
    if execute:
        remote = SupabaseArtifactStorage(
            supabase_url=settings.supabase_url,
            service_role_key=settings.supabase_service_role_key,
            bucket=settings.supabase_storage_bucket,
        )

    for prefix in ALLOWED_PREFIXES:
        folder = storage_root / prefix
        if not folder.is_dir():
            continue
        for f in sorted(folder.iterdir()):
            if not f.is_file() or f.name == ".gitkeep":
                continue
            counts["total"] += 1
            key = f"{prefix}/{f.name}"
            data = f.read_bytes()
            local_hash = sha256_bytes(data)
            mime = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
            entry: Dict[str, Any] = {
                "object_key": key,
                "size_bytes": len(data),
                "sha256": local_hash,
                "content_type": mime,
            }
            if not execute or remote is None:
                entry["status"] = "dry_run"
                counts["dry_run"] += 1
                items.append(entry)
                continue

            try:
                if remote.exists(key):
                    remote_hash = sha256_bytes(remote.download(key))
                    if remote_hash == local_hash:
                        entry["status"] = "skipped_existing_verified"
                        counts["skipped_existing"] += 1
                    else:
                        entry["status"] = "checksum_mismatch_skipped"
                        entry["remote_sha256"] = remote_hash
                        counts["failed"] += 1
                else:
                    remote.upload(key, data, mime, upsert=False)
                    verify_hash = sha256_bytes(remote.download(key))
                    if verify_hash == local_hash:
                        entry["status"] = "uploaded_verified"
                        counts["uploaded_verified"] += 1
                    else:
                        entry["status"] = "post_upload_checksum_mismatch"
                        entry["remote_sha256"] = verify_hash
                        counts["failed"] += 1
            except Exception as exc:
                entry["status"] = "failed"
                entry["error"] = type(exc).__name__
                counts["failed"] += 1
            items.append(entry)

    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "mode": "execute" if execute else "dry_run",
        "bucket": settings.supabase_storage_bucket,
        "counts": counts,
        "items": items,
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Migrate local Bureau artifacts to Supabase Storage.")
    parser.add_argument("--execute", action="store_true", help="Actually upload to Supabase (default: dry-run).")
    parser.add_argument("--dry-run", action="store_true", help="Inventory and hash only without uploading.")
    parser.add_argument(
        "--manifest",
        default="AUDIT_REPORTS/DEPLOYMENT/artifact_migration_manifest.json",
        help="Output JSON manifest path.",
    )
    args = parser.parse_args()
    do_exec = bool(args.execute and not args.dry_run)
    res = run_migration(execute=do_exec, manifest_path=Path(args.manifest))
    print(json.dumps(res["counts"], indent=2))


if __name__ == "__main__":
    main()
