"""Centralized runtime configuration loaded from environment / .env file."""

from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# Repo root is two levels up from backend/app/core/config.py
REPO_ROOT = Path(__file__).resolve().parents[3]
BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(REPO_ROOT / ".env"), str(BACKEND_ROOT / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    sarvam_api_key: str = ""
    sarvam_api_base_url: str = "https://api.sarvam.ai"
    sarvam_bulbul_model: str = "bulbul:v4-pro"
    sarvam_saaras_model: str = "saaras:v4"
    sarvam_mayura_model: str = "mayura:v1"
    sarvam_translate_model: str = "sarvam-translate:v1"
    sarvam_llm_model: str = "sarvam-105b"
    sarvam_prism_model: str = "sarvam-prism"
    sarvam_vision_model: str = "sarvam-vision-v1"
    sarvam_request_timeout_seconds: float = 90.0
    sarvam_vision_poll_timeout_seconds: float = 30.0
    sarvam_dubbing_poll_timeout_seconds: float = 120.0
    max_upload_file_bytes: int = 10 * 1024 * 1024  # 10 MB
    max_dubbing_export_bytes: int = 50 * 1024 * 1024  # 50 MB

    # Voice Agents (Samvaad) dashboard configuration — optional until agent is created
    sarvam_voice_agent_org_id: str = ""
    sarvam_voice_agent_workspace_id: str = ""
    sarvam_voice_agent_app_id: str = ""
    bureau_voice_agent_tool_token: str = ""

    # Deployment / runtime mode
    environment: str = "development"  # "development" | "production"
    deployment_mode: str = "local"  # "local" | "demo" | "production"
    sqlite_busy_timeout_ms: int = 5000
    demo_backup_encryption_key: str = ""

    # Artifact storage backend ("local" | "supabase")
    artifact_storage_backend: str = "local"
    supabase_url: str = ""
    supabase_service_role_key: str = ""
    supabase_storage_bucket: str = "bureau-artifacts"
    supabase_signed_url_ttl_seconds: int = 300

    database_url: str = "sqlite:///./bureau.db"
    bureau_database_url: str = ""
    storage_path: str = "./storage"

    frontend_url: str = "http://localhost:3000"

    @property
    def sqlite_path(self) -> Path:
        raw = self.bureau_database_url.strip() or self.database_url.strip()
        if not raw.startswith("sqlite:///"):
            # Ignore unrelated global DATABASE_URL (e.g. Postgres) unless explicitly configured as sqlite
            raw = "sqlite:///./bureau.db"
        raw = raw[len("sqlite:///") :]
        path = Path(raw)
        if not path.is_absolute():
            path = (BACKEND_ROOT / path).resolve()
        return path

    @property
    def storage_root(self) -> Path:
        path = Path(self.storage_path)
        if not path.is_absolute():
            path = (BACKEND_ROOT / path).resolve()
        return path

    @property
    def audio_dir(self) -> Path:
        return self.storage_root / "audio"

    @property
    def evidence_dir(self) -> Path:
        return self.storage_root / "evidence"

    @property
    def documents_dir(self) -> Path:
        return self.storage_root / "documents"

    @property
    def dubbing_dir(self) -> Path:
        return self.storage_root / "dubbing"

    @property
    def reports_dir(self) -> Path:
        return self.storage_root / "reports"

    @property
    def has_sarvam_key(self) -> bool:
        return bool(self.sarvam_api_key and self.sarvam_api_key.strip())


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
