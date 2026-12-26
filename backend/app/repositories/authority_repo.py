"""SQLite repository for Day 3–5 investigations, reviews, orchestrations, dossiers, and events."""

from pathlib import Path
from typing import Any, Dict, List, Optional
import json
import sqlite3

from app.core.database import connect_db


class AuthorityRepository:
    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path

    # ---- Case Events (append-only timeline) ----
    def log_event(
        self,
        *,
        event_id: str,
        case_id: str,
        event_type: str,
        summary: str,
        created_at: str,
        department_id: Optional[str] = None,
        reference_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        with connect_db(self._db_path) as conn:
            conn.execute(
                """
                INSERT INTO case_events (
                    id, case_id, event_type, department_id, summary,
                    reference_id, metadata_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event_id,
                    case_id,
                    event_type,
                    department_id,
                    summary,
                    reference_id,
                    json.dumps(metadata or {}, ensure_ascii=False),
                    created_at,
                ),
            )
            conn.commit()

    def list_events(self, case_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        with connect_db(self._db_path) as conn:
            rows = conn.execute(
                "SELECT * FROM case_events WHERE case_id = ? ORDER BY created_at DESC LIMIT ?",
                (case_id, limit),
            ).fetchall()
            return [
                {
                    "id": r["id"],
                    "case_id": r["case_id"],
                    "event_type": r["event_type"],
                    "department_id": r["department_id"],
                    "summary": r["summary"],
                    "reference_id": r["reference_id"],
                    "metadata": json.loads(r["metadata_json"]),
                    "created_at": r["created_at"],
                }
                for r in rows
            ]

    # ---- Voice Investigations ----
    def save_investigation(
        self,
        *,
        investigation_id: str,
        case_id: Optional[str],
        investigation_type: str,
        department_id: str,
        status: str,
        source_text: str,
        language_code: str,
        speaker: str,
        model_id: str,
        settings_payload: Dict[str, Any],
        results_payload: Dict[str, Any],
        saaras_analysis: Optional[Dict[str, Any]],
        acoustic_metrics: Optional[Dict[str, Any]],
        conclusion: Optional[str],
        created_at: str,
        updated_at: str,
    ) -> None:
        with connect_db(self._db_path) as conn:
            conn.execute(
                """
                INSERT INTO voice_investigations (
                    id, case_id, investigation_type, department_id, status,
                    source_text, language_code, speaker, model_id,
                    settings_json, results_json, saaras_analysis_json,
                    acoustic_metrics_json, conclusion, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    investigation_id,
                    case_id,
                    investigation_type,
                    department_id,
                    status,
                    source_text,
                    language_code,
                    speaker,
                    model_id,
                    json.dumps(settings_payload, ensure_ascii=False),
                    json.dumps(results_payload, ensure_ascii=False),
                    json.dumps(saaras_analysis, ensure_ascii=False)
                    if saaras_analysis is not None
                    else None,
                    json.dumps(acoustic_metrics, ensure_ascii=False)
                    if acoustic_metrics is not None
                    else None,
                    conclusion,
                    created_at,
                    updated_at,
                ),
            )
            conn.commit()

    def update_investigation_analysis(
        self,
        investigation_id: str,
        *,
        saaras_analysis: Optional[Dict[str, Any]],
        conclusion: Optional[str],
        updated_at: str,
    ) -> None:
        with connect_db(self._db_path) as conn:
            conn.execute(
                """
                UPDATE voice_investigations
                SET saaras_analysis_json = ?, conclusion = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    json.dumps(saaras_analysis, ensure_ascii=False)
                    if saaras_analysis is not None
                    else None,
                    conclusion,
                    updated_at,
                    investigation_id,
                ),
            )
            conn.commit()

    def get_investigation(self, investigation_id: str) -> Optional[Dict[str, Any]]:
        with connect_db(self._db_path) as conn:
            row = conn.execute(
                "SELECT * FROM voice_investigations WHERE id = ?",
                (investigation_id,),
            ).fetchone()
            return self._row_to_investigation(row) if row else None

    def list_investigations(
        self,
        *,
        case_id: Optional[str] = None,
        investigation_type: Optional[str] = None,
        limit: int = 30,
    ) -> List[Dict[str, Any]]:
        clauses: List[str] = []
        params: List[Any] = []
        if case_id:
            clauses.append("case_id = ?")
            params.append(case_id)
        if investigation_type:
            clauses.append("investigation_type = ?")
            params.append(investigation_type)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(limit)
        with connect_db(self._db_path) as conn:
            rows = conn.execute(
                f"SELECT * FROM voice_investigations {where} ORDER BY created_at DESC LIMIT ?",
                tuple(params),
            ).fetchall()
            return [self._row_to_investigation(r) for r in rows]

    def _row_to_investigation(self, row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "case_id": row["case_id"],
            "investigation_type": row["investigation_type"],
            "department_id": row["department_id"],
            "status": row["status"],
            "source_text": row["source_text"],
            "language_code": row["language_code"],
            "speaker": row["speaker"],
            "model_id": row["model_id"],
            "settings": json.loads(row["settings_json"]),
            "results": json.loads(row["results_json"]),
            "saaras_analysis": (
                json.loads(row["saaras_analysis_json"])
                if row["saaras_analysis_json"]
                else None
            ),
            "acoustic_metrics": (
                json.loads(row["acoustic_metrics_json"])
                if row["acoustic_metrics_json"]
                else None
            ),
            "conclusion": row["conclusion"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    # ---- Human Reviews ----
    def save_human_review(
        self,
        *,
        review_id: str,
        investigation_id: str,
        case_id: Optional[str],
        method_reviewed: str,
        emotional_consistency: Optional[int],
        naturalness: Optional[int],
        continuity: Optional[int],
        delivery_change: Optional[int],
        preference: Optional[str],
        notes: Optional[str],
        created_at: str,
    ) -> None:
        with connect_db(self._db_path) as conn:
            conn.execute(
                """
                INSERT INTO human_reviews (
                    id, investigation_id, case_id, method_reviewed,
                    emotional_consistency, naturalness, continuity,
                    delivery_change, preference, notes, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    review_id,
                    investigation_id,
                    case_id,
                    method_reviewed,
                    emotional_consistency,
                    naturalness,
                    continuity,
                    delivery_change,
                    preference,
                    notes,
                    created_at,
                ),
            )
            conn.commit()

    def list_reviews(
        self,
        *,
        investigation_id: Optional[str] = None,
        case_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        clauses: List[str] = []
        params: List[Any] = []
        if investigation_id:
            clauses.append("investigation_id = ?")
            params.append(investigation_id)
        if case_id:
            clauses.append("case_id = ?")
            params.append(case_id)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with connect_db(self._db_path) as conn:
            rows = conn.execute(
                f"SELECT * FROM human_reviews {where} ORDER BY created_at DESC",
                tuple(params),
            ).fetchall()
            return [dict(r) for r in rows]

    # ---- Orchestration Runs ----
    def save_orchestration(
        self,
        *,
        orchestration_id: str,
        case_id: Optional[str],
        objective: str,
        required_capabilities: List[str],
        plan: Dict[str, Any],
        stage_results: List[Dict[str, Any]],
        status: str,
        created_at: str,
        updated_at: str,
    ) -> None:
        with connect_db(self._db_path) as conn:
            conn.execute(
                """
                INSERT INTO orchestration_runs (
                    id, case_id, objective, required_capabilities_json,
                    plan_json, stage_results_json, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    orchestration_id,
                    case_id,
                    objective,
                    json.dumps(required_capabilities, ensure_ascii=False),
                    json.dumps(plan, ensure_ascii=False),
                    json.dumps(stage_results, ensure_ascii=False),
                    status,
                    created_at,
                    updated_at,
                ),
            )
            conn.commit()

    def get_orchestration(self, orchestration_id: str) -> Optional[Dict[str, Any]]:
        with connect_db(self._db_path) as conn:
            row = conn.execute(
                "SELECT * FROM orchestration_runs WHERE id = ?",
                (orchestration_id,),
            ).fetchone()
            return self._row_to_orch(row) if row else None

    def list_orchestrations(
        self, *, case_id: Optional[str] = None, limit: int = 20
    ) -> List[Dict[str, Any]]:
        with connect_db(self._db_path) as conn:
            if case_id:
                rows = conn.execute(
                    "SELECT * FROM orchestration_runs WHERE case_id = ? ORDER BY created_at DESC LIMIT ?",
                    (case_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM orchestration_runs ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            return [self._row_to_orch(r) for r in rows]

    def _row_to_orch(self, row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "case_id": row["case_id"],
            "objective": row["objective"],
            "required_capabilities": json.loads(row["required_capabilities_json"]),
            "plan": json.loads(row["plan_json"]),
            "stage_results": json.loads(row["stage_results_json"]),
            "status": row["status"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    # ---- Dossier Reports (versioned, never overwritten) ----
    def next_dossier_version(self, case_id: str) -> int:
        with connect_db(self._db_path) as conn:
            row = conn.execute(
                "SELECT COALESCE(MAX(version), 0) FROM dossier_reports WHERE case_id = ?",
                (case_id,),
            ).fetchone()
            return int(row[0]) + 1

    def save_dossier_report(
        self,
        *,
        report_id: str,
        case_id: str,
        version: int,
        verdict: str,
        rule_version: str,
        rationale: str,
        dossier: Dict[str, Any],
        pdf_filename: Optional[str],
        pdf_size_bytes: Optional[int],
        created_at: str,
    ) -> None:
        with connect_db(self._db_path) as conn:
            conn.execute(
                """
                INSERT INTO dossier_reports (
                    id, case_id, version, verdict, rule_version, rationale,
                    dossier_json, pdf_filename, pdf_size_bytes, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    report_id,
                    case_id,
                    version,
                    verdict,
                    rule_version,
                    rationale,
                    json.dumps(dossier, ensure_ascii=False),
                    pdf_filename,
                    pdf_size_bytes,
                    created_at,
                ),
            )
            conn.commit()

    def get_dossier_report(self, report_id: str) -> Optional[Dict[str, Any]]:
        with connect_db(self._db_path) as conn:
            row = conn.execute(
                "SELECT * FROM dossier_reports WHERE id = ?",
                (report_id,),
            ).fetchone()
            return self._row_to_report(row) if row else None

    def list_dossier_reports(
        self, *, case_id: Optional[str] = None, limit: int = 25
    ) -> List[Dict[str, Any]]:
        with connect_db(self._db_path) as conn:
            if case_id:
                rows = conn.execute(
                    "SELECT * FROM dossier_reports WHERE case_id = ? ORDER BY version DESC LIMIT ?",
                    (case_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM dossier_reports ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            return [self._row_to_report(r) for r in rows]

    def _row_to_report(self, row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "case_id": row["case_id"],
            "version": row["version"],
            "verdict": row["verdict"],
            "rule_version": row["rule_version"],
            "rationale": row["rationale"],
            "dossier": json.loads(row["dossier_json"]),
            "pdf_filename": row["pdf_filename"],
            "pdf_size_bytes": row["pdf_size_bytes"],
            "created_at": row["created_at"],
        }
