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
    sarvam_request_timeout_seconds: float = 90.0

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
    def has_sarvam_key(self) -> bool:
        return bool(self.sarvam_api_key and self.sarvam_api_key.strip())


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
