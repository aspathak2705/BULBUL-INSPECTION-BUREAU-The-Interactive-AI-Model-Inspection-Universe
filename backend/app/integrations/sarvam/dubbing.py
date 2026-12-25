"""Adapter for the official Sarvam Content Studio / Dubbing API."""

from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse
import time

import httpx
from sarvamai.core.api_error import ApiError

from app.core.config import Settings
from app.integrations.sarvam.common import (
    ProductCallResult,
    credentials_missing_result,
    make_sarvam_client,
    map_api_error,
    map_transport_error,
)

DUBBING_SUPPORTED_TARGET_LANGUAGES: List[str] = [
    "en-IN",
    "hi-IN",
    "bn-IN",
    "gu-IN",
    "kn-IN",
    "ml-IN",
    "mr-IN",
    "or-IN",
    "pa-IN",
    "ta-IN",
    "te-IN",
    "as-IN",
]

DUBBING_TERMINAL_STATES = {"completed", "partial_failure", "failed", "deleted"}


def _validate_https_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError("Signed storage URL must be a valid HTTPS URL.")
    host = (parsed.hostname or "").lower()
    if host in {"localhost", "127.0.0.1", "::1"} or host.endswith(".local"):
        raise ValueError("Refusing to connect to local/private storage host.")


