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

CREATE TABLE IF NOT EXISTS product_executions (
    id TEXT PRIMARY KEY,
    inspection_id TEXT,
    product_key TEXT NOT NULL,
    model_id TEXT NOT NULL,
    operation TEXT NOT NULL,
    status TEXT NOT NULL,
    language_code TEXT,
    input_ref TEXT,
    input_payload_json TEXT NOT NULL,
    output_payload_json TEXT,
    metrics_json TEXT,
    evidence_path TEXT,
    http_status INTEGER,
    api_request_id TEXT,
    warnings_json TEXT NOT NULL,
    duration_ms INTEGER NOT NULL,
    error_code TEXT,
    error_message TEXT,
    error_details_json TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (inspection_id) REFERENCES inspections(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS document_artifacts (
    id TEXT PRIMARY KEY,
    inspection_id TEXT,
    execution_id TEXT,
    original_filename TEXT NOT NULL,
    storage_path TEXT NOT NULL,
    mime_type TEXT NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    sha256 TEXT NOT NULL,
    job_id TEXT,
    extracted_text TEXT,
    extracted_phrases_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (inspection_id) REFERENCES inspections(id) ON DELETE SET NULL,
    FOREIGN KEY (execution_id) REFERENCES product_executions(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS cases (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT,
    model TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_cases_created_at ON cases(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_prod_exec_created_at ON product_executions(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_prod_exec_inspection_id ON product_executions(inspection_id);
CREATE INDEX IF NOT EXISTS idx_prod_exec_product_key ON product_executions(product_key);
CREATE INDEX IF NOT EXISTS idx_doc_artifacts_inspection_id ON document_artifacts(inspection_id);

CREATE TABLE IF NOT EXISTS dubbing_jobs (
    id TEXT PRIMARY KEY,
    job_id TEXT,
    case_id TEXT,
    inspection_id TEXT,
    execution_id TEXT,
    source_audio_id TEXT,
    source_filename TEXT NOT NULL,
    source_storage_path TEXT NOT NULL,
    source_duration_seconds REAL,
    source_language_code TEXT NOT NULL,
    target_language_codes_json TEXT NOT NULL,
    export_options_json TEXT NOT NULL,
    voice_cloning INTEGER NOT NULL DEFAULT 1,
    editor_flow INTEGER NOT NULL DEFAULT 0,
    register TEXT,
    pace_preset TEXT,
    status TEXT NOT NULL,
    current_step TEXT,
    current_step_label TEXT,
    progress INTEGER NOT NULL DEFAULT 0,
    exports_json TEXT NOT NULL,
    downloaded_exports_json TEXT NOT NULL,
    api_request_id TEXT,
    error_code TEXT,
    error_message TEXT,
    duration_ms INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (case_id) REFERENCES cases(id) ON DELETE SET NULL,
    FOREIGN KEY (inspection_id) REFERENCES inspections(id) ON DELETE SET NULL,
    FOREIGN KEY (execution_id) REFERENCES product_executions(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_dubbing_jobs_created_at ON dubbing_jobs(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_dubbing_jobs_case_id ON dubbing_jobs(case_id);
CREATE INDEX IF NOT EXISTS idx_dubbing_jobs_inspection_id ON dubbing_jobs(inspection_id);
CREATE INDEX IF NOT EXISTS idx_dubbing_jobs_job_id ON dubbing_jobs(job_id);

CREATE TABLE IF NOT EXISTS voice_investigations (
    id TEXT PRIMARY KEY,
    case_id TEXT,
    investigation_type TEXT NOT NULL,
    department_id TEXT NOT NULL,
    status TEXT NOT NULL,
    source_text TEXT NOT NULL,
    language_code TEXT NOT NULL,
    speaker TEXT NOT NULL,
    model_id TEXT NOT NULL,
    settings_json TEXT NOT NULL,
    results_json TEXT NOT NULL,
    saaras_analysis_json TEXT,
    acoustic_metrics_json TEXT,
    conclusion TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (case_id) REFERENCES cases(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS human_reviews (
    id TEXT PRIMARY KEY,
    investigation_id TEXT NOT NULL,
    case_id TEXT,
    method_reviewed TEXT NOT NULL,
    emotional_consistency INTEGER,
    naturalness INTEGER,
    continuity INTEGER,
    delivery_change INTEGER,
    preference TEXT,
    notes TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (investigation_id) REFERENCES voice_investigations(id) ON DELETE CASCADE,
    FOREIGN KEY (case_id) REFERENCES cases(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS orchestration_runs (
    id TEXT PRIMARY KEY,
    case_id TEXT,
    objective TEXT NOT NULL,
    required_capabilities_json TEXT NOT NULL,
    plan_json TEXT NOT NULL,
    stage_results_json TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (case_id) REFERENCES cases(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS dossier_reports (
    id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL,
    version INTEGER NOT NULL,
    verdict TEXT NOT NULL,
    rule_version TEXT NOT NULL,
    rationale TEXT NOT NULL,
    dossier_json TEXT NOT NULL,
    pdf_filename TEXT,
    pdf_size_bytes INTEGER,
    created_at TEXT NOT NULL,
    FOREIGN KEY (case_id) REFERENCES cases(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS case_events (
    id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    department_id TEXT,
    summary TEXT NOT NULL,
    reference_id TEXT,
    metadata_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (case_id) REFERENCES cases(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_voice_inv_case_id ON voice_investigations(case_id);
CREATE INDEX IF NOT EXISTS idx_voice_inv_type ON voice_investigations(investigation_type);
CREATE INDEX IF NOT EXISTS idx_human_reviews_inv_id ON human_reviews(investigation_id);
CREATE INDEX IF NOT EXISTS idx_orch_runs_case_id ON orchestration_runs(case_id);
CREATE INDEX IF NOT EXISTS idx_dossier_reports_case_id ON dossier_reports(case_id);
CREATE INDEX IF NOT EXISTS idx_case_events_case_id ON case_events(case_id);
"""


def _apply_additive_migrations(conn: sqlite3.Connection) -> None:
    """Safely add Stage 3 columns to existing inspections table if absent."""
    cols = {
        row[1]
        for row in conn.execute("PRAGMA table_info(inspections)").fetchall()
    }
    if "case_id" not in cols:
        conn.execute("ALTER TABLE inspections ADD COLUMN case_id TEXT REFERENCES cases(id) ON DELETE SET NULL;")
    if "department_id" not in cols:
        conn.execute("ALTER TABLE inspections ADD COLUMN department_id TEXT;")
    if "evaluation_json" not in cols:
        conn.execute("ALTER TABLE inspections ADD COLUMN evaluation_json TEXT;")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_inspections_case_id ON inspections(case_id);")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_inspections_department_id ON inspections(department_id);")

    doc_cols = {
        row[1]
        for row in conn.execute("PRAGMA table_info(document_artifacts)").fetchall()
    }
    if "case_id" not in doc_cols:
        conn.execute("ALTER TABLE document_artifacts ADD COLUMN case_id TEXT REFERENCES cases(id) ON DELETE SET NULL;")
    if "page_count" not in doc_cols:
        conn.execute("ALTER TABLE document_artifacts ADD COLUMN page_count INTEGER;")
    if "block_count" not in doc_cols:
        conn.execute("ALTER TABLE document_artifacts ADD COLUMN block_count INTEGER;")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_doc_artifacts_case_id ON document_artifacts(case_id);")


def init_db(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path, timeout=5.0) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.executescript(SCHEMA_SQL)
        _apply_additive_migrations(conn)
        conn.commit()


def connect_db(db_path: Path, busy_timeout_ms: int = 5000) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path, timeout=max(1.0, busy_timeout_ms / 1000.0))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute(f"PRAGMA busy_timeout = {int(busy_timeout_ms)};")
    return conn
