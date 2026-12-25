"""Sarvam 105B evidence analysis service."""

import json
from datetime import datetime, timezone
from typing import Any, Dict, List
from uuid import uuid4

from app.core.config import Settings
from app.integrations.sarvam.token_factory import SarvamTokenFactoryClient
from app.repositories.execution_repo import ExecutionRepository
from app.repositories.inspection_repo import InspectionRepository


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _save_evidence(settings: Settings, execution_id: str, payload: Dict[str, Any]) -> str:
    settings.evidence_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{execution_id}.json"
    evidence_root = settings.evidence_dir.resolve()
    target = (evidence_root / filename).resolve()
    if evidence_root not in target.parents:
        raise ValueError("Unsafe evidence storage path rejected.")
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return filename


def build_evidence_bundle(
    inspection: Dict[str, Any],
    executions: List[Dict[str, Any]],
) -> tuple[Dict[str, Any], List[str]]:
    """Build a bounded, fact-only evidence bundle for analysis or classification."""
    allowed_ids: List[str] = [inspection["id"]]
    related_items: List[Dict[str, Any]] = []
    for rec in executions:
        if rec["product_key"] in ("sarvam_105b", "sarvam_prism"):
            continue
        allowed_ids.append(rec["id"])
        item: Dict[str, Any] = {
            "execution_id": rec["id"],
            "product_key": rec["product_key"],
            "model_id": rec["model_id"],
            "operation": rec["operation"],
            "status": rec["status"],
            "language_code": rec["language_code"],
            "duration_ms": rec["duration_ms"],
            "http_status": rec["http_status"],
            "api_request_id": rec["api_request_id"],
            "error_code": rec["error_code"],
            "warnings": rec["warnings"],
        }
        if rec.get("metrics"):
            item["metrics"] = rec["metrics"]
        if rec.get("output_payload"):
            out = rec["output_payload"]
            if "transcript" in out:
                item["transcript"] = out["transcript"]
            if "translated_text" in out:
                item["translated_text"] = out["translated_text"]
        related_items.append(item)

    bundle: Dict[str, Any] = {
        "inspection_id": inspection["id"],
        "bulbul_model": inspection["model"],
        "bulbul_status": inspection["status"],
        "original_text": inspection["text"],
        "language_code": inspection["target_language_code"],
        "speaker": inspection["speaker"],
        "bulbul_request_id": inspection["api_request_id"],
        "bulbul_duration_ms": (
            inspection["api_metadata"]["duration_ms"]
            if inspection.get("api_metadata")
            else None
        ),
        "bulbul_http_status": (
            inspection["api_metadata"]["http_status"]
            if inspection.get("api_metadata")
            else None
        ),
        "bulbul_error_code": inspection["error_code"],
        "audio_artifact_bytes": (
            inspection["audio_artifact"]["file_size_bytes"]
            if inspection.get("audio_artifact")
            else None
        ),
        "related_executions": related_items,
    }
    return bundle, allowed_ids


class EvidenceAnalysisService:
    def __init__(
        self,
        settings: Settings,
        inspection_repo: InspectionRepository,
        exec_repo: ExecutionRepository,
        token_factory: SarvamTokenFactoryClient,
    ) -> None:
        self._settings = settings
        self._inspections = inspection_repo
        self._exec_repo = exec_repo
        self._tf = token_factory

    def analyze_inspection(self, inspection_id: str) -> Dict[str, Any]:
        inspection = self._inspections.get_inspection(inspection_id)
        if inspection is None:
            raise LookupError("Inspection record not found.")

        related = self._exec_repo.list_executions(inspection_id=inspection_id, limit=20)
        bundle, allowed_ids = build_evidence_bundle(inspection, related)

        result = self._tf.analyze_evidence(
            evidence_bundle=bundle,
            allowed_evidence_ids=allowed_ids,
        )

        execution_id = str(uuid4())
        created_at = _utc_now()
        input_payload = {
            "inspection_id": inspection_id,
            "allowed_evidence_ids": allowed_ids,
            "related_execution_count": len(bundle["related_executions"]),
        }
        output_payload = result.output if result.outcome == "succeeded" else None

        evidence_path = _save_evidence(
            self._settings,
            execution_id,
            {
                "execution_id": execution_id,
                "product_key": "sarvam_105b",
                "model_id": self._tf.llm_model,
                "status": result.outcome,
                "input": input_payload,
                "evidence_bundle": bundle,
                "output": output_payload,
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
            inspection_id=inspection_id,
            product_key="sarvam_105b",
            model_id=self._tf.llm_model,
            operation="evidence_analysis",
            status=result.outcome,
            language_code=inspection["target_language_code"],
            input_ref=f"inspection:{inspection_id}",
            input_payload=input_payload,
            output_payload=output_payload,
            metrics=None,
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
