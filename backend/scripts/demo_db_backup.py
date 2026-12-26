"""Operator-controlled encrypted SQLite backup & restore utility for Render Free demo mode.

Commands:
  python backend/scripts/demo_db_backup.py backup
  python backend/scripts/demo_db_backup.py list
  python backend/scripts/demo_db_backup.py restore <backup-id> --confirm

Requires:
  DEMO_BACKUP_ENCRYPTION_KEY (Fernet key generated via Fernet.generate_key()).
  Uses configured ArtifactStorage (`local` in dev, `supabase` private `backups/` in demo).
Never prints encryption keys or database contents.
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List
import argparse
import hashlib
import json
import sqlite3
import sys
import tempfile
import uuid

from cryptography.fernet import Fernet, InvalidToken

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings
from app.storage.artifact_storage import ArtifactStorage, build_artifact_storage


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _get_fernet(key: str) -> Fernet:
    raw = (key or "").strip()
    if not raw:
        raise ValueError("DEMO_BACKUP_ENCRYPTION_KEY is required for backup encryption/decryption.")
    return Fernet(raw.encode("utf-8"))


def _verify_sqlite(db_path: Path) -> Dict[str, Any]:
    with sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True) as conn:
        ic = conn.execute("PRAGMA integrity_check").fetchall()
        fk = conn.execute("PRAGMA foreign_key_check").fetchall()
        if ic != [("ok",)]:
            raise ValueError(f"SQLite integrity check failed: {ic}")
        if fk:
            raise ValueError(f"SQLite foreign_key_check violations: {len(fk)}")
        tables = [
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            ).fetchall()
        ]
        return {"integrity": "ok", "fk_violations": 0, "tables": tables}


def create_backup(
    *,
    db_path: Path,
    storage: ArtifactStorage,
    encryption_key: str,
    app_version: str = "0.2.0",
) -> Dict[str, Any]:
    if not db_path.is_file():
        raise FileNotFoundError("Active SQLite database file does not exist.")
    fernet = _get_fernet(encryption_key)
    backup_id = f"bureau-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}"

    with tempfile.TemporaryDirectory() as td:
        snap = Path(td) / "snapshot.db"
        src = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
        dst = sqlite3.connect(snap)
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()

        checks = _verify_sqlite(snap)
        plain_bytes = snap.read_bytes()

    plain_sha = _sha256(plain_bytes)
    encrypted = fernet.encrypt(plain_bytes)
    enc_sha = _sha256(encrypted)

    data_key = f"backups/{backup_id}.db.enc"
    manifest_key = f"backups/{backup_id}.manifest.json"

    storage.upload(data_key, encrypted, "application/octet-stream", upsert=False)
    verify_enc = storage.download(data_key)
    if _sha256(verify_enc) != enc_sha:
        raise ValueError("Post-upload encrypted backup checksum mismatch.")

    manifest: Dict[str, Any] = {
        "backup_id": backup_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "app_version": app_version,
        "storage_provider": storage.provider_name,
        "data_key": data_key,
        "plain_size_bytes": len(plain_bytes),
        "encrypted_size_bytes": len(encrypted),
        "plain_sha256": plain_sha,
        "encrypted_sha256": enc_sha,
        "table_count": len(checks["tables"]),
        "integrity": checks["integrity"],
        "fk_violations": checks["fk_violations"],
    }
    storage.upload(
        manifest_key,
        json.dumps(manifest, indent=2).encode("utf-8"),
        "application/json",
        upsert=False,
    )
    return manifest


def list_backups(*, storage: ArtifactStorage) -> List[Dict[str, Any]]:
    keys = storage.list_prefix("backups")
    out: List[Dict[str, Any]] = []
    for k in sorted(keys, reverse=True):
        if k.endswith(".manifest.json"):
            try:
                out.append(json.loads(storage.download(k).decode("utf-8")))
            except Exception:
                continue
    return out


def restore_backup(
    *,
    backup_id: str,
    target_db_path: Path,
    storage: ArtifactStorage,
    encryption_key: str,
    confirm: bool = False,
) -> Dict[str, Any]:
    if not confirm:
        raise PermissionError("Explicit --confirm flag required before overwriting active database.")
    fernet = _get_fernet(encryption_key)
    manifest_key = f"backups/{backup_id}.manifest.json"
    manifest = json.loads(storage.download(manifest_key).decode("utf-8"))
    data_key = manifest["data_key"]
    enc_bytes = storage.download(data_key)

    if _sha256(enc_bytes) != manifest["encrypted_sha256"]:
        raise ValueError("Encrypted backup SHA-256 mismatch — aborting restore.")
    try:
        plain_bytes = fernet.decrypt(enc_bytes)
    except InvalidToken as exc:
        raise ValueError("Decryption failed — invalid DEMO_BACKUP_ENCRYPTION_KEY or corrupted backup.") from exc
    if _sha256(plain_bytes) != manifest["plain_sha256"]:
        raise ValueError("Decrypted SQLite SHA-256 mismatch — aborting restore.")

    with tempfile.TemporaryDirectory() as td:
        candidate = Path(td) / "restore_candidate.db"
        candidate.write_bytes(plain_bytes)
        checks = _verify_sqlite(candidate)

        # Preserve current DB with safety snapshot before replacing
        safety_path = None
        if target_db_path.is_file():
            safety_path = target_db_path.with_suffix(
                f".pre-restore-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.bak"
            )
            src = sqlite3.connect(f"file:{target_db_path.as_posix()}?mode=ro", uri=True)
            dst = sqlite3.connect(safety_path)
            try:
                src.backup(dst)
            finally:
                dst.close()
                src.close()

        target_db_path.parent.mkdir(parents=True, exist_ok=True)
        target_db_path.write_bytes(plain_bytes)

    post_checks = _verify_sqlite(target_db_path)
    return {
        "restored_backup_id": backup_id,
        "restored_at": datetime.now(timezone.utc).isoformat(),
        "safety_snapshot_created": safety_path is not None,
        "integrity": post_checks["integrity"],
        "fk_violations": post_checks["fk_violations"],
        "table_count": len(checks["tables"]),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Encrypted SQLite demo backup/restore CLI.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("backup", help="Create and upload an encrypted SQLite snapshot.")
    sub.add_parser("list", help="List available encrypted backups.")
    p_res = sub.add_parser("restore", help="Restore an encrypted backup by ID.")
    p_res.add_argument("backup_id", help="Backup identifier from `list`.")
    p_res.add_argument("--confirm", action="store_true", help="Required explicit operator confirmation.")

    args = parser.parse_args()
    settings = get_settings()
    storage = build_artifact_storage(settings)

    if args.cmd == "backup":
        res = create_backup(
            db_path=settings.sqlite_path,
            storage=storage,
            encryption_key=settings.demo_backup_encryption_key,
        )
        print(json.dumps(res, indent=2))
    elif args.cmd == "list":
        print(json.dumps(list_backups(storage=storage), indent=2))
    elif args.cmd == "restore":
        res = restore_backup(
            backup_id=args.backup_id,
            target_db_path=settings.sqlite_path,
            storage=storage,
            encryption_key=settings.demo_backup_encryption_key,
            confirm=args.confirm,
        )
        print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
