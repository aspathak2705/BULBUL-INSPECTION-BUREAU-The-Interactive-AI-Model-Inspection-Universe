"""Official Sarvam SDK adapter for Sarvam Vision Document AI (`sarvam-vision-v1`)."""

import io
import time
from typing import Any, Dict, Optional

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

TERMINAL_SUCCESS = {"completed", "succeeded", "done", "success"}
TERMINAL_FAILURE = {"failed", "error", "cancelled", "canceled"}


def _extract_structured_from_results(results: Any) -> tuple[str, int, int]:
    """Extract text plus page and block counts from Doc AI JSON results."""
    if results is None:
        return "", 0, 0
    if isinstance(results, str):
        return results, (1 if results.strip() else 0), (1 if results.strip() else 0)
    if hasattr(results, "model_dump"):
        data = results.model_dump()
    elif isinstance(results, dict):
        data = results
    else:
        txt = str(results)
        return txt, (1 if txt.strip() else 0), (1 if txt.strip() else 0)

    for key in ("content", "markdown", "text", "html"):
        val = data.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip(), 1, 1

    page_count = 0
    block_count = 0
    chunks: list[str] = []

    def _collect_pages(pages: Any) -> None:
        nonlocal page_count, block_count
        if not isinstance(pages, list):
            return
        page_count += len(pages)
        for page in pages:
            if not isinstance(page, dict):
                continue
            txt = page.get("content") or page.get("markdown") or page.get("text")
            if isinstance(txt, str) and txt.strip():
                chunks.append(txt.strip())
                block_count += 1
            elif isinstance(page.get("blocks"), list):
                for blk in page["blocks"]:
                    if isinstance(blk, dict):
                        btxt = blk.get("text") or blk.get("content")
                        if isinstance(btxt, str) and btxt.strip():
                            chunks.append(btxt.strip())
                            block_count += 1

    if isinstance(data.get("pages"), list):
        _collect_pages(data.get("pages"))

    if not chunks and isinstance(data.get("blocks"), list):
        for blk in data["blocks"]:
            if isinstance(blk, dict) and isinstance(blk.get("text"), str) and blk["text"].strip():
                chunks.append(blk["text"].strip())
                block_count += 1
        if block_count > 0:
            page_count = max(page_count, 1)

    docs = data.get("documents")
    if isinstance(docs, list):
        for doc in docs:
            if not isinstance(doc, dict):
                continue
            txt = doc.get("content") or doc.get("markdown") or doc.get("text")
            if isinstance(txt, str) and txt.strip():
                chunks.append(txt.strip())
                block_count += 1
            _collect_pages(doc.get("pages"))

    return "\n".join(chunks), page_count, block_count


def _extract_text_from_results(results: Any) -> str:
    text, _, _ = _extract_structured_from_results(results)
    return text


class SarvamVisionClient:
    """Thin adapter wrapping `client.doc_ai.parse`, `get_status`, and `get_results`."""

    def __init__(self, settings: Settings) -> None:
        self._api_key = settings.sarvam_api_key.strip()
        self._model = settings.sarvam_vision_model
        self._timeout = float(settings.sarvam_request_timeout_seconds)
        self._poll_timeout = float(settings.sarvam_vision_poll_timeout_seconds)

    @property
    def model(self) -> str:
        return self._model

    def parse_document(
        self,
        *,
        file_bytes: bytes,
        filename: str,
        mime_type: str,
        language: Optional[str] = "en",
        output_format: str = "json",
    ) -> ProductCallResult:
        if not self._api_key:
            return credentials_missing_result("Sarvam Vision")

        client = make_sarvam_client(self._api_key, self._timeout)
        started = time.perf_counter()
        try:
            start_res = client.doc_ai.parse(
                file=[(filename, io.BytesIO(file_bytes), mime_type)],
                model=self._model,
                output_format=output_format,
                language=language,
            )
        except ApiError as err:
            return map_api_error(
                err, int((time.perf_counter() - started) * 1000), product_label="Sarvam Vision"
            )
        except (httpx.TimeoutException, httpx.RequestError) as exc:
            return map_transport_error(
                exc, int((time.perf_counter() - started) * 1000), product_label="Sarvam Vision"
            )

        job_id = getattr(start_res, "job_id", None)
        if not job_id:
            duration_ms = int((time.perf_counter() - started) * 1000)
            return ProductCallResult(
                outcome="failed",
                http_status=200,
                duration_ms=duration_ms,
                error_code="missing_job_id",
                error_message="Sarvam Vision did not return a job_id.",
            )

        deadline = started + self._poll_timeout
        last_status = str(getattr(start_res, "status", "submitted")).lower()
        status_payload: Dict[str, Any] = {}

        while time.perf_counter() < deadline:
            if last_status in TERMINAL_SUCCESS:
                break
            if last_status in TERMINAL_FAILURE:
                duration_ms = int((time.perf_counter() - started) * 1000)
                return ProductCallResult(
                    outcome="failed",
                    http_status=200,
                    duration_ms=duration_ms,
                    api_request_id=str(job_id),
                    error_code="doc_ai_job_failed",
                    error_message=str(
                        status_payload.get("error") or f"Document AI job failed (status={last_status})."
                    ),
                    error_details={"job_id": job_id, "status": last_status},
                )
            time.sleep(1.5)
            try:
                status_res = client.doc_ai.get_status(str(job_id))
                status_payload = (
                    status_res.model_dump() if hasattr(status_res, "model_dump") else {}
                )
                last_status = str(getattr(status_res, "status", last_status)).lower()
            except ApiError as err:
                return map_api_error(
                    err, int((time.perf_counter() - started) * 1000), product_label="Sarvam Vision"
                )
            except (httpx.TimeoutException, httpx.RequestError) as exc:
                return map_transport_error(
                    exc, int((time.perf_counter() - started) * 1000), product_label="Sarvam Vision"
                )

        if last_status not in TERMINAL_SUCCESS:
            duration_ms = int((time.perf_counter() - started) * 1000)
            return ProductCallResult(
                outcome="failed",
                http_status=504,
                duration_ms=duration_ms,
                api_request_id=str(job_id),
                error_code="doc_ai_poll_timeout",
                error_message=(
                    f"Document AI job {job_id} did not finish within {self._poll_timeout:.0f}s "
                    f"(last status: {last_status})."
                ),
                error_details={"job_id": job_id, "status": last_status},
            )

        try:
            results = client.doc_ai.get_results(str(job_id), format=output_format)
        except ApiError as err:
            return map_api_error(
                err, int((time.perf_counter() - started) * 1000), product_label="Sarvam Vision"
            )
        except (httpx.TimeoutException, httpx.RequestError) as exc:
            return map_transport_error(
                exc, int((time.perf_counter() - started) * 1000), product_label="Sarvam Vision"
            )

        duration_ms = int((time.perf_counter() - started) * 1000)
        extracted_text, page_count, block_count = _extract_structured_from_results(results)
        return ProductCallResult(
            outcome="succeeded",
            http_status=200,
            duration_ms=duration_ms,
            api_request_id=str(job_id),
            output={
                "model": self._model,
                "job_id": str(job_id),
                "job_status": last_status,
                "output_format": output_format,
                "language": language,
                "extracted_text": extracted_text,
                "page_count": page_count,
                "block_count": block_count,
                "usage": status_payload.get("usage"),
            },
        )
