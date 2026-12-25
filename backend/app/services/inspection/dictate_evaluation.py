"""Phase B Dictate Division evaluation service."""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional
from uuid import uuid4

from app.core.config import Settings
from app.integrations.sarvam.dictate import SarvamDictateClient
from app.repositories.execution_repo import ExecutionRepository
from app.repositories.inspection_repo import InspectionRepository
from app.services.inspection.text_metrics import compute_text_discrepancy

ALLOWED_AUDIO_EXTS: Dict[str, str] = {
    ".wav": "audio/wav",
    ".mp3": "audio/mpeg",
    ".m4a": "audio/mp4",
    ".ogg": "audio/ogg",
    ".flac": "audio/flac",
    ".webm": "audio/webm",
}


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


class DictateEvaluationService:
    def __init__(
        self,
        settings: Settings,
        inspection_repo: InspectionRepository,
        exec_repo: ExecutionRepository,
        dictate_client: SarvamDictateClient,
    ) -> None:
        self._settings = settings
        self._inspections = inspection_repo
        self._exec_repo = exec_repo
        self._dictate = dictate_client

    def dictate_inspection_audio(
        self,
        *,
        inspection_id: str,
        language_code: Optional[str] = None,
        case_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        inspection = self._inspections.get_inspection(inspection_id)
        if inspection is None:
            raise LookupError("Inspection record not found.")

        artifact = inspection.get("audio_artifact")
        if artifact is None or inspection["status"] != "succeeded":
            raise ValueError(
                "Inspection has no succeeded Bulbul audio artifact available for Dictate."
            )

        audio_root = self._settings.audio_dir.resolve()
        filename = Path(artifact["storage_path"]).name
        file_path = (audio_root / filename).resolve()
        if audio_root not in file_path.parents or not file_path.is_file():
            raise FileNotFoundError("Stored Bulbul audio file could not be found on disk.")

        audio_bytes = file_path.read_bytes()
        effective_lang = language_code or inspection["target_language_code"]
        effective_case_id = case_id or inspection.get("case_id")

        result = self._dictate.transcribe(
            audio_bytes=audio_bytes,
            filename=filename,
            mime_type=artifact["mime_type"],
            language_code=effective_lang,
        )

        # Look up matching Saaras execution for side-by-side comparison if available
        saaras_match: Optional[Dict[str, Any]] = None
        for rec in self._exec_repo.list_executions(
            product_key="saaras", inspection_id=inspection_id, limit=5
        ):
            if rec["status"] == "succeeded" and rec.get("output_payload"):
                saaras_match = rec
                break

        execution_id = str(uuid4())
        created_at = _utc_now()
        metrics: Optional[Dict[str, Any]] = None
        output_payload: Optional[Dict[str, Any]] = None
        actual_model = (
            result.output.get("model") if result.outcome == "succeeded" else "dictate-v2"
        )

        if result.outcome == "succeeded":
            dictate_text = result.output.get("text") or ""
            metrics = compute_text_discrepancy(inspection["text"], dictate_text)
            comparison: Optional[Dict[str, Any]] = None
            if saaras_match:
                saaras_metrics = saaras_match.get("metrics") or {}
                saaras_transcript = saaras_match["output_payload"].get("transcript") or ""
                comparison = {
                    "saaras_execution_id": saaras_match["id"],
                    "saaras_transcript": saaras_transcript,
                    "saaras_wer": saaras_metrics.get("wer"),
                    "saaras_cer": saaras_metrics.get("cer"),
                    "saaras_duration_ms": saaras_match["duration_ms"],
                    "dictate_text": dictate_text,
                    "dictate_wer": metrics.get("wer"),
                    "dictate_cer": metrics.get("cer"),
                    "dictate_duration_ms": result.duration_ms,
                    "exact_agreement_normalized": (
                        metrics.get("normalized_hypothesis")
                        == saaras_metrics.get("normalized_hypothesis")
                    ),
                    "comparison_note": (
                        "Descriptive comparison on a single sample only. "
                        "Do not conclude overall model superiority from one clip."
                    ),
                }
            output_payload = {
                **result.output,
                "original_text": inspection["text"],
                "saaras_comparison": comparison,
            }

        input_payload = {
            "inspection_id": inspection_id,
            "case_id": effective_case_id,
            "department_id": "dictate_division",
            "audio_artifact_id": artifact["id"],
            "audio_filename": filename,
            "language_code": effective_lang,
            "original_text": inspection["text"],
        }

        evidence_path = _save_evidence(
            self._settings,
            execution_id,
            {
                "execution_id": execution_id,
                "case_id": effective_case_id,
                "department_id": "dictate_division",
                "product_key": "dictate",
                "model_id": actual_model,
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
            product_key="dictate",
            model_id=actual_model,
            operation="dictate.transcribe",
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

    def dictate_uploaded_audio(
        self,
        *,
        original_filename: str,
        file_bytes: bytes,
        language_code: Optional[str] = None,
        case_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        safe_name = Path(original_filename or "audio.wav").name
        ext = Path(safe_name).suffix.lower()
        if ext not in ALLOWED_AUDIO_EXTS:
            raise ValueError(
                f"Unsupported audio type '{ext}'. Allowed: {sorted(ALLOWED_AUDIO_EXTS)}."
            )
        if not file_bytes:
            raise ValueError("Uploaded audio file is empty.")
        if len(file_bytes) > self._settings.max_upload_file_bytes:
            limit_mb = self._settings.max_upload_file_bytes // (1024 * 1024)
            raise ValueError(f"Uploaded audio exceeds maximum size of {limit_mb} MB.")

        mime_type = ALLOWED_AUDIO_EXTS[ext]
        result = self._dictate.transcribe(
            audio_bytes=file_bytes,
            filename=safe_name,
            mime_type=mime_type,
            language_code=language_code,
        )

        execution_id = str(uuid4())
        created_at = _utc_now()
        actual_model = (
            result.output.get("model") if result.outcome == "succeeded" else "dictate-v2"
        )
        input_payload = {
            "case_id": case_id,
            "department_id": "dictate_division",
            "original_filename": safe_name,
            "mime_type": mime_type,
            "file_size_bytes": len(file_bytes),
            "language_code": language_code,
            "reference_text_available": False,
        }
        output_payload = result.output if result.outcome == "succeeded" else None

        evidence_path = _save_evidence(
            self._settings,
            execution_id,
            {
                "execution_id": execution_id,
                "case_id": case_id,
                "department_id": "dictate_division",
                "product_key": "dictate",
                "model_id": actual_model,
                "status": result.outcome,
                "input": input_payload,
                "output": output_payload,
                "metrics": None,
                "note": "No ground-truth reference text provided; WER/CER intentionally omitted.",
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
            product_key="dictate",
            model_id=actual_model,
            operation="dictate.upload",
            status=result.outcome,
            language_code=language_code,
            input_ref=f"upload:{safe_name}",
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
