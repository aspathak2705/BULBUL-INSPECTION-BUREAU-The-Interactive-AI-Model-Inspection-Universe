"""Official Sarvam SDK adapter for Mayura and Sarvam-Translate."""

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

MAYURA_MODES = {"formal", "modern-colloquial", "classic-colloquial", "code-mixed"}
SARVAM_TRANSLATE_MODES = {"formal"}


class SarvamTranslateClient:
    """Thin adapter wrapping `client.text.translate` for `mayura:v1` and `sarvam-translate:v1`."""

    def __init__(self, settings: Settings) -> None:
        self._api_key = settings.sarvam_api_key.strip()
        self._mayura_model = settings.sarvam_mayura_model
        self._formal_model = settings.sarvam_translate_model
        self._timeout = float(settings.sarvam_request_timeout_seconds)

    @property
    def mayura_model(self) -> str:
        return self._mayura_model

    @property
    def formal_model(self) -> str:
        return self._formal_model

    def translate(
        self,
        *,
        text: str,
        source_language_code: str,
        target_language_code: str,
        model: str,
        mode: str = "formal",
        output_script: Optional[str] = None,
        numerals_format: Optional[str] = None,
        speaker_gender: Optional[str] = None,
    ) -> ProductCallResult:
        label = "Mayura" if model == self._mayura_model else "Sarvam-Translate"
        if not self._api_key:
            return credentials_missing_result(label)

        if model == self._formal_model and mode not in SARVAM_TRANSLATE_MODES:
            mode = "formal"
        elif model == self._mayura_model and mode not in MAYURA_MODES:
            return ProductCallResult(
                outcome="failed",
                http_status=None,
                duration_ms=0,
                error_code="invalid_parameters",
                error_message=f"Unsupported Mayura mode '{mode}'.",
            )

        client = make_sarvam_client(self._api_key, self._timeout)
        kwargs = {
            "input": text,
            "source_language_code": source_language_code,
            "target_language_code": target_language_code,
            "model": model,
            "mode": mode,
        }
        if output_script and model == self._mayura_model:
            kwargs["output_script"] = output_script
        if numerals_format:
            kwargs["numerals_format"] = numerals_format
        if speaker_gender:
            kwargs["speaker_gender"] = speaker_gender

        started = time.perf_counter()
        try:
            response = client.text.translate(**kwargs)
        except ApiError as err:
            return map_api_error(
                err, int((time.perf_counter() - started) * 1000), product_label=label
            )
        except (httpx.TimeoutException, httpx.RequestError) as exc:
            return map_transport_error(
                exc, int((time.perf_counter() - started) * 1000), product_label=label
            )

        duration_ms = int((time.perf_counter() - started) * 1000)
        request_id = str(response.request_id) if getattr(response, "request_id", None) else None
        translated_text = getattr(response, "translated_text", None)
        if not isinstance(translated_text, str):
            return ProductCallResult(
                outcome="failed",
                http_status=200,
                duration_ms=duration_ms,
                api_request_id=request_id,
                error_code="invalid_response",
                error_message=f"{label} response missing translated_text string.",
            )

        return ProductCallResult(
            outcome="succeeded",
            http_status=200,
            duration_ms=duration_ms,
            api_request_id=request_id,
            output={
                "translated_text": translated_text,
                "source_language_code": getattr(
                    response, "source_language_code", source_language_code
                ),
                "target_language_code": target_language_code,
                "model": model,
                "mode": mode,
            },
        )
