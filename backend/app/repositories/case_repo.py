"""SQLite repository for Stage 3 investigation cases."""

import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.database import connect_db


class CaseRepository:
    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path

    def create_case(
        self,
        *,
        case_id: str,
        title: str,
        description: Optional[str],
        model: str,
        status: str,
        created_at: str,
    ) -> None:
        with connect_db(self._db_path) as conn:
            conn.execute(
                """
                INSERT INTO cases (id, title, description, model, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (case_id, title, description, model, status, created_at, created_at),
            )
            conn.commit()

    def get_case(self, case_id: str) -> Optional[Dict[str, Any]]:
        with connect_db(self._db_path) as conn:
            row = conn.execute(
                "SELECT * FROM cases WHERE id = ?",
                (case_id,),
            ).fetchone()
            if row is None:
                return None
            count = conn.execute(
                "SELECT COUNT(*) FROM inspections WHERE case_id = ?",
                (case_id,),
            ).fetchone()[0]
            return self._row_to_dict(row, count)

    def list_cases(self, limit: int = 30) -> List[Dict[str, Any]]:
        with connect_db(self._db_path) as conn:
            rows = conn.execute(
                """
                SELECT c.*, COUNT(i.id) AS inspection_count
                FROM cases c
                LEFT JOIN inspections i ON i.case_id = c.id
                GROUP BY c.id
                ORDER BY c.created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [
                self._row_to_dict(r, int(r["inspection_count"])) for r in rows
            ]

    def update_status(self, case_id: str, status: str, updated_at: str) -> None:
        with connect_db(self._db_path) as conn:
            conn.execute(
                "UPDATE cases SET status = ?, updated_at = ? WHERE id = ?",
                (status, updated_at, case_id),
            )
            conn.commit()

    @staticmethod
    def _row_to_dict(row: sqlite3.Row, inspection_count: int) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "title": row["title"],
            "description": row["description"],
            "model": row["model"],
            "status": row["status"],
            "inspection_count": inspection_count,
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }
