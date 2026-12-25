"""Shared helpers for Sarvam SDK adapters.

Centralizes credential gating, timeout enforcement, and safe error mapping
without logging secrets or raw sensitive payloads.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import httpx
from sarvamai import SarvamAI
from sarvamai.core.api_error import ApiError


@dataclass
class ProductCallResult:
    outcome: str  # "succeeded" | "blocked" | "failed"
    http_status: Optional[int]
    duration_ms: int
    api_request_id: Optional[str] = None
    output: Dict[str, Any] = field(default_factory=dict)
    warnings: List[Any] = field(default_factory=list)
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    error_details: Optional[Dict[str, Any]] = None


def extract_error_message(payload: Any, fallback: str) -> str:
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


def make_sarvam_client(api_key: str, timeout_seconds: float) -> SarvamAI:
    return SarvamAI(
        api_subscription_key=api_key,
        timeout=float(timeout_seconds),
    )


def map_api_error(
    err: ApiError,
    duration_ms: int,
    *,
    product_label: str,
) -> ProductCallResult:
    status = err.status_code
    payload = err.body
    request_id: Optional[str] = None
    if isinstance(payload, dict) and payload.get("request_id"):
        request_id = str(payload["request_id"])
    warnings: List[Any] = []
    if isinstance(payload, dict) and isinstance(payload.get("warnings"), list):
        warnings = payload["warnings"]

    if status in (401, 403):
        return ProductCallResult(
            outcome="blocked",
            http_status=status,
            duration_ms=duration_ms,
            api_request_id=request_id,
            warnings=warnings,
            error_code="auth_failed",
            error_message=extract_error_message(
                payload,
                f"Authentication or permission failed for {product_label} (HTTP {status}).",
            ),
            error_details={"status_code": status},
        )

    if status == 422:
        return ProductCallResult(
            outcome="blocked",
            http_status=status,
            duration_ms=duration_ms,
            api_request_id=request_id,
            warnings=warnings,
            error_code="access_or_contract_rejected",
            error_message=extract_error_message(
                payload,
                f"Request rejected for {product_label} (HTTP 422). Check model entitlement or schema.",
            ),
            error_details={
                "status_code": status,
                "body": payload if isinstance(payload, dict) else None,
            },
        )

    if status == 400:
        return ProductCallResult(
            outcome="failed",
            http_status=status,
            duration_ms=duration_ms,
            api_request_id=request_id,
            warnings=warnings,
            error_code="invalid_parameters",
            error_message=extract_error_message(
                payload, f"Invalid parameters rejected by {product_label} (HTTP 400)."
            ),
            error_details={
                "status_code": status,
                "body": payload if isinstance(payload, dict) else None,
            },
        )

    if status in (402,):
        return ProductCallResult(
            outcome="blocked",
            http_status=status,
            duration_ms=duration_ms,
            api_request_id=request_id,
            warnings=warnings,
            error_code="insufficient_credits",
            error_message=extract_error_message(
                payload, f"Insufficient credits or billing block for {product_label} (HTTP 402)."
            ),
            error_details={"status_code": status},
        )

    if status in (429, 503, 504):
        code_map = {
            429: "rate_limited",
            503: "service_unavailable",
            504: "gateway_timeout",
        }
        return ProductCallResult(
            outcome="failed",
            http_status=status,
            duration_ms=duration_ms,
            api_request_id=request_id,
            warnings=warnings,
            error_code=code_map[status],
            error_message=extract_error_message(
                payload, f"{product_label} temporarily unavailable (HTTP {status})."
            ),
            error_details={"status_code": status},
        )

    return ProductCallResult(
        outcome="failed",
        http_status=status,
        duration_ms=duration_ms,
        api_request_id=request_id,
        warnings=warnings,
        error_code="api_error",
        error_message=extract_error_message(
            payload, f"{product_label} returned unexpected HTTP {status}."
        ),
        error_details={"status_code": status},
    )


def map_transport_error(
    exc: Exception, duration_ms: int, *, product_label: str
) -> ProductCallResult:
    if isinstance(exc, httpx.TimeoutException):
        return ProductCallResult(
            outcome="failed",
            http_status=504,
            duration_ms=duration_ms,
            error_code="gateway_timeout",
            error_message=f"{product_label} request timed out after {duration_ms} ms.",
            error_details={"exception": type(exc).__name__},
        )
    return ProductCallResult(
        outcome="failed",
        http_status=None,
        duration_ms=duration_ms,
        error_code="network_error",
        error_message=f"Could not reach {product_label}: {type(exc).__name__}.",
        error_details={"exception": type(exc).__name__},
    )


def credentials_missing_result(product_label: str) -> ProductCallResult:
    return ProductCallResult(
        outcome="blocked",
        http_status=None,
        duration_ms=0,
        error_code="credentials_missing",
        error_message=f"SARVAM_API_KEY is not configured for {product_label}.",
    )
