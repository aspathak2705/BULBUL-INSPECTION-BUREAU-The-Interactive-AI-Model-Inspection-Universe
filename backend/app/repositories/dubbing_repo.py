"""SQLite repository for Phase D Content Studio dubbing jobs."""

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.database import connect_db


class DubbingRepository:
    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path

    def create_record(
        self,
        *,
        record_id: str,
        job_id: Optional[str],
        case_id: Optional[str],
        inspection_id: Optional[str],
        execution_id: Optional[str],
        source_audio_id: Optional[str],
        source_filename: str,
        source_storage_path: str,
        source_duration_seconds: Optional[float],
        source_language_code: str,
        target_language_codes: List[str],
        export_options: List[str],
        voice_cloning: bool,
        editor_flow: bool,
        register: Optional[str],
        pace_preset: Optional[str],
        status: str,
        current_step: Optional[str],
        current_step_label: Optional[str],
        progress: int,
        exports: List[Dict[str, Any]],
        downloaded_exports: List[Dict[str, Any]],
        api_request_id: Optional[str],
        error_code: Optional[str],
        error_message: Optional[str],
        duration_ms: int,
        created_at: str,
        updated_at: str,
    ) -> None:
        with connect_db(self._db_path) as conn:
            conn.execute(
                """
                INSERT INTO dubbing_jobs (
                    id, job_id, case_id, inspection_id, execution_id, source_audio_id,
                    source_filename, source_storage_path, source_duration_seconds,
                    source_language_code, target_language_codes_json, export_options_json,
                    voice_cloning, editor_flow, register, pace_preset,
                    status, current_step, current_step_label, progress,
                    exports_json, downloaded_exports_json, api_request_id,
                    error_code, error_message, duration_ms, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record_id,
                    job_id,
                    case_id,
                    inspection_id,
                    execution_id,
                    source_audio_id,
                    source_filename,
                    source_storage_path,
                    source_duration_seconds,
                    source_language_code,
                    json.dumps(target_language_codes, ensure_ascii=False),
                    json.dumps(export_options, ensure_ascii=False),
                    1 if voice_cloning else 0,
                    1 if editor_flow else 0,
                    register,
                    pace_preset,
                    status,
                    current_step,
                    current_step_label,
                    int(progress),
                    json.dumps(exports, ensure_ascii=False),
                    json.dumps(downloaded_exports, ensure_ascii=False),
                    api_request_id,
                    error_code,
                    error_message,
                    int(duration_ms),
                    created_at,
                    updated_at,
                ),
            )
            conn.commit()

    def update_status(
        self,
        record_id: str,
        *,
        status: str,
        current_step: Optional[str],
        current_step_label: Optional[str],
        progress: int,
        exports: List[Dict[str, Any]],
        downloaded_exports: List[Dict[str, Any]],
        error_code: Optional[str],
        error_message: Optional[str],
        updated_at: str,
    ) -> None:
        with connect_db(self._db_path) as conn:
            conn.execute(
                """
                UPDATE dubbing_jobs
                SET status = ?,
                    current_step = ?,
                    current_step_label = ?,
                    progress = ?,
                    exports_json = ?,
                    downloaded_exports_json = ?,
                    error_code = ?,
                    error_message = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    status,
                    current_step,
                    current_step_label,
                    int(progress),
                    json.dumps(exports, ensure_ascii=False),
                    json.dumps(downloaded_exports, ensure_ascii=False),
                    error_code,
                    error_message,
                    updated_at,
                    record_id,
                ),
            )
            conn.commit()

    def get_by_id(self, record_id: str) -> Optional[Dict[str, Any]]:
        with connect_db(self._db_path) as conn:
            row = conn.execute(
                "SELECT * FROM dubbing_jobs WHERE id = ?",
                (record_id,),
            ).fetchone()
            return self._row_to_dict(row) if row is not None else None

    def list_jobs(
        self, *, case_id: Optional[str] = None, limit: int = 25
    ) -> List[Dict[str, Any]]:
        with connect_db(self._db_path) as conn:
            if case_id:
                rows = conn.execute(
                    "SELECT * FROM dubbing_jobs WHERE case_id = ? ORDER BY created_at DESC LIMIT ?",
                    (case_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM dubbing_jobs ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            return [self._row_to_dict(r) for r in rows]

    def _row_to_dict(self, row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "job_id": row["job_id"],
            "case_id": row["case_id"],
            "inspection_id": row["inspection_id"],
            "execution_id": row["execution_id"],
            "source_audio_id": row["source_audio_id"],
            "source_filename": row["source_filename"],
            "source_storage_path": row["source_storage_path"],
            "source_duration_seconds": row["source_duration_seconds"],
            "source_language_code": row["source_language_code"],
            "target_language_codes": json.loads(row["target_language_codes_json"]),
            "export_options": json.loads(row["export_options_json"]),
            "voice_cloning": bool(row["voice_cloning"]),
            "editor_flow": bool(row["editor_flow"]),
            "register": row["register"],
            "pace_preset": row["pace_preset"],
            "status": row["status"],
            "current_step": row["current_step"],
            "current_step_label": row["current_step_label"],
            "progress": int(row["progress"] or 0),
            "exports": json.loads(row["exports_json"]),
            "downloaded_exports": json.loads(row["downloaded_exports_json"]),
            "api_request_id": row["api_request_id"],
            "error_code": row["error_code"],
            "error_message": row["error_message"],
            "duration_ms": int(row["duration_ms"] or 0),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }
