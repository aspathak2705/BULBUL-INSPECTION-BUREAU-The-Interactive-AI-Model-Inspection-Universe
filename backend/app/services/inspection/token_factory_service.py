"""Phase C Token Factory Laboratory service & deterministic benchmark rubrics."""

import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

from app.core.config import Settings
from app.integrations.sarvam.token_factory import SarvamTokenFactoryClient
from app.repositories.execution_repo import ExecutionRepository

# Verified serverless open-weight models from live client.chat_completion.list_models_v2()
TOKEN_FACTORY_MODELS: List[Dict[str, Any]] = [
    {
        "id": "qwen38-27b",
        "display_name": "Qwen 3.8 27B",
        "owned_by": "open-source",
        "context_length": 262144,
        "access_label": "Serverless",
        "capabilities": "General reasoning, JSON extraction, multilingual text",
    },
    {
        "id": "gemma4",
        "display_name": "Gemma 4 31B",
        "owned_by": "open-source",
        "context_length": 262144,
        "access_label": "Serverless",
        "capabilities": "Multimodal (text+image), reasoning, coding",
    },
    {
        "id": "glm5.3-flash",
        "display_name": "GLM 5.3 Flash",
        "owned_by": "open-source",
        "context_length": 1048576,
        "access_label": "Serverless",
        "capabilities": "Fast long-context reasoning & tool calling",
    },
    {
        "id": "deepseekv4.1-flash-1017",
        "display_name": "DeepSeek V4.1 Flash",
        "owned_by": "open-source",
        "context_length": 1048576,
        "access_label": "Serverless",
        "capabilities": "High-speed reasoning & structured JSON",
    },
]

ALLOWED_TF_MODEL_IDS = {m["id"] for m in TOKEN_FACTORY_MODELS}

BENCHMARK_SCENARIOS: List[Dict[str, Any]] = [
    {
        "id": "structured_extraction",
        "title": "Structured Extraction",
        "description": "Extract required case fields into strict JSON.",
        "system_prompt": (
            "Extract ONLY the requested fields and reply with a single JSON object containing "
            "exact keys: case_id, date, city, amount_inr. Do not include markdown or extra commentary."
        ),
        "default_prompt": (
            "Inspection report: Case ID B-2048 was filed on 15 August 2026 in Bengaluru "
            "with an allocated testing budget of INR 12450.50."
        ),
        "required_keys": ["case_id", "date", "city", "amount_inr"],
        "expected_substrings": {"case_id": "B-2048", "city": "bengaluru"},
    },
    {
        "id": "evidence_reasoning",
        "title": "Evidence Reasoning",
        "description": "Separate verified facts, interpretations, and unsupported claims.",
        "system_prompt": (
            "Reply ONLY with a JSON object containing exact keys: "
            "verified_facts (list of strings), interpretations (list of strings), "
            "unsupported_assumptions (list of strings), cited_ids (list of IDs drawn ONLY from allowed_ids)."
        ),
        "default_prompt": (
            "allowed_ids: ev-1, ev-2\n"
            "ev-1: Bulbul V4 Pro returned HTTP 200 and a 243476-byte WAV in 1221 ms.\n"
            "ev-2: Saaras V4 transcript matched normalized reference with WER 0.0.\n"
            "Claim to evaluate: The voice sounds emotionally warm and passed all pronunciation checks."
        ),
        "required_keys": [
            "verified_facts",
            "interpretations",
            "unsupported_assumptions",
            "cited_ids",
        ],
        "allowed_ids": ["ev-1", "ev-2"],
    },
    {
        "id": "indic_understanding",
        "title": "Indian Language Understanding",
        "description": "Understand Hindi text and return structured JSON preserving key facts.",
        "system_prompt": (
            "Read the Hindi input and reply ONLY with a JSON object containing exact keys: "
            "language, date, location, action_summary (English)."
        ),
        "default_prompt": (
            "15 अगस्त 2026 को बेंगलुरु केंद्र में नए वॉइस मॉडल का परीक्षण किया जाएगा।"
        ),
        "required_keys": ["language", "date", "location", "action_summary"],
        "expected_tokens": ["15", "2026"],
    },
]

BENCHMARKS_BY_ID = {b["id"]: b for b in BENCHMARK_SCENARIOS}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def evaluate_benchmark(
    benchmark_id: str,
    parsed_json: Optional[Dict[str, Any]],
    duration_ms: int,
) -> Dict[str, Any]:
    spec = BENCHMARKS_BY_ID[benchmark_id]
    required = spec["required_keys"]
    json_valid = isinstance(parsed_json, dict)
    present_keys = [k for k in required if json_valid and k in parsed_json and parsed_json[k] not in (None, "", [])]
    completeness = round(len(present_keys) / len(required), 3) if required else 0.0

    checks: Dict[str, Any] = {
        "benchmark_id": benchmark_id,
        "json_valid": json_valid,
        "required_keys": required,
        "present_keys": present_keys,
        "field_completeness": completeness,
        "latency_ms": duration_ms,
        "evaluation_type": "deterministic_schema_and_literal_checks",
        "caveat": (
            "Checks verify JSON structure, required keys, and allowed citations/literals only. "
            "Semantic quality is not automatically scored."
        ),
    }

    if json_valid and "expected_substrings" in spec:
        hits = {}
        for k, expected in spec["expected_substrings"].items():
            val = str(parsed_json.get(k, "")).lower()
            hits[k] = expected.lower() in val
        checks["expected_field_matches"] = hits

    if json_valid and "allowed_ids" in spec:
        allowed = set(spec["allowed_ids"])
        raw_cited = parsed_json.get("cited_ids") or []
        cited = [str(x) for x in raw_cited] if isinstance(raw_cited, list) else []
        invalid = [x for x in cited if x not in allowed]
        checks["valid_citations"] = [x for x in cited if x in allowed]
        checks["hallucinated_citations"] = invalid

    if json_valid and "expected_tokens" in spec:
        blob = json.dumps(parsed_json, ensure_ascii=False)
        checks["preserved_tokens"] = {tok: tok in blob for tok in spec["expected_tokens"]}

    return checks


def _save_evidence(settings: Settings, execution_id: str, payload: Dict[str, Any]) -> str:
    settings.evidence_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{execution_id}.json"
    evidence_root = settings.evidence_dir.resolve()
    target = (evidence_root / filename).resolve()
    if evidence_root not in target.parents:
        raise ValueError("Unsafe evidence storage path rejected.")
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return filename


class TokenFactoryService:
    def __init__(
        self,
        settings: Settings,
        exec_repo: ExecutionRepository,
        tf_client: SarvamTokenFactoryClient,
    ) -> None:
        self._settings = settings
        self._exec_repo = exec_repo
        self._tf = tf_client

    def run_single(
        self,
        *,
        model_id: str,
        benchmark_id: str,
        prompt: Optional[str] = None,
        case_id: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 800,
    ) -> Dict[str, Any]:
        if benchmark_id not in BENCHMARKS_BY_ID:
            raise ValueError(f"Unknown benchmark '{benchmark_id}'.")

        is_105b = model_id == self._tf.llm_model
        if not is_105b and model_id not in ALLOWED_TF_MODEL_IDS:
            raise ValueError(
                f"Model '{model_id}' is not in the verified serverless Token Factory catalog."
            )

        spec = BENCHMARKS_BY_ID[benchmark_id]
        user_prompt = (prompt or spec["default_prompt"]).strip()
        if not user_prompt:
            raise ValueError("Prompt must not be blank.")

        product_key = "sarvam_105b" if is_105b else "token_factory"
        result = self._tf.run_benchmark(
            model_id=model_id,
            system_prompt=spec["system_prompt"],
            user_prompt=user_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        execution_id = str(uuid4())
        created_at = _utc_now()
        metrics: Optional[Dict[str, Any]] = None
        output_payload: Optional[Dict[str, Any]] = None
        if result.outcome == "succeeded":
            metrics = evaluate_benchmark(
                benchmark_id,
                result.output.get("parsed_json"),
                result.duration_ms,
            )
            output_payload = {
                **result.output,
                "benchmark_id": benchmark_id,
                "provider": "sarvam" if is_105b else "token_factory_open_weight",
            }

        input_payload = {
            "case_id": case_id,
            "department_id": "token_factory_lab",
            "benchmark_id": benchmark_id,
            "model_id": model_id,
            "prompt": user_prompt,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        evidence_path = _save_evidence(
            self._settings,
            execution_id,
            {
                "execution_id": execution_id,
                "case_id": case_id,
                "department_id": "token_factory_lab",
                "product_key": product_key,
                "model_id": model_id,
                "benchmark_id": benchmark_id,
                "status": result.outcome,
                "input": input_payload,
                "output": output_payload,
                "metrics": metrics,
                "api_request_id": result.api_request_id,
                "http_status": result.http_status,
                "duration_ms": result.duration_ms,
                "warnings": result.warnings,
                "error_code": result.error_code,
                "error_message": result.error_message,
                "created_at": created_at,
            },
        )

        self._exec_repo.save_execution(
            execution_id=execution_id,
            inspection_id=None,
            product_key=product_key,
            model_id=model_id,
            operation=f"benchmark.{benchmark_id}",
            status=result.outcome,
            language_code="hi-IN" if benchmark_id == "indic_understanding" else "en-IN",
            input_ref=f"benchmark:{benchmark_id}",
            input_payload=input_payload,
            output_payload=output_payload,
            metrics=metrics,
            evidence_path=evidence_path,
            http_status=result.http_status,
            api_request_id=result.api_request_id,
            warnings=result.warnings,
            duration_ms=result.duration_ms,
            error_code=result.error_code,
            error_message=result.error_message,
            error_details=result.error_details,
            created_at=created_at,
        )
        saved = self._exec_repo.get_execution(execution_id)
        assert saved is not None
        return saved

    def compare(
        self,
        *,
        model_id: str,
        benchmark_id: str,
        prompt: Optional[str] = None,
        case_id: Optional[str] = None,
        temperature: float = 0.2,
    ) -> Dict[str, Any]:
        if model_id not in ALLOWED_TF_MODEL_IDS:
            raise ValueError(
                f"Comparison target '{model_id}' must be a verified open-weight Token Factory model."
            )
        tf_rec = self.run_single(
            model_id=model_id,
            benchmark_id=benchmark_id,
            prompt=prompt,
            case_id=case_id,
            temperature=temperature,
        )
        s105_rec = self.run_single(
            model_id=self._tf.llm_model,
            benchmark_id=benchmark_id,
            prompt=prompt,
            case_id=case_id,
            temperature=temperature,
        )
        return {
            "benchmark_id": benchmark_id,
            "token_factory_model": tf_rec,
            "sarvam_105b": s105_rec,
            "comparison_note": (
                "Identical prompt and instructions sent to both models. "
                "Single-sample comparison only; do not declare an overall winner."
            ),
        }