class SarvamDubbingClient:
    """Thin wrapper over `client.dubbing.*`.

    Never sends SARVAM_API_KEY to signed Azure Blob upload or download URLs.
    """

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def _client(self):
        return make_sarvam_client(
            self._settings.sarvam_api_key.strip(),
            self._settings.sarvam_request_timeout_seconds,
        )

    def create_job(
        self,
        *,
        source_language_code: str,
        target_language_codes: List[str],
        export_options: List[str],
        voice_cloning: bool = True,
        pace_preset: Optional[str] = None,
        register: Optional[str] = None,
        num_speakers: Optional[int] = None,
        job_name: Optional[str] = None,
        editor_flow: bool = False,
    ) -> ProductCallResult:
        if not self._settings.has_sarvam_key:
            return credentials_missing_result("Sarvam Dubbing")

        start = time.perf_counter()
        try:
            client = self._client()
            kwargs: Dict[str, Any] = {
                "source_language_code": source_language_code,
                "target_language_codes": target_language_codes,
                "export_options": export_options,
                "voice_cloning": voice_cloning,
                "editor_flow": editor_flow,
            }
            if pace_preset:
                kwargs["pace_preset"] = pace_preset
            if register:
                kwargs["register"] = register
            if num_speakers is not None:
                kwargs["num_speakers"] = num_speakers
            if job_name:
                kwargs["job_name"] = job_name

            resp = client.dubbing.create(**kwargs)
            duration_ms = int((time.perf_counter() - start) * 1000)
            data = resp.data
            return ProductCallResult(
                outcome="succeeded",
                http_status=200,
                duration_ms=duration_ms,
                api_request_id=None,
                output={
                    "job_id": data.job_id,
                    "upload_url": data.upload_url,
                    "expires_in_hours": data.expires_in_hours,
                    "processing_started": data.processing_started,
                    "voice_cloning": data.voice_cloning,
                    "pace_preset": data.pace_preset,
                    "model_tier": data.model_tier,
                },
            )
        except ApiError as err:
            duration_ms = int((time.perf_counter() - start) * 1000)
            return map_api_error(err, duration_ms, product_label="Sarvam Dubbing")
        except Exception as exc:
            duration_ms = int((time.perf_counter() - start) * 1000)
            return map_transport_error(exc, duration_ms, product_label="Sarvam Dubbing")

    def upload_media(
        self,
        *,
        upload_url: str,
        file_path: Path,
        content_type: str,
    ) -> ProductCallResult:
        if not self._settings.has_sarvam_key:
            return credentials_missing_result("Sarvam Dubbing Upload")

        _validate_https_url(upload_url)
        start = time.perf_counter()
        try:
            client = self._client()
            # SDK helper uses a separate storage_client without API subscription key header
            # and sets `x-ms-blob-type: BlockBlob`.
            resp = client.dubbing.upload(
                upload_url,
                str(file_path),
                content_type=content_type,
                timeout=max(60.0, float(self._settings.sarvam_request_timeout_seconds)),
            )
            duration_ms = int((time.perf_counter() - start) * 1000)
            return ProductCallResult(
                outcome="succeeded",
                http_status=resp.status_code,
                duration_ms=duration_ms,
                output={"uploaded": True, "bytes": file_path.stat().st_size},
            )
        except httpx.HTTPStatusError as err:
            duration_ms = int((time.perf_counter() - start) * 1000)
            return ProductCallResult(
                outcome="failed",
                http_status=err.response.status_code,
                duration_ms=duration_ms,
                error_code="upload_failed",
                error_message=f"Signed media upload failed (HTTP {err.response.status_code}).",
            )
        except Exception as exc:
            duration_ms = int((time.perf_counter() - start) * 1000)
            return map_transport_error(exc, duration_ms, product_label="Sarvam Dubbing Upload")

    def start_job(self, job_id: str) -> ProductCallResult:
        if not self._settings.has_sarvam_key:
            return credentials_missing_result("Sarvam Dubbing Start")

        start = time.perf_counter()
        try:
            # Call the creative dubbing start endpoint directly because sarvamai 0.1.54a1
            # expects `data.job_id` while the live API returns `data.project_id`.
            from sarvamai.environment import SarvamAIEnvironment

            base = SarvamAIEnvironment.PRODUCTION.creative.rstrip("/")
            url = f"{base}/jobs/{job_id}/start"
            with httpx.Client(timeout=float(self._settings.sarvam_request_timeout_seconds)) as session:
                resp = session.post(
                    url,
                    headers={"api-subscription-key": self._settings.sarvam_api_key.strip()},
                )
            duration_ms = int((time.perf_counter() - start) * 1000)
            if 200 <= resp.status_code < 300:
                body = resp.json() if resp.content else {}
                data = body.get("data") if isinstance(body, dict) else {}
                if not isinstance(data, dict):
                    data = {}
                return ProductCallResult(
                    outcome="succeeded",
                    http_status=resp.status_code,
                    duration_ms=duration_ms,
                    output={
                        "job_id": str(data.get("job_id") or data.get("project_id") or job_id),
                        "status": str(data.get("status") or "queued"),
                        "message": str(body.get("message") or "Started") if isinstance(body, dict) else "Started",
                        "already_started": bool(data.get("already_started", False)),
                    },
                )
            err_body = None
            try:
                err_body = resp.json()
            except Exception:
                err_body = {"detail": resp.text[:300]}
            return map_api_error(
                ApiError(status_code=resp.status_code, body=err_body),
                duration_ms,
                product_label="Sarvam Dubbing Start",
            )
        except Exception as exc:
            duration_ms = int((time.perf_counter() - start) * 1000)
            return map_transport_error(exc, duration_ms, product_label="Sarvam Dubbing Start")

    def get_live_status(self, job_id: str) -> ProductCallResult:
        if not self._settings.has_sarvam_key:
            return credentials_missing_result("Sarvam Dubbing Status")

        start = time.perf_counter()
        try:
            client = self._client()
            resp = client.dubbing.get_live_status(job_id=job_id)
            duration_ms = int((time.perf_counter() - start) * 1000)
            data = resp.data
            return ProductCallResult(
                outcome="succeeded",
                http_status=200,
                duration_ms=duration_ms,
                output={
                    "job_id": data.job_id,
                    "status": str(data.status),
                    "current_step": data.current_step,
                    "current_step_label": data.current_step_label,
                    "progress": int(data.progress or 0),
                    "error_message": data.error_message,
                },
            )
        except ApiError as err:
            duration_ms = int((time.perf_counter() - start) * 1000)
            return map_api_error(err, duration_ms, product_label="Sarvam Dubbing Status")
        except Exception as exc:
            duration_ms = int((time.perf_counter() - start) * 1000)
            return map_transport_error(exc, duration_ms, product_label="Sarvam Dubbing Status")

    def get_export_status(self, job_id: str) -> ProductCallResult:
        if not self._settings.has_sarvam_key:
            return credentials_missing_result("Sarvam Dubbing Exports")

        start = time.perf_counter()
        try:
            client = self._client()
            resp = client.dubbing.get_export_status(job_id=job_id)
            duration_ms = int((time.perf_counter() - start) * 1000)
            exports: List[Dict[str, Any]] = []
            for item in resp.data.exports:
                exports.append(
                    {
                        "id": item.id,
                        "export_type": str(item.export_type),
                        "target_language": item.target_language,
                        "status": str(item.status),
                        "download_url": item.download_url,
                        "is_stale": bool(item.is_stale),
                        "created_at": item.created_at.isoformat() if item.created_at else None,
                        "completed_at": item.completed_at.isoformat() if item.completed_at else None,
                    }
                )
            return ProductCallResult(
                outcome="succeeded",
                http_status=200,
                duration_ms=duration_ms,
                output={"exports": exports},
            )
        except ApiError as err:
            duration_ms = int((time.perf_counter() - start) * 1000)
            return map_api_error(err, duration_ms, product_label="Sarvam Dubbing Exports")
        except Exception as exc:
            duration_ms = int((time.perf_counter() - start) * 1000)
            return map_transport_error(exc, duration_ms, product_label="Sarvam Dubbing Exports")

    def download_export(
        self,
        *,
        download_url: str,
        dest_path: Path,
        max_bytes: int,
    ) -> Dict[str, Any]:
        """Download a completed export from a signed URL without sending SARVAM_API_KEY."""
        _validate_https_url(download_url)
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        total = 0
        content_type = "application/octet-stream"
        with httpx.Client(timeout=60.0, follow_redirects=True) as session:
            with session.stream("GET", download_url) as resp:
                resp.raise_for_status()
                content_type = resp.headers.get("content-type", content_type).split(";")[0].strip()
                with open(dest_path, "wb") as fh:
                    for chunk in resp.iter_bytes(chunk_size=65536):
                        total += len(chunk)
                        if total > max_bytes:
                            fh.close()
                            dest_path.unlink(missing_ok=True)
                            raise ValueError(
                                f"Export exceeds maximum allowed download size ({max_bytes} bytes)."
                            )
                        fh.write(chunk)
        return {"bytes": total, "content_type": content_type}
