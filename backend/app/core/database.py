"""SQLite initialization and connection helper."""

import sqlite3
from pathlib import Path

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS inspections (
    id TEXT PRIMARY KEY,
    model TEXT NOT NULL,
    status TEXT NOT NULL,
    text TEXT NOT NULL,
    target_language_code TEXT NOT NULL,
    speaker TEXT NOT NULL,
    generation_settings_json TEXT NOT NULL,
    api_request_id TEXT,
    error_code TEXT,
    error_message TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audio_artifacts (
    id TEXT PRIMARY KEY,
    inspection_id TEXT NOT NULL,
    storage_path TEXT NOT NULL,
    mime_type TEXT NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (inspection_id) REFERENCES inspections(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS api_metadata (
    id TEXT PRIMARY KEY,
    inspection_id TEXT NOT NULL,
    http_status INTEGER,
    api_request_id TEXT,
    warnings_json TEXT NOT NULL,
    response_metadata_json TEXT NOT NULL,
    duration_ms INTEGER NOT NULL,
    error_details_json TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (inspection_id) REFERENCES inspections(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_inspections_created_at ON inspections(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_artifacts_inspection_id ON audio_artifacts(inspection_id);
CREATE INDEX IF NOT EXISTS idx_metadata_inspection_id ON api_metadata(inspection_id);
"""


def init_db(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(SCHEMA_SQL)
        conn.commit()


def connect_db(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn
