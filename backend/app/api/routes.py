"""FastAPI route definitions for Day 1 Bureau backend."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse

from app.schemas.inspection import (
    BulbulGenerateRequest,
    HealthResponse,
    InspectionRecordResponse,
    IntegrationStatusResponse,
)
from app.services.inspection_service import InspectionService

router = APIRouter()


def get_inspection_service(request: Request) -> InspectionService:
    return request.app.state.inspection_service


@router.get("/health", response_model=HealthResponse, tags=["system"])
def health(request: Request) -> HealthResponse:
    settings = request.app.state.settings
    return HealthResponse(
        status="ok",
        service="sarvam-ai-inspection-bureau",
        database_ready=settings.sqlite_path.exists(),
        storage_ready=settings.audio_dir.exists(),
    )


@router.get("/ready", tags=["system"])
def readiness(request: Request) -> dict:
    """Production readiness probe (never exposes secrets, paths, or stack traces)."""
    from app.core.database import connect_db

    settings = request.app.state.settings
    db_ok = False
    try:
        with connect_db(settings.sqlite_path, settings.sqlite_busy_timeout_ms) as conn:
            conn.execute("SELECT 1").fetchone()
        db_ok = True
    except Exception:
        db_ok = False

    storage_mode = (settings.artifact_storage_backend or "local").strip().lower()
    if storage_mode == "supabase":
        storage_ok = bool(
            settings.supabase_url.strip().startswith("https://")
            and settings.supabase_service_role_key.strip()
        )
    else:
        storage_ok = settings.storage_root.exists()

    dep_mode = (settings.deployment_mode or "local").strip().lower()
    ready = db_ok and storage_ok
    return {
        "status": "ready" if ready else "degraded",
        "environment": settings.environment,
        "deployment_mode": dep_mode,
        "ephemeral_database": dep_mode == "demo",
        "database_ready": db_ok,
        "storage_backend": storage_mode,
        "storage_configured": storage_ok,
        "sarvam_key_configured": settings.has_sarvam_key,
    }


@router.get(
    "/api/v1/integrations/sarvam/bulbul/status",
    response_model=IntegrationStatusResponse,
    tags=["integrations"],
)
def bulbul_status(
    service: InspectionService = Depends(get_inspection_service),
) -> IntegrationStatusResponse:
    return service.get_integration_status()


@router.post(
    "/api/v1/inspections/bulbul/generate",
    response_model=InspectionRecordResponse,
    tags=["inspections"],
)
def generate_bulbul(
    payload: BulbulGenerateRequest,
    service: InspectionService = Depends(get_inspection_service),
) -> InspectionRecordResponse:
    return service.run_bulbul_generation(payload)


@router.get(
    "/api/v1/inspections",
    response_model=List[InspectionRecordResponse],
    tags=["inspections"],
)
def list_inspections(
    limit: int = Query(default=20, ge=1, le=100),
    service: InspectionService = Depends(get_inspection_service),
) -> List[InspectionRecordResponse]:
    return service.list_inspections(limit=limit)


@router.get(
    "/api/v1/inspections/{inspection_id}",
    response_model=InspectionRecordResponse,
    tags=["inspections"],
)
def get_inspection(
    inspection_id: str,
    service: InspectionService = Depends(get_inspection_service),
) -> InspectionRecordResponse:
    record = service.get_inspection(inspection_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Inspection record not found.")
    return record


@router.get(
    "/api/v1/inspections/{inspection_id}/audio",
    tags=["inspections"],
)
def get_inspection_audio(
    inspection_id: str,
    service: InspectionService = Depends(get_inspection_service),
) -> FileResponse:
    resolved = service.resolve_audio_file(inspection_id)
    if resolved is None:
        raise HTTPException(status_code=404, detail="Audio artifact not found.")
    file_path, mime_type = resolved
    return FileResponse(
        path=file_path,
        media_type=mime_type,
        filename=file_path.name,
        content_disposition_type="inline",
    )
