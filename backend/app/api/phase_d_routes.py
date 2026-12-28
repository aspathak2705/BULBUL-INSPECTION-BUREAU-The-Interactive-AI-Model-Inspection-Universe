"""FastAPI routes for Phase D Content Studio (Dubbing API)."""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field

from app.integrations.sarvam.dubbing import DUBBING_SUPPORTED_TARGET_LANGUAGES
from app.services.inspection.dubbing_service import DUBBING_RATE_INR_PER_MIN, DubbingService

phase_d_router = APIRouter(prefix="/api/v1/dubbing")


class CreateDubbingJobRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    inspection_id: str = Field(..., min_length=4, max_length=100)
    target_language_codes: List[str] = Field(..., min_length=1, max_length=5)
    source_language_code: Optional[str] = Field(default=None, max_length=16)
    export_options: List[str] = Field(default_factory=lambda: ["audio"])
    voice_cloning: bool = True
    register_style: Optional[str] = Field(default=None, alias="register", max_length=32)
    pace_preset: Optional[str] = Field(default=None, max_length=16)
    case_id: Optional[str] = Field(default=None, max_length=100)


def _dubbing_svc(request: Request) -> DubbingService:
    return request.app.state.dubbing_service


@phase_d_router.get("/config", tags=["content-studio"])
def get_dubbing_config() -> Dict[str, Any]:
    return {
        "supported_target_languages": DUBBING_SUPPORTED_TARGET_LANGUAGES,
        "rate_inr_per_minute_per_language": DUBBING_RATE_INR_PER_MIN,
        "editor_flow_default": False,
        "pricing_note": (
            "Starter PAYG rate starts at ₹40/min per target language (billed per whole second) "
            "when editor_flow=false. Actual account billing may vary."
        ),
    }


@phase_d_router.get("/sources", tags=["content-studio"])
def list_dubbing_sources(
    limit: int = 25,
    svc: DubbingService = Depends(_dubbing_svc),
) -> List[Dict[str, Any]]:
    bounded = max(1, min(limit, 50))
    return svc.list_eligible_sources(limit=bounded)


@phase_d_router.get("/jobs", tags=["content-studio"])
def list_dubbing_jobs(
    case_id: Optional[str] = None,
    limit: int = 25,
    svc: DubbingService = Depends(_dubbing_svc),
) -> List[Dict[str, Any]]:
    bounded = max(1, min(limit, 50))
    return svc.list_jobs(case_id=case_id, limit=bounded)


@phase_d_router.post("/jobs", tags=["content-studio"])
def create_dubbing_job(
    payload: CreateDubbingJobRequest,
    svc: DubbingService = Depends(_dubbing_svc),
) -> Dict[str, Any]:
    try:
        return svc.create_and_start_from_inspection(
            inspection_id=payload.inspection_id,
            target_language_codes=payload.target_language_codes,
            source_language_code=payload.source_language_code,
            export_options=payload.export_options,
            voice_cloning=payload.voice_cloning,
            register=payload.register_style,
            pace_preset=payload.pace_preset,
            case_id=payload.case_id,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@phase_d_router.get("/jobs/{record_id}", tags=["content-studio"])
def get_dubbing_job(
    record_id: str,
    svc: DubbingService = Depends(_dubbing_svc),
) -> Dict[str, Any]:
    rec = svc.get_job(record_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="Dubbing job not found.")
    return rec


@phase_d_router.post("/jobs/{record_id}/refresh", tags=["content-studio"])
def refresh_dubbing_job(
    record_id: str,
    svc: DubbingService = Depends(_dubbing_svc),
) -> Dict[str, Any]:
    try:
        return svc.refresh_job(record_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@phase_d_router.get("/jobs/{record_id}/exports/{export_id}/audio", tags=["content-studio"])
def get_dubbing_export_audio(
    record_id: str,
    export_id: str,
    svc: DubbingService = Depends(_dubbing_svc),
) -> FileResponse:
    try:
        path, media_type, filename = svc.resolve_export_file(record_id, export_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return FileResponse(path=path, media_type=media_type, filename=filename)
