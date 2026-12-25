"""Business logic orchestrating Bulbul V4 Pro inspections and evidence storage."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

from app.core.config import Settings
from app.integrations.sarvam.client import SarvamBulbulClient
from app.models.bulbul_catalog import CODEC_MIME_TYPES
from app.repositories.inspection_repo import InspectionRepository
from app.schemas.inspection import (
    ApiMetadataResponse,
    AudioArtifactResponse,
    BulbulGenerateRequest,
    InspectionRecordResponse,
    IntegrationStatusResponse,
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class InspectionService:
    def __init__(
        self,
        settings: Settings,
        repo: InspectionRepository,
        sarvam_client: SarvamBulbulClient,
    ) -> None:
        self._settings = settings
        self._repo = repo
        self._sarvam = sarvam_client

    def get_integration_status(self) -> IntegrationStatusResponse:
        model = self._sarvam.model
        if not self._sarvam.has_credentials:
            return IntegrationStatusResponse(
                model=model,
                status="credentials_missing",
                credentials_configured=False,
                pro_access_verified=False,
                message="SARVAM_API_KEY is not configured on the backend server.",
            )

        latest = self._repo.get_latest_by_model(model)
        if latest is None:
            return IntegrationStatusResponse(
                model=model,
                status="configured_unverified",
                credentials_configured=True,
                pro_access_verified=False,
                message="Credentials are configured, but Pro access has not been verified by a real generation yet.",
            )

        if latest["status"] == "succeeded":
            return IntegrationStatusResponse(
                model=model,
                status="verified",
                credentials_configured=True,
                pro_access_verified=True,
                message="Verified by a successful real Bulbul V4 Pro generation.",
                last_http_status=latest["http_status"],
                last_request_id=latest["api_request_id"],
                last_checked_at=latest["created_at"],
            )

        if latest["error_code"] in ("pro_access_restricted", "auth_failed"):
            return IntegrationStatusResponse(
                model=model,
                status="access_restricted",
                credentials_configured=True,
                pro_access_verified=False,
                message=latest["error_message"] or "Account access is restricted.",
                last_http_status=latest["http_status"],
                last_request_id=latest["api_request_id"],
                last_checked_at=latest["created_at"],
            )

        return IntegrationStatusResponse(
            model=model,
            status="unavailable",
            credentials_configured=True,
            pro_access_verified=False,
            message=latest["error_message"] or "Last real Bulbul V4 Pro attempt failed.",
            last_http_status=latest["http_status"],
            last_request_id=latest["api_request_id"],
            last_checked_at=latest["created_at"],
        )

    def run_bulbul_generation(
        self, request: BulbulGenerateRequest
    ) -> InspectionRecordResponse:
        inspection_id = str(uuid4())
        metadata_id = str(uuid4())
        created_at = _utc_now_iso()

        generation_settings: Dict[str, Any] = {
            "speech_sample_rate": request.speech_sample_rate,
            "output_audio_codec": request.output_audio_codec,
        }
        if request.pace is not None:
            generation_settings["pace"] = request.pace

        result = self._sarvam.synthesize(
            text=request.text,
            target_language_code=request.target_language_code,
            speaker=request.speaker,
            speech_sample_rate=request.speech_sample_rate,
            output_audio_codec=request.output_audio_codec,
            pace=request.pace,
        )

        artifact_payload: Optional[Dict[str, Any]] = None
        if result.outcome == "succeeded" and result.audio_bytes:
            self._settings.audio_dir.mkdir(parents=True, exist_ok=True)
            ext = request.output_audio_codec
            filename = f"{inspection_id}.{ext}"
            target_path = (self._settings.audio_dir / filename).resolve()
            audio_root = self._settings.audio_dir.resolve()
            if audio_root not in target_path.parents:
                raise ValueError("Unsafe audio storage path rejected.")
            target_path.write_bytes(result.audio_bytes)

            artifact_payload = {
                "id": str(uuid4()),
                "storage_path": filename,
                "mime_type": CODEC_MIME_TYPES[ext],
                "file_size_bytes": len(result.audio_bytes),
            }

        self._repo.save_inspection(
            inspection_id=inspection_id,
            model=self._sarvam.model,
            status=result.outcome,
            text=request.text,
            target_language_code=request.target_language_code,
            speaker=request.speaker,
            generation_settings=generation_settings,
            api_request_id=result.api_request_id,
            error_code=result.error_code,
            error_message=result.error_message,
            created_at=created_at,
            metadata_id=metadata_id,
            http_status=result.http_status,
            warnings=result.warnings,
            response_metadata=result.response_metadata,
            duration_ms=result.duration_ms,
            error_details=result.error_details,
            artifact=artifact_payload,
        )

        record = self._repo.get_inspection(inspection_id)
        assert record is not None
        return self._to_response(record)

    def get_inspection(self, inspection_id: str) -> Optional[InspectionRecordResponse]:
        record = self._repo.get_inspection(inspection_id)
        if record is None:
            return None
        return self._to_response(record)

    def list_inspections(self, limit: int = 20) -> List[InspectionRecordResponse]:
        return [self._to_response(r) for r in self._repo.list_inspections(limit=limit)]

    def resolve_audio_file(self, inspection_id: str) -> Optional[tuple[Path, str]]:
        artifact = self._repo.get_audio_artifact(inspection_id)
        if artifact is None:
            return None
        filename = Path(artifact["storage_path"]).name
        audio_root = self._settings.audio_dir.resolve()
        file_path = (audio_root / filename).resolve()
        if audio_root not in file_path.parents or not file_path.is_file():
            return None
        return file_path, artifact["mime_type"]

    def _to_response(self, record: Dict[str, Any]) -> InspectionRecordResponse:
        art = record["audio_artifact"]
        meta = record["api_metadata"]
        return InspectionRecordResponse(
            id=record["id"],
            model=record["model"],
            status=record["status"],
            text=record["text"],
            target_language_code=record["target_language_code"],
            speaker=record["speaker"],
            generation_settings=record["generation_settings"],
            api_request_id=record["api_request_id"],
            error_code=record["error_code"],
            error_message=record["error_message"],
            created_at=record["created_at"],
            case_id=record.get("case_id"),
            department_id=record.get("department_id"),
            evaluation=record.get("evaluation"),
            audio_artifact=(
                AudioArtifactResponse(
                    id=art["id"],
                    inspection_id=art["inspection_id"],
                    mime_type=art["mime_type"],
                    file_size_bytes=art["file_size_bytes"],
                    audio_url=f"/api/v1/inspections/{art['inspection_id']}/audio",
                    created_at=art["created_at"],
                )
                if art is not None
                else None
            ),
            api_metadata=(
                ApiMetadataResponse(**meta) if meta is not None else None
            ),
        )
