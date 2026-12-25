"""Sarvam Vision document inspection service (PDF, PNG, JPEG)."""

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

from app.core.config import Settings
from app.integrations.sarvam.vision import SarvamVisionClient
from app.repositories.execution_repo import ExecutionRepository

ALLOWED_DOC_TYPES: Dict[str, str] = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _validate_magic_bytes(ext: str, data: bytes) -> bool:
    if ext == ".pdf":
        return data.startswith(b"%PDF-")
    if ext == ".png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    if ext in (".jpg", ".jpeg"):
        return data.startswith(b"\xff\xd8\xff")
    return False


def extract_usable_phrases(text: str, max_phrases: int = 30) -> List[str]:
    """Extract clean, bounded test phrases (<= 500 chars) suitable for Bulbul input."""
    phrases: List[str] = []
    seen = set()
    for raw_line in (text or "").splitlines():
        line = re.sub(r"^[#*\-\d.\s>]+", "", raw_line).strip()
        line = " ".join(line.split())
        if len(line) < 4 or len(line) > 500:
            continue
        if line in seen:
            continue
        seen.add(line)
        phrases.append(line)
        if len(phrases) >= max_phrases:
            break
    return phrases


def _save_evidence(settings: Settings, execution_id: str, payload: Dict[str, Any]) -> str:
    settings.evidence_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{execution_id}.json"
    evidence_root = settings.evidence_dir.resolve()
    target = (evidence_root / filename).resolve()
    if evidence_root not in target.parents:
        raise ValueError("Unsafe evidence storage path rejected.")
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return filename


class DocumentInspectionService:
    def __init__(
        self,
        settings: Settings,
        exec_repo: ExecutionRepository,
        vision_client: SarvamVisionClient,
    ) -> None:
        self._settings = settings
        self._exec_repo = exec_repo
        self._vision = vision_client

    def inspect_document(
        self,
        *,
        original_filename: str,
        file_bytes: bytes,
        language: str = "en",
        inspection_id: Optional[str] = None,
        case_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        safe_name = Path(original_filename or "upload.pdf").name
        ext = Path(safe_name).suffix.lower()
        if ext not in ALLOWED_DOC_TYPES:
            raise ValueError(
                f"Unsupported file type '{ext}'. Allowed: {sorted(ALLOWED_DOC_TYPES)}."
            )
        if not file_bytes:
            raise ValueError("Uploaded file is empty.")
        if len(file_bytes) > self._settings.max_upload_file_bytes:
            limit_mb = self._settings.max_upload_file_bytes // (1024 * 1024)
            raise ValueError(f"Uploaded file exceeds maximum allowed size of {limit_mb} MB.")
        if not _validate_magic_bytes(ext, file_bytes):
            raise ValueError("File signature does not match declared PDF/PNG/JPEG type.")

        mime_type = ALLOWED_DOC_TYPES[ext]
        sha256 = hashlib.sha256(file_bytes).hexdigest()
        document_id = str(uuid4())
        stored_name = f"{document_id}{ext}"

        self._settings.documents_dir.mkdir(parents=True, exist_ok=True)
        docs_root = self._settings.documents_dir.resolve()
        target_path = (docs_root / stored_name).resolve()
        if docs_root not in target_path.parents:
            raise ValueError("Unsafe document storage path rejected.")
        target_path.write_bytes(file_bytes)

        result = self._vision.parse_document(
            file_bytes=file_bytes,
            filename=safe_name,
            mime_type=mime_type,
            language=language,
            output_format="json",
        )

        execution_id = str(uuid4())
        created_at = _utc_now()
        extracted_text = (
            (result.output.get("extracted_text") or "")
            if result.outcome == "succeeded"
            else ""
        )
        page_count = (
            result.output.get("page_count") if result.outcome == "succeeded" else None
        )
        block_count = (
            result.output.get("block_count") if result.outcome == "succeeded" else None
        )
        extracted_phrases = extract_usable_phrases(extracted_text)
        job_id = result.output.get("job_id") if result.outcome == "succeeded" else None

        # Never report success if Document AI returned empty/null extracted text
        final_status = result.outcome
        final_error_code = result.error_code
        final_error_message = result.error_message
        if final_status == "succeeded" and not extracted_text.strip():
            final_status = "failed"
            final_error_code = "empty_extraction"
            final_error_message = (
                "Sarvam Vision completed the job, but no extractable text was parsed from the result."
            )

        input_payload = {
            "document_id": document_id,
            "case_id": case_id,
            "department_id": "document_intelligence",
            "original_filename": safe_name,
            "mime_type": mime_type,
            "file_size_bytes": len(file_bytes),
            "sha256": sha256,
            "language": language,
            "model": self._vision.model,
        }
        output_payload = (
            {
                **result.output,
                "extracted_phrase_count": len(extracted_phrases),
                "page_count": page_count,
                "block_count": block_count,
            }
            if result.outcome == "succeeded"
            else None
        )

        evidence_path = _save_evidence(
            self._settings,
            execution_id,
            {
                "execution_id": execution_id,
                "case_id": case_id,
                "department_id": "document_intelligence",
                "product_key": "sarvam_vision",
                "model_id": self._vision.model,
                "status": final_status,
                "input": input_payload,
                "output_summary": {
                    "job_id": job_id,
                    "page_count": page_count,
                    "block_count": block_count,
                    "extracted_char_count": len(extracted_text),
                    "extracted_phrase_count": len(extracted_phrases),
                },
                "api_request_id": result.api_request_id,
                "http_status": result.http_status,
                "duration_ms": result.duration_ms,
                "warnings": result.warnings,
                "error_code": final_error_code,
                "error_message": final_error_message,
                "created_at": created_at,
            },
        )

        self._exec_repo.save_execution(
            execution_id=execution_id,
            inspection_id=inspection_id,
            product_key="sarvam_vision",
            model_id=self._vision.model,
            operation="doc_ai.parse",
            status=final_status,
            language_code=language,
            input_ref=f"document:{document_id}",
            input_payload=input_payload,
            output_payload=output_payload,
            metrics={
                "page_count": page_count,
                "block_count": block_count,
                "extracted_char_count": len(extracted_text),
                "extracted_phrase_count": len(extracted_phrases),
            },
            evidence_path=evidence_path,
            http_status=result.http_status,
            api_request_id=result.api_request_id,
            warnings=result.warnings,
            duration_ms=result.duration_ms,
            error_code=final_error_code,
            error_message=final_error_message,
            error_details=result.error_details,
            created_at=created_at,
        )

        self._exec_repo.save_document(
            document_id=document_id,
            inspection_id=inspection_id,
            execution_id=execution_id,
            original_filename=safe_name,
            storage_path=stored_name,
            mime_type=mime_type,
            file_size_bytes=len(file_bytes),
            sha256=sha256,
            job_id=job_id,
            extracted_text=extracted_text or None,
            extracted_phrases=extracted_phrases,
            created_at=created_at,
            case_id=case_id,
            page_count=page_count,
            block_count=block_count,
        )

        doc_rec = self._exec_repo.get_document(document_id)
        exec_rec = self._exec_repo.get_execution(execution_id)
        assert doc_rec is not None and exec_rec is not None
        return {"document": doc_rec, "execution": exec_rec}
