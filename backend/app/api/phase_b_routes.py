"""FastAPI routes for Phase B Dictate Division."""

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel, Field

from app.schemas.day2 import ProductExecutionResponse
from app.services.inspection.dictate_evaluation import DictateEvaluationService

phase_b_router = APIRouter(prefix="/api/v1")


class DictateInspectionRequest(BaseModel):
    language_code: Optional[str] = Field(default=None, max_length=16)
    case_id: Optional[str] = Field(default=None, max_length=100)


def _dictate_svc(request: Request) -> DictateEvaluationService:
    return request.app.state.dictate_service


@phase_b_router.post(
    "/inspections/{inspection_id}/dictate",
    response_model=ProductExecutionResponse,
    tags=["dictate"],
)
def dictate_inspection_audio(
    inspection_id: str,
    payload: DictateInspectionRequest,
    svc: DictateEvaluationService = Depends(_dictate_svc),
) -> ProductExecutionResponse:
    try:
        rec = svc.dictate_inspection_audio(
            inspection_id=inspection_id,
            language_code=payload.language_code,
            case_id=payload.case_id,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ProductExecutionResponse(**rec)


@phase_b_router.post(
    "/dictate/upload",
    response_model=ProductExecutionResponse,
    tags=["dictate"],
)
async def dictate_upload_audio(
    request: Request,
    file: UploadFile = File(...),
    language_code: Optional[str] = Form(default=None),
    case_id: Optional[str] = Form(default=None),
    svc: DictateEvaluationService = Depends(_dictate_svc),
) -> ProductExecutionResponse:
    max_bytes = request.app.state.settings.max_upload_file_bytes
    file_bytes = await file.read(max_bytes + 1)
    if len(file_bytes) > max_bytes:
        limit_mb = max_bytes // (1024 * 1024)
        raise HTTPException(
            status_code=413,
            detail=f"Uploaded audio exceeds maximum allowed size of {limit_mb} MB.",
        )
    try:
        rec = svc.dictate_uploaded_audio(
            original_filename=file.filename or "upload.wav",
            file_bytes=file_bytes,
            language_code=language_code or None,
            case_id=case_id or None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ProductExecutionResponse(**rec)
