"""Official Sarvam Python SDK adapter for Bulbul V4 Pro text-to-speech.

Single production source of truth using `sarvamai==0.1.54a1`.
Never logs or returns API keys. Uses bounded timeouts and returns explicit
typed outcomes for every documented status code.
"""

import base64
import binascii
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import httpx
from sarvamai import SarvamAI
from sarvamai.core.api_error import ApiError

from app.core.config import Settings


@dataclass
class SarvamCallResult:
    outcome: str  # "succeeded" | "blocked" | "failed"
    http_status: Optional[int]
    duration_ms: int
    api_request_id: Optional[str] = None
    audio_bytes: Optional[bytes] = None
    warnings: List[Any] = field(default_factory=list)
    response_metadata: Dict[str, Any] = field(default_factory=dict)
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    error_details: Optional[Dict[str, Any]] = None


def _extract_error_message(payload: Any, fallback: str) -> str:
    if isinstance(payload, dict):
        err = payload.get("error")
        if isinstance(err, dict):
            msg = err.get("message") or err.get("detail")
            if msg:
                return str(msg)
        for key in ("message", "detail", "error"):
            val = payload.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
    return fallback


class SarvamBulbulClient:
    """Thin, testable adapter wrapping `sarvamai.SarvamAI.text_to_speech.convert`."""

    def __init__(self, settings: Settings) -> None:
        self._api_key = settings.sarvam_api_key.strip()
        self._model = settings.sarvam_bulbul_model
        self._timeout = float(settings.sarvam_request_timeout_seconds)

    @property
    def model(self) -> str:
        return self._model

    @property
    def has_credentials(self) -> bool:
        return bool(self._api_key)

    def synthesize(
        self,
        *,
        text: str,
        target_language_code: str,
        speaker: str,
        speech_sample_rate: int = 22050,
        output_audio_codec: str = "wav",
        pace: Optional[float] = None,
        pitch: Optional[float] = None,
        loudness: Optional[float] = None,
        temperature: Optional[float] = None,
        model_override: Optional[str] = None,
    ) -> SarvamCallResult:
        if not self._api_key:
            return SarvamCallResult(
                outcome="blocked",
                http_status=None,
                duration_ms=0,
                error_code="credentials_missing",
                error_message="SARVAM_API_KEY is not configured on the backend server.",
            )

        effective_model = model_override or self._model
        client = SarvamAI(
            api_subscription_key=self._api_key,
            timeout=self._timeout,
        )

        kwargs: Dict[str, Any] = {
            "text": text,
            "language_code": target_language_code,
            "speaker": speaker,
            "model": effective_model,
            "speech_sample_rate": speech_sample_rate,
            "output_audio_codec": output_audio_codec,
        }
        if pace is not None:
            kwargs["pace"] = pace
        if pitch is not None:
            kwargs["pitch"] = pitch
        if loudness is not None:
            kwargs["loudness"] = loudness
        if temperature is not None:
            kwargs["temperature"] = temperature

        started = time.perf_counter()
        try:
            response = client.text_to_speech.convert(**kwargs)
        except ApiError as err:
            duration_ms = int((time.perf_counter() - started) * 1000)
            return self._map_api_error(err, duration_ms)
        except httpx.TimeoutException as exc:
            duration_ms = int((time.perf_counter() - started) * 1000)
            return SarvamCallResult(
                outcome="failed",
                http_status=504,
                duration_ms=duration_ms,
                error_code="gateway_timeout",
                error_message=f"Sarvam API request timed out after {duration_ms} ms.",
                error_details={"exception": type(exc).__name__},
            )
        except httpx.RequestError as exc:
            duration_ms = int((time.perf_counter() - started) * 1000)
            return SarvamCallResult(
                outcome="failed",
                http_status=None,
                duration_ms=duration_ms,
                error_code="network_error",
                error_message=f"Could not reach Sarvam API: {type(exc).__name__}.",
                error_details={"exception": type(exc).__name__},
            )

        duration_ms = int((time.perf_counter() - started) * 1000)
        request_id = str(response.request_id) if getattr(response, "request_id", None) else None
        raw_warnings = getattr(response, "warnings", None)
        warnings: List[Any] = list(raw_warnings) if isinstance(raw_warnings, list) else []

        audios = getattr(response, "audios", None)
        if not isinstance(audios, list) or not audios or not isinstance(audios[0], str):
            return SarvamCallResult(
                outcome="failed",
                http_status=200,
                duration_ms=duration_ms,
                api_request_id=request_id,
                warnings=warnings,
                error_code="missing_audio_response",
                error_message="Sarvam API response did not include any audio data.",
            )

        try:
            audio_bytes = base64.b64decode(audios[0], validate=True)
        except (binascii.Error, ValueError):
            return SarvamCallResult(
                outcome="failed",
                http_status=200,
                duration_ms=duration_ms,
                api_request_id=request_id,
                warnings=warnings,
                error_code="invalid_audio_response",
                error_message="Sarvam API audio payload was not valid base64.",
            )

        if not audio_bytes:
            return SarvamCallResult(
                outcome="failed",
                http_status=200,
                duration_ms=duration_ms,
                api_request_id=request_id,
                warnings=warnings,
                error_code="missing_audio_response",
                error_message="Decoded audio payload was empty.",
            )

        response_metadata: Dict[str, Any] = {
            "sdk": "sarvamai",
            "audio_count": len(audios),
            "output_audio_codec": output_audio_codec,
            "speech_sample_rate": speech_sample_rate,
            "language_code": target_language_code,
        }

        return SarvamCallResult(
            outcome="succeeded",
            http_status=200,
            duration_ms=duration_ms,
            api_request_id=request_id,
            audio_bytes=audio_bytes,
            warnings=warnings,
            response_metadata=response_metadata,
        )

    def _map_api_error(self, err: ApiError, duration_ms: int) -> SarvamCallResult:
        status = err.status_code
        payload = err.body
        request_id: Optional[str] = None
        if isinstance(payload, dict) and payload.get("request_id"):
            request_id = str(payload["request_id"])
        warnings: List[Any] = []
        if isinstance(payload, dict) and isinstance(payload.get("warnings"), list):
            warnings = payload["warnings"]

        if status == 403:
            return SarvamCallResult(
                outcome="blocked",
                http_status=status,
                duration_ms=duration_ms,
                api_request_id=request_id,
                warnings=warnings,
                error_code="auth_failed",
                error_message=_extract_error_message(
                    payload, "Authentication failed (HTTP 403). Check SARVAM_API_KEY."
                ),
                error_details={"status_code": status},
            )

        if status == 422:
            return SarvamCallResult(
                outcome="blocked",
                http_status=status,
                duration_ms=duration_ms,
                api_request_id=request_id,
                warnings=warnings,
                error_code="pro_access_restricted",
                error_message=_extract_error_message(
                    payload,
                    "Request rejected (HTTP 422). Bulbul V4 Pro access may not be enabled for this account.",
                ),
                error_details={
                    "status_code": status,
                    "body": payload if isinstance(payload, dict) else None,
                },
            )

        if status == 400:
            return SarvamCallResult(
                outcome="failed",
                http_status=status,
                duration_ms=duration_ms,
                api_request_id=request_id,
                warnings=warnings,
                error_code="invalid_parameters",
                error_message=_extract_error_message(
                    payload, "Invalid request parameters rejected by Sarvam API (HTTP 400)."
                ),
                error_details={
                    "status_code": status,
                    "body": payload if isinstance(payload, dict) else None,
                },
            )

        if status in (429, 503, 504):
            code_map = {
                429: "rate_limited",
                503: "service_unavailable",
                504: "gateway_timeout",
            }
            return SarvamCallResult(
                outcome="failed",
                http_status=status,
                duration_ms=duration_ms,
                api_request_id=request_id,
                warnings=warnings,
                error_code=code_map[status],
                error_message=_extract_error_message(
                    payload, f"Sarvam API temporarily unavailable (HTTP {status})."
                ),
                error_details={"status_code": status},
            )

        return SarvamCallResult(
            outcome="failed",
            http_status=status,
            duration_ms=duration_ms,
            api_request_id=request_id,
            warnings=warnings,
            error_code="api_error",
            error_message=_extract_error_message(
                payload, f"Sarvam API returned unexpected HTTP {status}."
            ),
            error_details={"status_code": status},
        )
