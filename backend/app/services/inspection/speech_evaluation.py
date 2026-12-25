"""Saaras V4 speech evaluation service (STT verification of Bulbul audio)."""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

from app.core.config import Settings
from app.integrations.sarvam.saaras import SarvamSaarasClient
from app.repositories.execution_repo import ExecutionRepository
from app.repositories.inspection_repo import InspectionRepository
from app.services.inspection.text_metrics import compute_text_discrepancy


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _persist_evidence_file(settings: Settings, execution_id: str, payload: Dict[str, Any]) -> str:
    settings.evidence_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{execution_id}.json"
    evidence_root = settings.evidence_dir.resolve()
    target = (evidence_root / filename).resolve()
    if evidence_root not in target.parents:
        raise ValueError("Unsafe evidence storage path rejected.")
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return filename


class SpeechEvaluationService:
    def __init__(
        self,
        settings: Settings,
        inspection_repo: InspectionRepository,
        exec_repo: ExecutionRepository,
        saaras_client: SarvamSaarasClient,
    ) -> None:
        self._settings = settings
        self._inspections = inspection_repo
        self._exec_repo = exec_repo
        self._saaras = saaras_client

    def evaluate_inspection_audio(
        self,
        *,
        inspection_id: str,
        mode: str = "transcribe",
        language_code: Optional[str] = None,
        keyterms: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        inspection = self._inspections.get_inspection(inspection_id)
        if inspection is None:
            raise LookupError("Inspection record not found.")

        artifact = inspection.get("audio_artifact")
        if artifact is None or inspection["status"] != "succeeded":
            raise ValueError(
                "Inspection has no succeeded Bulbul audio artifact available for Saaras transcription."
            )

        audio_root = self._settings.audio_dir.resolve()
        filename = Path(artifact["storage_path"]).name
        file_path = (audio_root / filename).resolve()
        if audio_root not in file_path.parents or not file_path.is_file():
            raise FileNotFoundError("Stored Bulbul audio file could not be found on disk.")

        audio_bytes = file_path.read_bytes()
        effective_lang = language_code or inspection["target_language_code"] or "unknown"

        result = self._saaras.transcribe(
            audio_bytes=audio_bytes,
            filename=filename,
            mime_type=artifact["mime_type"],
            mode=mode,
            language_code=effective_lang,
            keyterms=keyterms,
        )

        execution_id = str(uuid4())
        created_at = _utc_now()
        metrics: Optional[Dict[str, Any]] = None
        output_payload: Optional[Dict[str, Any]] = None
        if result.outcome == "succeeded":
            transcript = result.output.get("transcript", "")
            metrics = compute_text_discrepancy(inspection["text"], transcript)
            output_payload = {
                **result.output,
                "original_text": inspection["text"],
            }

        input_payload = {
            "inspection_id": inspection_id,
            "audio_artifact_id": artifact["id"],
            "audio_filename": filename,
            "mode": mode,
            "language_code": effective_lang,
            "original_text": inspection["text"],
        }
        evidence_path = _persist_evidence_file(
            self._settings,
            execution_id,
            {
                "execution_id": execution_id,
                "product_key": "saaras",
                "model_id": self._saaras.model,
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
            inspection_id=inspection_id,
            product_key="saaras",
            model_id=self._saaras.model,
            operation=f"speech_to_text.{mode}",
            status=result.outcome,
            language_code=effective_lang,
            input_ref=f"audio:{artifact['id']}",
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
