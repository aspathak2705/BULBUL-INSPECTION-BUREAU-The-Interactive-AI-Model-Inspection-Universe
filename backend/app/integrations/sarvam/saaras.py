"""Official Sarvam SDK adapter for Saaras V4 Speech-to-Text (`saaras:v4`)."""

import io
import time
from typing import List, Optional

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

VALID_SAARAS_MODES = {"transcribe", "translate", "verbatim", "translit", "codemix"}


class SarvamSaarasClient:
    """Thin adapter wrapping `client.speech_to_text.transcribe`."""

    def __init__(self, settings: Settings) -> None:
        self._api_key = settings.sarvam_api_key.strip()
        self._model = settings.sarvam_saaras_model
        self._timeout = float(settings.sarvam_request_timeout_seconds)

    @property
    def model(self) -> str:
        return self._model

    @property
    def has_credentials(self) -> bool:
        return bool(self._api_key)

    def transcribe(
        self,
        *,
        audio_bytes: bytes,
        filename: str,
        mime_type: str = "audio/wav",
        mode: str = "transcribe",
        language_code: Optional[str] = "unknown",
        keyterms: Optional[List[str]] = None,
    ) -> ProductCallResult:
        if not self._api_key:
            return credentials_missing_result("Saaras V4")

        if mode not in VALID_SAARAS_MODES:
            return ProductCallResult(
                outcome="failed",
                http_status=None,
                duration_ms=0,
                error_code="invalid_parameters",
                error_message=f"Unsupported Saaras mode '{mode}'.",
            )

        client = make_sarvam_client(self._api_key, self._timeout)
        kwargs = {
            "file": (filename, io.BytesIO(audio_bytes), mime_type),
            "model": self._model,
            "mode": mode,
        }
        if language_code:
            kwargs["language_code"] = language_code
        if keyterms:
            kwargs["keyterms"] = keyterms[:50]

        started = time.perf_counter()
        try:
            response = client.speech_to_text.transcribe(**kwargs)
        except ApiError as err:
            return map_api_error(
                err, int((time.perf_counter() - started) * 1000), product_label="Saaras V4"
            )
        except (httpx.TimeoutException, httpx.RequestError) as exc:
            return map_transport_error(
                exc, int((time.perf_counter() - started) * 1000), product_label="Saaras V4"
            )

        duration_ms = int((time.perf_counter() - started) * 1000)
        request_id = str(response.request_id) if getattr(response, "request_id", None) else None
        transcript = getattr(response, "transcript", None)
        if not isinstance(transcript, str):
            return ProductCallResult(
                outcome="failed",
                http_status=200,
                duration_ms=duration_ms,
                api_request_id=request_id,
                error_code="invalid_response",
                error_message="Saaras V4 response missing transcript string.",
            )

        return ProductCallResult(
            outcome="succeeded",
            http_status=200,
            duration_ms=duration_ms,
            api_request_id=request_id,
            output={
                "transcript": transcript,
                "mode": mode,
                "requested_language_code": language_code,
                "detected_language_code": getattr(response, "language_code", None),
                "language_probability": getattr(response, "language_probability", None),
                "model": self._model,
            },
        )
