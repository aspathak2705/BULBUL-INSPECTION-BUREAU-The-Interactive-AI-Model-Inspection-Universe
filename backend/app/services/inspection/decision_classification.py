"""Sarvam Prism structured decision classification service."""

import json
from datetime import datetime, timezone
from typing import Any, Dict
from uuid import uuid4

from app.core.config import Settings
from app.integrations.sarvam.token_factory import SarvamTokenFactoryClient
from app.repositories.execution_repo import ExecutionRepository
from app.repositories.inspection_repo import InspectionRepository
from app.services.inspection.evidence_analysis import build_evidence_bundle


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


class DecisionClassificationService:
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

    def classify_inspection(self, inspection_id: str) -> Dict[str, Any]:
        inspection = self._inspections.get_inspection(inspection_id)
        if inspection is None:
            raise LookupError("Inspection record not found.")

        related = self._exec_repo.list_executions(inspection_id=inspection_id, limit=20)
        bundle, allowed_ids = build_evidence_bundle(inspection, related)

        result = self._tf.classify_inspection(evidence_state=bundle)

        execution_id = str(uuid4())
        created_at = _utc_now()
        input_payload = {
            "inspection_id": inspection_id,
            "input_evidence_ids": allowed_ids,
        }
        output_payload = result.output if result.outcome == "succeeded" else None

        evidence_path = _save_evidence(
            self._settings,
            execution_id,
            {
                "execution_id": execution_id,
                "product_key": "sarvam_prism",
                "model_id": self._tf.prism_model,
                "status": result.outcome,
                "input": input_payload,
                "evidence_state": bundle,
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
            product_key="sarvam_prism",
            model_id=self._tf.prism_model,
            operation="decisions.classify",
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
