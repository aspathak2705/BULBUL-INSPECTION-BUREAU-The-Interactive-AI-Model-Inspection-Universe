"""Official Sarvam SDK adapter for Dictate (`POST /v2/dictate`)."""

import io
import time
from typing import Optional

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


class SarvamDictateClient:
    """Thin adapter wrapping `client.dictate.transcribe`."""

    def __init__(self, settings: Settings) -> None:
        self._api_key = settings.sarvam_api_key.strip()
        self._timeout = float(settings.sarvam_request_timeout_seconds)

    @property
    def has_credentials(self) -> bool:
        return bool(self._api_key)

    def transcribe(
        self,
        *,
        audio_bytes: bytes,
        filename: str,
        mime_type: str = "audio/wav",
        language_code: Optional[str] = None,
    ) -> ProductCallResult:
        if not self._api_key:
            return credentials_missing_result("Sarvam Dictate")

        client = make_sarvam_client(self._api_key, self._timeout)
        kwargs = {
            "file": (filename, io.BytesIO(audio_bytes), mime_type),
        }
        if language_code and language_code != "unknown":
            kwargs["language_code"] = language_code

        started = time.perf_counter()
        try:
            response = client.dictate.transcribe(**kwargs)
        except ApiError as err:
            return map_api_error(
                err, int((time.perf_counter() - started) * 1000), product_label="Sarvam Dictate"
            )
        except (httpx.TimeoutException, httpx.RequestError) as exc:
            return map_transport_error(
                exc, int((time.perf_counter() - started) * 1000), product_label="Sarvam Dictate"
            )

        duration_ms = int((time.perf_counter() - started) * 1000)
        request_id = str(response.request_id) if getattr(response, "request_id", None) else None
        cleaned_text = getattr(response, "text", None)
        raw_transcript = getattr(response, "transcript", None)
        if not isinstance(cleaned_text, str) and not isinstance(raw_transcript, str):
            return ProductCallResult(
                outcome="failed",
                http_status=200,
                duration_ms=duration_ms,
                api_request_id=request_id,
                error_code="invalid_response",
                error_message="Sarvam Dictate response missing both text and transcript strings.",
            )

        usage_obj = getattr(response, "usage", None)
        usage = (
            usage_obj.model_dump()
            if usage_obj is not None and hasattr(usage_obj, "model_dump")
            else usage_obj
        )

        return ProductCallResult(
            outcome="succeeded",
            http_status=200,
            duration_ms=duration_ms,
            api_request_id=request_id,
            output={
                "model": getattr(response, "model", None) or "dictate-v2",
                "text": cleaned_text if isinstance(cleaned_text, str) else raw_transcript,
                "transcript": raw_transcript if isinstance(raw_transcript, str) else cleaned_text,
                "language_code": getattr(response, "language_code", language_code),
                "corrections": getattr(response, "corrections", None),
                "degraded": getattr(response, "degraded", None),
                "usage": usage,
            },
        )
