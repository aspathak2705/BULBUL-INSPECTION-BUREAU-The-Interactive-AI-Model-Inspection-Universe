"""Pluggable artifact storage abstraction for Local filesystem and Supabase Storage.

Uses a private Supabase bucket (`bureau-artifacts`) via the official REST API
with backend-only service-role credentials. Never exposes keys to the browser.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional
import re

import httpx

from app.core.config import Settings

ALLOWED_PREFIXES = ("audio", "documents", "dubbing", "evidence", "reports", "backups")
_SAFE_SEGMENT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,180}$")


def validate_object_key(object_key: str) -> str:
    """Validate and normalize an artifact object key like `audio/<id>.wav`."""
    cleaned = object_key.strip().replace("\\", "/")
    if not cleaned or cleaned.startswith("/") or ".." in cleaned or "\x00" in cleaned:
        raise ValueError("Invalid artifact object key.")
    parts = cleaned.split("/")
    if len(parts) != 2:
        raise ValueError("Object key must have format '<category>/<filename>'.")
    prefix, filename = parts
    if prefix not in ALLOWED_PREFIXES:
        raise ValueError(f"Unsupported artifact category '{prefix}'.")
    if not _SAFE_SEGMENT_RE.match(filename):
        raise ValueError("Unsafe artifact filename.")
    return f"{prefix}/{filename}"


class ArtifactStorage(ABC):
    provider_name: str

    @abstractmethod
    def upload(self, object_key: str, data: bytes, content_type: str, *, upsert: bool = False) -> str:
        """Persist bytes and return normalized object key."""

    @abstractmethod
    def download(self, object_key: str) -> bytes:
        """Retrieve artifact bytes or raise FileNotFoundError."""

    @abstractmethod
    def delete(self, object_key: str) -> bool:
        """Delete artifact object; returns True if deleted."""

    @abstractmethod
    def exists(self, object_key: str) -> bool:
        """Return True if object exists."""

    @abstractmethod
    def get_signed_url(self, object_key: str, expires_in: int = 300) -> Optional[str]:
        """Return a short-lived signed download URL when supported, else None."""

    @abstractmethod
    def list_prefix(self, prefix: str) -> list[str]:
        """List object keys stored under a validated prefix."""


class LocalArtifactStorage(ArtifactStorage):
    provider_name = "local"

    def __init__(self, storage_root: Path) -> None:
        self._root = storage_root.resolve()

    def _resolve(self, object_key: str) -> Path:
        key = validate_object_key(object_key)
        target = (self._root / key).resolve()
        if self._root not in target.parents:
            raise ValueError("Resolved path escapes storage root.")
        return target

    def upload(self, object_key: str, data: bytes, content_type: str, *, upsert: bool = False) -> str:
        key = validate_object_key(object_key)
        target = self._resolve(key)
        if target.exists() and not upsert:
            raise FileExistsError(f"Artifact '{key}' already exists.")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return key

    def download(self, object_key: str) -> bytes:
        target = self._resolve(object_key)
        if not target.is_file():
            raise FileNotFoundError(f"Artifact '{object_key}' not found.")
        return target.read_bytes()

    def delete(self, object_key: str) -> bool:
        target = self._resolve(object_key)
        if not target.is_file():
            return False
        target.unlink()
        return True

    def exists(self, object_key: str) -> bool:
        return self._resolve(object_key).is_file()

    def get_signed_url(self, object_key: str, expires_in: int = 300) -> Optional[str]:
        return None

    def list_prefix(self, prefix: str) -> list[str]:
        if prefix not in ALLOWED_PREFIXES:
            raise ValueError(f"Unsupported prefix '{prefix}'.")
        folder = (self._root / prefix).resolve()
        if not folder.is_dir():
            return []
        return sorted(f"{prefix}/{p.name}" for p in folder.iterdir() if p.is_file() and p.name != ".gitkeep")


class SupabaseArtifactStorage(ArtifactStorage):
    """REST client for private Supabase Storage bucket using service-role key."""

    provider_name = "supabase"

    def __init__(
        self,
        *,
        supabase_url: str,
        service_role_key: str,
        bucket: str = "bureau-artifacts",
        timeout_seconds: float = 30.0,
        http_client: Optional[httpx.Client] = None,
    ) -> None:
        base = supabase_url.strip().rstrip("/")
        key = service_role_key.strip()
        if not base or not key:
            raise ValueError("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are required for Supabase storage.")
        if not base.startswith("https://"):
            raise ValueError("SUPABASE_URL must use HTTPS.")
        self._base_url = base
        self._service_key = key
        self._bucket = bucket.strip() or "bureau-artifacts"
        self._timeout = timeout_seconds
        self._injected_client = http_client

    def _headers(self, extra: Optional[dict] = None) -> dict:
        hdrs = {
            "Authorization": f"Bearer {self._service_key}",
            "apikey": self._service_key,
        }
        if extra:
            hdrs.update(extra)
        return hdrs

    def _client(self) -> tuple[httpx.Client, bool]:
        if self._injected_client is not None:
            return self._injected_client, False
        return httpx.Client(timeout=self._timeout), True

    def upload(self, object_key: str, data: bytes, content_type: str, *, upsert: bool = False) -> str:
        key = validate_object_key(object_key)
        url = f"{self._base_url}/storage/v1/object/{self._bucket}/{key}"
        client, should_close = self._client()
        try:
            resp = client.post(
                url,
                content=data,
                headers=self._headers(
                    {
                        "Content-Type": content_type or "application/octet-stream",
                        "x-upsert": "true" if upsert else "false",
                    }
                ),
            )
            if resp.status_code == 409 and not upsert:
                raise FileExistsError(f"Remote artifact '{key}' already exists.")
            resp.raise_for_status()
            return key
        finally:
            if should_close:
                client.close()

    def download(self, object_key: str) -> bytes:
        key = validate_object_key(object_key)
        url = f"{self._base_url}/storage/v1/object/authenticated/{self._bucket}/{key}"
        client, should_close = self._client()
        try:
            resp = client.get(url, headers=self._headers())
            if resp.status_code == 404:
                raise FileNotFoundError(f"Remote artifact '{key}' not found.")
            resp.raise_for_status()
            return resp.content
        finally:
            if should_close:
                client.close()

    def delete(self, object_key: str) -> bool:
        key = validate_object_key(object_key)
        url = f"{self._base_url}/storage/v1/object/{self._bucket}"
        client, should_close = self._client()
        try:
            resp = client.request("DELETE", url, json={"prefixes": [key]}, headers=self._headers())
            if resp.status_code == 404:
                return False
            resp.raise_for_status()
            return True
        finally:
            if should_close:
                client.close()

    def exists(self, object_key: str) -> bool:
        key = validate_object_key(object_key)
        url = f"{self._base_url}/storage/v1/object/info/authenticated/{self._bucket}/{key}"
        client, should_close = self._client()
        try:
            resp = client.get(url, headers=self._headers())
            return resp.status_code == 200
        finally:
            if should_close:
                client.close()

    def get_signed_url(self, object_key: str, expires_in: int = 300) -> Optional[str]:
        key = validate_object_key(object_key)
        bounded_ttl = max(30, min(int(expires_in), 3600))
        url = f"{self._base_url}/storage/v1/object/sign/{self._bucket}/{key}"
        client, should_close = self._client()
        try:
            resp = client.post(url, json={"expiresIn": bounded_ttl}, headers=self._headers())
            if resp.status_code == 404:
                return None
            resp.raise_for_status()
            signed_path = resp.json().get("signedURL") or resp.json().get("signedUrl")
            if not signed_path:
                return None
            if signed_path.startswith("http"):
                return signed_path
            return f"{self._base_url}/storage/v1{signed_path}"
        finally:
            if should_close:
                client.close()

    def list_prefix(self, prefix: str) -> list[str]:
        if prefix not in ALLOWED_PREFIXES:
            raise ValueError(f"Unsupported prefix '{prefix}'.")
        url = f"{self._base_url}/storage/v1/object/list/{self._bucket}"
        client, should_close = self._client()
        try:
            resp = client.post(
                url,
                json={"prefix": prefix, "limit": 200, "sortBy": {"column": "name", "order": "desc"}},
                headers=self._headers(),
            )
            resp.raise_for_status()
            rows = resp.json() if isinstance(resp.json(), list) else []
            return [f"{prefix}/{r['name']}" for r in rows if isinstance(r, dict) and r.get("name")]
        finally:
            if should_close:
                client.close()


def build_artifact_storage(settings: Settings) -> ArtifactStorage:
    mode = (settings.artifact_storage_backend or "local").strip().lower()
    if mode == "supabase":
        return SupabaseArtifactStorage(
            supabase_url=settings.supabase_url,
            service_role_key=settings.supabase_service_role_key,
            bucket=settings.supabase_storage_bucket,
        )
    return LocalArtifactStorage(settings.storage_root)
