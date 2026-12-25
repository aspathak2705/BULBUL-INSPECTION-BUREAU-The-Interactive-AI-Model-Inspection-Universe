"""Stage 3 department inspection orchestration reusing SarvamBulbulClient."""

import io
import wave
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from uuid import uuid4

from app.core.config import Settings
from app.integrations.sarvam.client import SarvamBulbulClient
from app.models.bulbul_catalog import CODEC_MIME_TYPES
from app.repositories.case_repo import CaseRepository
from app.repositories.inspection_repo import InspectionRepository
from app.schemas.cases import CaseCreateRequest, DepartmentId, DepartmentInspectionRequest
from app.schemas.inspection import InspectionRecordResponse
from app.services.inspection_service import InspectionService


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _measure_wav_bytes(audio_bytes: bytes) -> Dict[str, Any]:
    """Read objective acoustic container metadata directly from real WAV bytes."""
    try:
        with wave.open(io.BytesIO(audio_bytes), "rb") as wf:
            frames = wf.getnframes()
            rate = wf.getframerate()
            channels = wf.getnchannels()
            sample_width = wf.getsampwidth()
            duration = round(frames / float(rate), 3) if rate > 0 else None
            return {
                "container_valid": True,
                "channels": channels,
                "sample_rate_hz": rate,
                "sample_width_bytes": sample_width,
                "duration_seconds": duration,
                "file_size_bytes": len(audio_bytes),
            }
    except (wave.Error, EOFError, ValueError):
        return {
            "container_valid": False,
            "file_size_bytes": len(audio_bytes),
        }


def _build_department_evaluation(
    *,
    department_id: DepartmentId,
    request: DepartmentInspectionRequest,
    audio_bytes: Optional[bytes],
    outcome: str,
    duration_ms: int,
) -> Dict[str, Any]:
    measured_audio: Dict[str, Any] = (
        _measure_wav_bytes(audio_bytes)
        if audio_bytes and request.output_audio_codec == "wav"
        else {"file_size_bytes": len(audio_bytes) if audio_bytes else 0}
    )

    if department_id == "bulbul_breaker":
        return {
            "department_id": department_id,
            "scenario_id": request.scenario_id or "custom_input",
            "input_stats": {
                "char_count": len(request.text),
                "word_count": len(request.text.split()),
                "digit_count": sum(1 for c in request.text if c.isdigit()),
                "punctuation_count": sum(
                    1 for c in request.text if not c.isalnum() and not c.isspace()
                ),
            },
            "execution_outcome": outcome,
            "api_latency_ms": duration_ms,
            "measured_audio": measured_audio,
            "validation_note": (
                "Factual container and latency checks only. Pronunciation and intelligibility "
                "are not automatically scored without independent ASR or human review."
            ),
        }

    if department_id == "emotionos":
        return {
            "department_id": department_id,
            "intended_emotion": request.intended_emotion or "neutral",
            "emotion_tag_sent": None,
            "emotion_validation_status": "not_independently_validated",
            "execution_outcome": outcome,
            "api_latency_ms": duration_ms,
            "measured_audio": measured_audio,
            "validation_note": (
                "Bulbul V4 Pro generated audio without an automated emotion classifier. "
                "Do not treat generation success as proof that the intended emotion is conveyed."
            ),
        }

    # prosody_studio
    return {
        "department_id": department_id,
        "requested_parameters": {
            "pace": request.pace,
            "pitch": request.pitch,
            "loudness": request.loudness,
            "temperature": request.temperature,
            "speech_sample_rate": request.speech_sample_rate,
        },
        "measured_audio": measured_audio,
        "prosody_validation_status": "requested_only_not_acoustically_measured",
        "execution_outcome": outcome,
        "api_latency_ms": duration_ms,
        "validation_note": (
            "Requested pace/pitch/loudness parameters are kept strictly separate from "
            "measured WAV container metadata (duration, sample rate, size)."
        ),
    }


class DepartmentInspectionService:
    def __init__(
        self,
        settings: Settings,
        case_repo: CaseRepository,
        inspection_repo: InspectionRepository,
        inspection_service: InspectionService,
        sarvam_client: SarvamBulbulClient,
    ) -> None:
        self._settings = settings
        self._cases = case_repo
        self._inspections = inspection_repo
        self._inspection_service = inspection_service
        self._sarvam = sarvam_client

    def create_case(self, payload: CaseCreateRequest) -> Dict[str, Any]:
        case_id = str(uuid4())
        now = _utc_now()
        self._cases.create_case(
            case_id=case_id,
            title=payload.title,
            description=payload.description,
            model=payload.model,
            status="registered",
            created_at=now,
        )
        created = self._cases.get_case(case_id)
        assert created is not None
        return created

    def run_department_inspection(
        self,
        *,
        department_id: DepartmentId,
        request: DepartmentInspectionRequest,
    ) -> InspectionRecordResponse:
        case = self._cases.get_case(request.case_id)
        if case is None:
            raise LookupError(f"Case '{request.case_id}' not found.")

        model_id = case["model"]
        inspection_id = str(uuid4())
        metadata_id = str(uuid4())
        created_at = _utc_now()

        generation_settings: Dict[str, Any] = {
            "speech_sample_rate": request.speech_sample_rate,
            "output_audio_codec": request.output_audio_codec,
        }
        if request.pace is not None:
            generation_settings["pace"] = request.pace
        if request.pitch is not None:
            generation_settings["pitch"] = request.pitch
        if request.loudness is not None:
            generation_settings["loudness"] = request.loudness
        if request.temperature is not None:
            generation_settings["temperature"] = request.temperature

        result = self._sarvam.synthesize(
            text=request.text,
            target_language_code=request.target_language_code,
            speaker=request.speaker,
            speech_sample_rate=request.speech_sample_rate,
            output_audio_codec=request.output_audio_codec,
            pace=request.pace,
            pitch=request.pitch,
            loudness=request.loudness,
            temperature=request.temperature,
            model_override=model_id,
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

        evaluation = _build_department_evaluation(
            department_id=department_id,
            request=request,
            audio_bytes=result.audio_bytes if result.outcome == "succeeded" else None,
            outcome=result.outcome,
            duration_ms=result.duration_ms,
        )

        self._inspections.save_inspection(
            inspection_id=inspection_id,
            model=model_id,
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
            case_id=case["id"],
            department_id=department_id,
            evaluation=evaluation,
        )

        new_status = "in_progress" if result.outcome == "succeeded" else case["status"]
        if case["status"] == "registered" and result.outcome == "failed":
            new_status = "failed"
        self._cases.update_status(case["id"], new_status, _utc_now())

        record = self._inspection_service.get_inspection(inspection_id)
        assert record is not None
        return record
