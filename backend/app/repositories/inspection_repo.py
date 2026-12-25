"""SQLite repository for inspection records, audio artifacts, and API metadata."""

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.database import connect_db


class InspectionRepository:
    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path

    def save_inspection(
        self,
        *,
        inspection_id: str,
        model: str,
        status: str,
        text: str,
        target_language_code: str,
        speaker: str,
        generation_settings: Dict[str, Any],
        api_request_id: Optional[str],
        error_code: Optional[str],
        error_message: Optional[str],
        created_at: str,
        metadata_id: str,
        http_status: Optional[int],
        warnings: List[Any],
        response_metadata: Dict[str, Any],
        duration_ms: int,
        error_details: Optional[Dict[str, Any]],
        artifact: Optional[Dict[str, Any]] = None,
        case_id: Optional[str] = None,
        department_id: Optional[str] = None,
        evaluation: Optional[Dict[str, Any]] = None,
    ) -> None:
        with connect_db(self._db_path) as conn:
            conn.execute(
                """
                INSERT INTO inspections (
                    id, model, status, text, target_language_code, speaker,
                    generation_settings_json, api_request_id, error_code,
                    error_message, created_at, case_id, department_id, evaluation_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    inspection_id,
                    model,
                    status,
                    text,
                    target_language_code,
                    speaker,
                    json.dumps(generation_settings),
                    api_request_id,
                    error_code,
                    error_message,
                    created_at,
                    case_id,
                    department_id,
                    json.dumps(evaluation, ensure_ascii=False)
                    if evaluation is not None
                    else None,
                ),
            )
            conn.execute(
                """
                INSERT INTO api_metadata (
                    id, inspection_id, http_status, api_request_id,
                    warnings_json, response_metadata_json, duration_ms,
                    error_details_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    metadata_id,
                    inspection_id,
                    http_status,
                    api_request_id,
                    json.dumps(warnings),
                    json.dumps(response_metadata),
                    duration_ms,
                    json.dumps(error_details) if error_details is not None else None,
                    created_at,
                ),
            )
            if artifact is not None:
                conn.execute(
                    """
                    INSERT INTO audio_artifacts (
                        id, inspection_id, storage_path, mime_type,
                        file_size_bytes, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        artifact["id"],
                        inspection_id,
                        artifact["storage_path"],
                        artifact["mime_type"],
                        artifact["file_size_bytes"],
                        created_at,
                    ),
                )
            conn.commit()

    def get_inspection(self, inspection_id: str) -> Optional[Dict[str, Any]]:
        with connect_db(self._db_path) as conn:
            row = conn.execute(
                "SELECT * FROM inspections WHERE id = ?", (inspection_id,)
            ).fetchone()
            if row is None:
                return None
            return self._hydrate(conn, row)

    def list_inspections(self, limit: int = 20) -> List[Dict[str, Any]]:
        with connect_db(self._db_path) as conn:
            rows = conn.execute(
                "SELECT * FROM inspections ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [self._hydrate(conn, row) for row in rows]

    def list_by_case(self, case_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        with connect_db(self._db_path) as conn:
            rows = conn.execute(
                "SELECT * FROM inspections WHERE case_id = ? ORDER BY created_at DESC LIMIT ?",
                (case_id, limit),
            ).fetchall()
            return [self._hydrate(conn, row) for row in rows]

    def get_audio_artifact(self, inspection_id: str) -> Optional[Dict[str, Any]]:
        with connect_db(self._db_path) as conn:
            row = conn.execute(
                "SELECT * FROM audio_artifacts WHERE inspection_id = ? LIMIT 1",
                (inspection_id,),
            ).fetchone()
            return dict(row) if row is not None else None

    def get_latest_by_model(self, model: str) -> Optional[Dict[str, Any]]:
        with connect_db(self._db_path) as conn:
            row = conn.execute(
                """
                SELECT i.status, i.error_code, i.error_message, i.api_request_id,
                       i.created_at, m.http_status
                FROM inspections i
                LEFT JOIN api_metadata m ON m.inspection_id = i.id
                WHERE i.model = ?
                ORDER BY i.created_at DESC
                LIMIT 1
                """,
                (model,),
            ).fetchone()
            return dict(row) if row is not None else None

    def _hydrate(self, conn: sqlite3.Connection, row: sqlite3.Row) -> Dict[str, Any]:
        inspection_id = row["id"]
        art_row = conn.execute(
            "SELECT * FROM audio_artifacts WHERE inspection_id = ? LIMIT 1",
            (inspection_id,),
        ).fetchone()
        meta_row = conn.execute(
            "SELECT * FROM api_metadata WHERE inspection_id = ? LIMIT 1",
            (inspection_id,),
        ).fetchone()

        return {
            "id": row["id"],
            "model": row["model"],
            "status": row["status"],
            "text": row["text"],
            "target_language_code": row["target_language_code"],
            "speaker": row["speaker"],
            "generation_settings": json.loads(row["generation_settings_json"]),
            "api_request_id": row["api_request_id"],
            "error_code": row["error_code"],
            "error_message": row["error_message"],
            "created_at": row["created_at"],
            "case_id": row["case_id"] if "case_id" in row.keys() else None,
            "department_id": row["department_id"] if "department_id" in row.keys() else None,
            "evaluation": (
                json.loads(row["evaluation_json"])
                if "evaluation_json" in row.keys() and row["evaluation_json"]
                else None
            ),
            "audio_artifact": dict(art_row) if art_row is not None else None,
            "api_metadata": (
                {
                    "http_status": meta_row["http_status"],
                    "api_request_id": meta_row["api_request_id"],
                    "warnings": json.loads(meta_row["warnings_json"]),
                    "response_metadata": json.loads(meta_row["response_metadata_json"]),
                    "duration_ms": meta_row["duration_ms"],
                    "error_details": (
                        json.loads(meta_row["error_details_json"])
                        if meta_row["error_details_json"]
                        else None
                    ),
                    "created_at": meta_row["created_at"],
                }
                if meta_row is not None
                else None
            ),
        }
