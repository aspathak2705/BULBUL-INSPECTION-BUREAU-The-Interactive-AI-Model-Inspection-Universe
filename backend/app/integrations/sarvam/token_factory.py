"""Official Sarvam SDK adapter for Token Factory (`sarvam-105b` and `sarvam-prism`)."""

import json
import re
import time
from typing import Any, Dict, List, Optional

import httpx
from sarvamai.core.api_error import ApiError

from app.core.config import Settings
from app.integrations.sarvam.catalog import PRISM_TAXONOMY
from app.integrations.sarvam.common import (
    ProductCallResult,
    credentials_missing_result,
    make_sarvam_client,
    map_api_error,
    map_transport_error,
)

_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)


def _parse_json_object(raw_text: str) -> Optional[Dict[str, Any]]:
    text = raw_text.strip()
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass
    match = _JSON_FENCE_RE.search(text)
    if match:
        try:
            parsed = json.loads(match.group(1))
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            return None
    return None


class SarvamTokenFactoryClient:
    """Thin adapter for `client.chat.completions_v2` and `client.decisions.create`."""

    def __init__(self, settings: Settings) -> None:
        self._api_key = settings.sarvam_api_key.strip()
        self._llm_model = settings.sarvam_llm_model
        self._prism_model = settings.sarvam_prism_model
        self._timeout = float(settings.sarvam_request_timeout_seconds)

    @property
    def llm_model(self) -> str:
        return self._llm_model

    @property
    def prism_model(self) -> str:
        return self._prism_model

    def analyze_evidence(
        self,
        *,
        evidence_bundle: Dict[str, Any],
        allowed_evidence_ids: List[str],
    ) -> ProductCallResult:
        if not self._api_key:
            return credentials_missing_result("Sarvam 105B")

        system_prompt = (
            "You are an analyst at the Sarvam AI Inspection Bureau. "
            "Read the inspection evidence below and produce a concise analytical JSON report. "
            "Do NOT echo the input JSON. Do NOT invent measurements, transcripts, latency numbers, or evidence IDs. "
            "Clearly distinguish observed facts from possible explanations. "
            "Respond with a single JSON object containing exact keys: "
            "summary, observed_findings, possible_explanations, supporting_evidence_ids, "
            "limitations, recommended_follow_up_tests."
        )
        lines = [
            "INSPECTION EVIDENCE SUMMARY:",
            f"- inspection_id: {evidence_bundle.get('inspection_id')}",
            f"- bulbul_model: {evidence_bundle.get('bulbul_model')}",
            f"- bulbul_status: {evidence_bundle.get('bulbul_status')}",
            f"- original_text: {evidence_bundle.get('original_text')}",
            f"- language_code: {evidence_bundle.get('language_code')}",
            f"- speaker: {evidence_bundle.get('speaker')}",
            f"- bulbul_request_id: {evidence_bundle.get('bulbul_request_id')}",
            f"- bulbul_duration_ms: {evidence_bundle.get('bulbul_duration_ms')}",
            f"- audio_artifact_bytes: {evidence_bundle.get('audio_artifact_bytes')}",
            f"- allowed_evidence_ids: {', '.join(allowed_evidence_ids)}",
        ]
        for item in evidence_bundle.get("related_executions") or []:
            lines.append(
                f"- related {item.get('product_key')} ({item.get('model_id')}): "
                f"id={item.get('execution_id')}, status={item.get('status')}, "
                f"duration_ms={item.get('duration_ms')}, "
                f"request_id={item.get('api_request_id')}, "
                f"metrics={json.dumps(item.get('metrics'), ensure_ascii=False) if item.get('metrics') else 'none'}"
            )
            if item.get("transcript"):
                lines.append(f"  transcript: {item['transcript']}")
        user_content = "\n".join(lines)

        client = make_sarvam_client(self._api_key, self._timeout)
        started = time.perf_counter()
        try:
            response = client.chat.completions_v2(
                model=self._llm_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content},
                ],
                temperature=0.3,
                max_tokens=1000,
                reasoning_effort="none",
            )
        except ApiError as err:
            return map_api_error(
                err, int((time.perf_counter() - started) * 1000), product_label="Sarvam 105B"
            )
        except (httpx.TimeoutException, httpx.RequestError) as exc:
            return map_transport_error(
                exc, int((time.perf_counter() - started) * 1000), product_label="Sarvam 105B"
            )

        duration_ms = int((time.perf_counter() - started) * 1000)
        request_id = str(response.id) if getattr(response, "id", None) else None
        choices = getattr(response, "choices", None)
        if not choices or not getattr(choices[0], "message", None):
            return ProductCallResult(
                outcome="failed",
                http_status=200,
                duration_ms=duration_ms,
                api_request_id=request_id,
                error_code="invalid_response",
                error_message="Sarvam 105B response did not contain a completion choice.",
            )

        content = getattr(choices[0].message, "content", None) or ""
        if not isinstance(content, str) or not content.strip():
            return ProductCallResult(
                outcome="failed",
                http_status=200,
                duration_ms=duration_ms,
                api_request_id=request_id,
                error_code="empty_response",
                error_message="Sarvam 105B returned empty content.",
            )

        parsed = _parse_json_object(content)
        usage_obj = getattr(response, "usage", None)
        usage = (
            usage_obj.model_dump()
            if usage_obj is not None and hasattr(usage_obj, "model_dump")
            else None
        )

        allowed_set = set(allowed_evidence_ids)
        warnings: List[Any] = []
        if parsed is None:
            warnings.append("Model output was not strict JSON; stored raw text under summary.")
            structured = {
                "summary": content.strip(),
                "observed_findings": [],
                "possible_explanations": [],
                "supporting_evidence_ids": [],
                "limitations": ["Response was not valid JSON; treat as unparsed analysis."],
                "recommended_follow_up_tests": [],
                "unverified_evidence_ids": [],
            }
        else:
            raw_ids = parsed.get("supporting_evidence_ids") or []
            if not isinstance(raw_ids, list):
                raw_ids = []
            verified_ids = [str(i) for i in raw_ids if str(i) in allowed_set]
            unverified_ids = [str(i) for i in raw_ids if str(i) not in allowed_set]
            if unverified_ids:
                warnings.append(
                    f"Removed {len(unverified_ids)} evidence ID(s) not present in input bundle."
                )
            structured = {
                "summary": str(parsed.get("summary") or ""),
                "observed_findings": [str(x) for x in (parsed.get("observed_findings") or [])],
                "possible_explanations": [
                    str(x) for x in (parsed.get("possible_explanations") or [])
                ],
                "supporting_evidence_ids": verified_ids,
                "unverified_evidence_ids": unverified_ids,
                "limitations": [str(x) for x in (parsed.get("limitations") or [])],
                "recommended_follow_up_tests": [
                    str(x) for x in (parsed.get("recommended_follow_up_tests") or [])
                ],
            }

        return ProductCallResult(
            outcome="succeeded",
            http_status=200,
            duration_ms=duration_ms,
            api_request_id=request_id,
            warnings=warnings,
            output={
                "model": getattr(response, "model", self._llm_model),
                "analysis": structured,
                "raw_content": content,
                "usage": usage,
            },
        )

    def classify_inspection(
        self,
        *,
        evidence_state: Dict[str, Any],
    ) -> ProductCallResult:
        if not self._api_key:
            return credentials_missing_result("Sarvam Prism")

        client = make_sarvam_client(self._api_key, self._timeout)
        questions = {
            "verdict": {
                "type": "choice",
                "instructions": (
                    "Classify this AI model inspection strictly from the provided structured evidence. "
                    "Choose INCONCLUSIVE if evidence is missing or blocked."
                ),
                "criteria": PRISM_TAXONOMY,
            }
        }

        started = time.perf_counter()
        try:
            response = client.decisions.create(
                model=self._prism_model,
                state=evidence_state,
                questions=questions,
            )
        except ApiError as err:
            return map_api_error(
                err, int((time.perf_counter() - started) * 1000), product_label="Sarvam Prism"
            )
        except (httpx.TimeoutException, httpx.RequestError) as exc:
            return map_transport_error(
                exc, int((time.perf_counter() - started) * 1000), product_label="Sarvam Prism"
            )

        duration_ms = int((time.perf_counter() - started) * 1000)
        dumped = response.model_dump() if hasattr(response, "model_dump") else {}
        answers = dumped.get("answers") or {}
        verdict_answer = answers.get("verdict") if isinstance(answers, dict) else None
        if not isinstance(verdict_answer, dict):
            return ProductCallResult(
                outcome="failed",
                http_status=200,
                duration_ms=duration_ms,
                error_code="invalid_response",
                error_message="Sarvam Prism response missing 'verdict' decision answer.",
                error_details={"keys": list(dumped.keys())},
            )

        return ProductCallResult(
            outcome="succeeded",
            http_status=200,
            duration_ms=duration_ms,
            api_request_id=None,
            output={
                "model": dumped.get("model", self._prism_model),
                "classification": verdict_answer.get("value")
                or verdict_answer.get("choice")
                or verdict_answer.get("answer"),
                "probabilities": verdict_answer.get("probabilities") or {},
                "confidence": verdict_answer.get("confidence"),
                "raw_answer": verdict_answer,
                "usage": dumped.get("usage"),
                "taxonomy": PRISM_TAXONOMY,
                "disclaimer": (
                    "Returned model probabilities reflect internal scoring over the supplied "
                    "state, not a statistically calibrated probability of real-world correctness."
                ),
            },
        )

    def run_benchmark(
        self,
        *,
        model_id: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 800,
    ) -> ProductCallResult:
        """Execute a controlled benchmark prompt on a Token Factory model or Sarvam 105B."""
        if not self._api_key:
            return credentials_missing_result(f"Token Factory ({model_id})")

        client = make_sarvam_client(self._api_key, self._timeout)
        kwargs: Dict[str, Any] = {
            "model": model_id,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if model_id == self._llm_model:
            kwargs["reasoning_effort"] = "none"

        started = time.perf_counter()
        try:
            response = client.chat.completions_v2(**kwargs)
        except ApiError as err:
            return map_api_error(
                err,
                int((time.perf_counter() - started) * 1000),
                product_label=f"Token Factory ({model_id})",
            )
        except (httpx.TimeoutException, httpx.RequestError) as exc:
            return map_transport_error(
                exc,
                int((time.perf_counter() - started) * 1000),
                product_label=f"Token Factory ({model_id})",
            )

        duration_ms = int((time.perf_counter() - started) * 1000)
        request_id = str(response.id) if getattr(response, "id", None) else None
        choices = getattr(response, "choices", None)
        if not choices or not getattr(choices[0], "message", None):
            return ProductCallResult(
                outcome="failed",
                http_status=200,
                duration_ms=duration_ms,
                api_request_id=request_id,
                error_code="invalid_response",
                error_message=f"{model_id} response did not contain a completion choice.",
            )

        content = getattr(choices[0].message, "content", None) or ""
        if not isinstance(content, str) or not content.strip():
            return ProductCallResult(
                outcome="failed",
                http_status=200,
                duration_ms=duration_ms,
                api_request_id=request_id,
                error_code="empty_response",
                error_message=f"{model_id} returned empty content.",
            )

        usage_obj = getattr(response, "usage", None)
        usage = (
            usage_obj.model_dump()
            if usage_obj is not None and hasattr(usage_obj, "model_dump")
            else None
        )
        return ProductCallResult(
            outcome="succeeded",
            http_status=200,
            duration_ms=duration_ms,
            api_request_id=request_id,
            output={
                "model": getattr(response, "model", model_id),
                "content": content.strip(),
                "parsed_json": _parse_json_object(content),
                "usage": usage,
            },
        )
