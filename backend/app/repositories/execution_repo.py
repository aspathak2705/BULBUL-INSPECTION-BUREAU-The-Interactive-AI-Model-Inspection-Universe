"""SQLite repository for Day 2 multi-product executions and document artifacts."""

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.database import connect_db


class ExecutionRepository:
    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path

    def save_execution(
        self,
        *,
        execution_id: str,
        inspection_id: Optional[str],
        product_key: str,
        model_id: str,
        operation: str,
        status: str,
        language_code: Optional[str],
        input_ref: Optional[str],
        input_payload: Dict[str, Any],
        output_payload: Optional[Dict[str, Any]],
        metrics: Optional[Dict[str, Any]],
        evidence_path: Optional[str],
        http_status: Optional[int],
        api_request_id: Optional[str],
        warnings: List[Any],
        duration_ms: int,
        error_code: Optional[str],
        error_message: Optional[str],
        error_details: Optional[Dict[str, Any]],
        created_at: str,
    ) -> None:
        with connect_db(self._db_path) as conn:
            conn.execute(
                """
                INSERT INTO product_executions (
                    id, inspection_id, product_key, model_id, operation, status,
                    language_code, input_ref, input_payload_json, output_payload_json,
                    metrics_json, evidence_path, http_status, api_request_id,
                    warnings_json, duration_ms, error_code, error_message,
                    error_details_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    execution_id,
                    inspection_id,
                    product_key,
                    model_id,
                    operation,
                    status,
                    language_code,
                    input_ref,
                    json.dumps(input_payload, ensure_ascii=False),
                    json.dumps(output_payload, ensure_ascii=False)
                    if output_payload is not None
                    else None,
                    json.dumps(metrics, ensure_ascii=False)
                    if metrics is not None
                    else None,
                    evidence_path,
                    http_status,
                    api_request_id,
                    json.dumps(warnings, ensure_ascii=False),
                    duration_ms,
                    error_code,
                    error_message,
                    json.dumps(error_details, ensure_ascii=False)
                    if error_details is not None
                    else None,
                    created_at,
                ),
            )
            conn.commit()

    def get_execution(self, execution_id: str) -> Optional[Dict[str, Any]]:
        with connect_db(self._db_path) as conn:
            row = conn.execute(
                "SELECT * FROM product_executions WHERE id = ?",
                (execution_id,),
            ).fetchone()
            return self._row_to_execution(row) if row is not None else None

    def list_executions(
        self,
        *,
        product_key: Optional[str] = None,
        inspection_id: Optional[str] = None,
        limit: int = 30,
    ) -> List[Dict[str, Any]]:
        clauses: List[str] = []
        params: List[Any] = []
        if product_key:
            clauses.append("product_key = ?")
            params.append(product_key)
        if inspection_id:
            clauses.append("inspection_id = ?")
            params.append(inspection_id)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(limit)
        with connect_db(self._db_path) as conn:
            rows = conn.execute(
                f"SELECT * FROM product_executions {where} ORDER BY created_at DESC LIMIT ?",
                tuple(params),
            ).fetchall()
            return [self._row_to_execution(r) for r in rows]

    def get_latest_by_product(self, product_key: str) -> Optional[Dict[str, Any]]:
        with connect_db(self._db_path) as conn:
            row = conn.execute(
                """
                SELECT * FROM product_executions
                WHERE product_key = ?
                ORDER BY created_at DESC LIMIT 1
                """,
                (product_key,),
            ).fetchone()
            return self._row_to_execution(row) if row is not None else None

    def has_succeeded_execution(self, product_key: str) -> bool:
        with connect_db(self._db_path) as conn:
            if product_key == "sarvam_vision":
                rows = conn.execute(
                    """
                    SELECT output_payload_json FROM product_executions
                    WHERE product_key = ? AND status = 'succeeded'
                    """,
                    (product_key,),
                ).fetchall()
                for row in rows:
                    if not row["output_payload_json"]:
                        continue
                    try:
                        payload = json.loads(row["output_payload_json"])
                    except json.JSONDecodeError:
                        continue
                    extracted = payload.get("extracted_text")
                    if isinstance(extracted, str) and extracted.strip():
                        return True
                return False
            row = conn.execute(
                """
                SELECT 1 FROM product_executions
                WHERE product_key = ? AND status = 'succeeded' LIMIT 1
                """,
                (product_key,),
            ).fetchone()
            return row is not None

    def has_succeeded_bulbul(self) -> bool:
        with connect_db(self._db_path) as conn:
            row = conn.execute(
                """
                SELECT 1 FROM inspections
                WHERE status = 'succeeded' LIMIT 1
                """
            ).fetchone()
            return row is not None

    def get_latest_bulbul(self) -> Optional[Dict[str, Any]]:
        with connect_db(self._db_path) as conn:
            row = conn.execute(
                """
                SELECT i.id, i.status, i.api_request_id, i.error_code, i.error_message,
                       i.created_at, m.duration_ms
                FROM inspections i
                LEFT JOIN api_metadata m ON m.inspection_id = i.id
                ORDER BY i.created_at DESC LIMIT 1
                """
            ).fetchone()
            return dict(row) if row is not None else None

    def save_document(
        self,
        *,
        document_id: str,
        inspection_id: Optional[str],
        execution_id: Optional[str],
        original_filename: str,
        storage_path: str,
        mime_type: str,
        file_size_bytes: int,
        sha256: str,
        job_id: Optional[str],
        extracted_text: Optional[str],
        extracted_phrases: List[str],
        created_at: str,
        case_id: Optional[str] = None,
        page_count: Optional[int] = None,
        block_count: Optional[int] = None,
    ) -> None:
        with connect_db(self._db_path) as conn:
            conn.execute(
                """
                INSERT INTO document_artifacts (
                    id, inspection_id, execution_id, original_filename, storage_path,
                    mime_type, file_size_bytes, sha256, job_id, extracted_text,
                    extracted_phrases_json, created_at, case_id, page_count, block_count
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    document_id,
                    inspection_id,
                    execution_id,
                    original_filename,
                    storage_path,
                    mime_type,
                    file_size_bytes,
                    sha256,
                    job_id,
                    extracted_text,
                    json.dumps(extracted_phrases, ensure_ascii=False),
                    created_at,
                    case_id,
                    page_count,
                    block_count,
                ),
            )
            conn.commit()

    def get_document(self, document_id: str) -> Optional[Dict[str, Any]]:
        with connect_db(self._db_path) as conn:
            row = conn.execute(
                "SELECT * FROM document_artifacts WHERE id = ?",
                (document_id,),
            ).fetchone()
            return self._row_to_document(row) if row is not None else None

    def list_documents(
        self, *, limit: int = 20, case_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        with connect_db(self._db_path) as conn:
            if case_id:
                rows = conn.execute(
                    "SELECT * FROM document_artifacts WHERE case_id = ? ORDER BY created_at DESC LIMIT ?",
                    (case_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM document_artifacts ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            return [self._row_to_document(r) for r in rows]

    def _row_to_execution(self, row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "inspection_id": row["inspection_id"],
            "product_key": row["product_key"],
            "model_id": row["model_id"],
            "operation": row["operation"],
            "status": row["status"],
            "language_code": row["language_code"],
            "input_ref": row["input_ref"],
            "input_payload": json.loads(row["input_payload_json"]),
            "output_payload": (
                json.loads(row["output_payload_json"])
                if row["output_payload_json"]
                else None
            ),
            "metrics": json.loads(row["metrics_json"]) if row["metrics_json"] else None,
            "evidence_path": row["evidence_path"],
            "http_status": row["http_status"],
            "api_request_id": row["api_request_id"],
            "warnings": json.loads(row["warnings_json"]),
            "duration_ms": row["duration_ms"],
            "error_code": row["error_code"],
            "error_message": row["error_message"],
            "error_details": (
                json.loads(row["error_details_json"])
                if row["error_details_json"]
                else None
            ),
            "created_at": row["created_at"],
        }

    def _row_to_document(self, row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "inspection_id": row["inspection_id"],
            "execution_id": row["execution_id"],
            "original_filename": row["original_filename"],
            "storage_path": row["storage_path"],
            "mime_type": row["mime_type"],
            "file_size_bytes": row["file_size_bytes"],
            "sha256": row["sha256"],
            "job_id": row["job_id"],
            "extracted_text": row["extracted_text"],
            "extracted_phrases": json.loads(row["extracted_phrases_json"]),
            "case_id": row["case_id"] if "case_id" in row.keys() else None,
            "page_count": row["page_count"] if "page_count" in row.keys() else None,
            "block_count": row["block_count"] if "block_count" in row.keys() else None,
            "created_at": row["created_at"],
        }
