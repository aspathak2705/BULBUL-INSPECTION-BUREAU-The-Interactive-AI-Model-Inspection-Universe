"""FastAPI routes for Day 2 multi-product Sarvam inspection engine."""

from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse

from app.integrations.sarvam.catalog import (
    CONTROLLED_TRANSLATION_TEST_CASES,
    SARVAM_PRODUCT_CATALOG,
)
from app.repositories.execution_repo import ExecutionRepository
from app.schemas.day2 import (
    CatalogProductResponse,
    DocumentArtifactResponse,
    DocumentInspectResponse,
    ProductExecutionResponse,
    SaarasTranscribeRequest,
    TranslationCompareResponse,
    TranslationRequest,
    TranslationTestCase,
)
from app.services.inspection.decision_classification import DecisionClassificationService
from app.services.inspection.document_inspection import DocumentInspectionService
from app.services.inspection.evidence_analysis import EvidenceAnalysisService
from app.services.inspection.speech_evaluation import SpeechEvaluationService
from app.services.inspection.translation_evaluation import TranslationEvaluationService

day2_router = APIRouter(prefix="/api/v1")


def _exec_repo(request: Request) -> ExecutionRepository:
    return request.app.state.execution_repo


def _speech_svc(request: Request) -> SpeechEvaluationService:
    return request.app.state.speech_service


def _trans_svc(request: Request) -> TranslationEvaluationService:
    return request.app.state.translation_service


def _analysis_svc(request: Request) -> EvidenceAnalysisService:
    return request.app.state.analysis_service


def _prism_svc(request: Request) -> DecisionClassificationService:
    return request.app.state.prism_service


def _vision_svc(request: Request) -> DocumentInspectionService:
    return request.app.state.vision_service


@day2_router.get(
    "/catalog/products",
    response_model=List[CatalogProductResponse],
    tags=["catalog"],
)
def get_product_catalog(
    repo: ExecutionRepository = Depends(_exec_repo),
) -> List[CatalogProductResponse]:
    items: List[CatalogProductResponse] = []
    for spec in SARVAM_PRODUCT_CATALOG:
        key = spec["product_key"]
        if key == "bulbul":
            live_verified = repo.has_succeeded_bulbul()
            latest = repo.get_latest_bulbul()
        else:
            live_verified = repo.has_succeeded_execution(key)
            latest = repo.get_latest_by_product(key)

        if live_verified:
            status = "LIVE_VERIFIED"
        elif latest and latest["status"] == "blocked":
            status = "BLOCKED"
        else:
            status = spec["default_status"]

        items.append(
            CatalogProductResponse(
                product_key=key,
                name=spec["name"],
                model_id=spec["model_id"],
                division=spec["division"],
                endpoint=spec["endpoint"],
                sdk_method=spec["sdk_method"],
                supported_languages=spec["supported_languages"],
                use_case=spec["use_case"],
                status=status,  # type: ignore[arg-type]
                live_verified=live_verified,
                last_request_id=latest["api_request_id"] if latest else None,
                last_duration_ms=latest.get("duration_ms") if latest else None,
                last_error_code=latest["error_code"] if latest else None,
                last_checked_at=latest["created_at"] if latest else None,
            )
        )
    return items


@day2_router.get(
    "/executions",
    response_model=List[ProductExecutionResponse],
    tags=["executions"],
)
def list_executions(
    product_key: Optional[str] = Query(default=None),
    inspection_id: Optional[str] = Query(default=None),
    limit: int = Query(default=30, ge=1, le=100),
    repo: ExecutionRepository = Depends(_exec_repo),
) -> List[ProductExecutionResponse]:
    rows = repo.list_executions(
        product_key=product_key,
        inspection_id=inspection_id,
        limit=limit,
    )
    return [ProductExecutionResponse(**r) for r in rows]


@day2_router.get(
    "/executions/{execution_id}",
    response_model=ProductExecutionResponse,
    tags=["executions"],
)
def get_execution(
    execution_id: str,
    repo: ExecutionRepository = Depends(_exec_repo),
) -> ProductExecutionResponse:
    row = repo.get_execution(execution_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Execution record not found.")
    return ProductExecutionResponse(**row)


@day2_router.post(
    "/inspections/{inspection_id}/saaras/transcribe",
    response_model=ProductExecutionResponse,
    tags=["saaras"],
)
def transcribe_inspection_audio(
    inspection_id: str,
    payload: SaarasTranscribeRequest,
    svc: SpeechEvaluationService = Depends(_speech_svc),
) -> ProductExecutionResponse:
    try:
        rec = svc.evaluate_inspection_audio(
            inspection_id=inspection_id,
            mode=payload.mode,
            language_code=payload.language_code,
            keyterms=payload.keyterms,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ProductExecutionResponse(**rec)


@day2_router.get(
    "/translations/test-cases",
    response_model=List[TranslationTestCase],
    tags=["translations"],
)
def get_translation_test_cases() -> List[TranslationTestCase]:
    return [TranslationTestCase(**c) for c in CONTROLLED_TRANSLATION_TEST_CASES]


@day2_router.post(
    "/translations/mayura",
    response_model=ProductExecutionResponse,
    tags=["translations"],
)
def translate_mayura(
    payload: TranslationRequest,
    svc: TranslationEvaluationService = Depends(_trans_svc),
) -> ProductExecutionResponse:
    rec = svc.run_single(
        product_key="mayura",
        text=payload.text,
        source_language_code=payload.source_language_code,
        target_language_code=payload.target_language_code,
        mode=payload.mode,
        output_script=payload.output_script,
        numerals_format=payload.numerals_format,
        speaker_gender=payload.speaker_gender,
        inspection_id=payload.inspection_id,
    )
    return ProductExecutionResponse(**rec)


@day2_router.post(
    "/translations/sarvam-translate",
    response_model=ProductExecutionResponse,
    tags=["translations"],
)
def translate_formal(
    payload: TranslationRequest,
    svc: TranslationEvaluationService = Depends(_trans_svc),
) -> ProductExecutionResponse:
    rec = svc.run_single(
        product_key="sarvam_translate",
        text=payload.text,
        source_language_code=payload.source_language_code,
        target_language_code=payload.target_language_code,
        mode="formal",
        numerals_format=payload.numerals_format,
        speaker_gender=payload.speaker_gender,
        inspection_id=payload.inspection_id,
    )
    return ProductExecutionResponse(**rec)


@day2_router.post(
    "/translations/compare",
    response_model=TranslationCompareResponse,
    tags=["translations"],
)
def compare_translations(
    payload: TranslationRequest,
    svc: TranslationEvaluationService = Depends(_trans_svc),
) -> TranslationCompareResponse:
    res = svc.compare(
        text=payload.text,
        source_language_code=payload.source_language_code,
        target_language_code=payload.target_language_code,
        mayura_mode=payload.mode,
        output_script=payload.output_script,
        numerals_format=payload.numerals_format,
        speaker_gender=payload.speaker_gender,
        inspection_id=payload.inspection_id,
    )
    return TranslationCompareResponse(
        source_text=res["source_text"],
        source_language_code=res["source_language_code"],
        target_language_code=res["target_language_code"],
        mayura=ProductExecutionResponse(**res["mayura"]),
        sarvam_translate=ProductExecutionResponse(**res["sarvam_translate"]),
    )


@day2_router.post(
    "/inspections/{inspection_id}/analysis",
    response_model=ProductExecutionResponse,
    tags=["token-factory"],
)
def analyze_inspection(
    inspection_id: str,
    svc: EvidenceAnalysisService = Depends(_analysis_svc),
) -> ProductExecutionResponse:
    try:
        rec = svc.analyze_inspection(inspection_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return ProductExecutionResponse(**rec)


@day2_router.post(
    "/inspections/{inspection_id}/classify",
    response_model=ProductExecutionResponse,
    tags=["token-factory"],
)
def classify_inspection(
    inspection_id: str,
    svc: DecisionClassificationService = Depends(_prism_svc),
) -> ProductExecutionResponse:
    try:
        rec = svc.classify_inspection(inspection_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return ProductExecutionResponse(**rec)


@day2_router.post(
    "/documents/inspect",
    response_model=DocumentInspectResponse,
    tags=["vision"],
)
async def inspect_document(
    request: Request,
    file: UploadFile = File(...),
    language: str = Form(default="en"),
    inspection_id: Optional[str] = Form(default=None),
    case_id: Optional[str] = Form(default=None),
    svc: DocumentInspectionService = Depends(_vision_svc),
) -> DocumentInspectResponse:
    max_bytes = request.app.state.settings.max_upload_file_bytes
    file_bytes = await file.read(max_bytes + 1)
    if len(file_bytes) > max_bytes:
        limit_mb = max_bytes // (1024 * 1024)
        raise HTTPException(
            status_code=413,
            detail=f"Uploaded file exceeds maximum allowed size of {limit_mb} MB.",
        )
    try:
        res = svc.inspect_document(
            original_filename=file.filename or "upload.pdf",
            file_bytes=file_bytes,
            language=language,
            inspection_id=inspection_id or None,
            case_id=case_id or None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return DocumentInspectResponse(
        document=DocumentArtifactResponse(**res["document"]),
        execution=ProductExecutionResponse(**res["execution"]),
    )


@day2_router.get(
    "/documents",
    response_model=List[DocumentArtifactResponse],
    tags=["vision"],
)
def list_documents(
    limit: int = Query(default=20, ge=1, le=100),
    case_id: Optional[str] = Query(default=None),
    repo: ExecutionRepository = Depends(_exec_repo),
) -> List[DocumentArtifactResponse]:
    return [
        DocumentArtifactResponse(**d)
        for d in repo.list_documents(limit=limit, case_id=case_id)
    ]


@day2_router.get(
    "/documents/{document_id}/download",
    tags=["vision"],
)
def download_document(
    document_id: str,
    request: Request,
    repo: ExecutionRepository = Depends(_exec_repo),
) -> FileResponse:
    doc = repo.get_document(document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document artifact not found.")
    docs_root = request.app.state.settings.documents_dir.resolve()
    file_path = (docs_root / Path(doc["storage_path"]).name).resolve()
    if docs_root not in file_path.parents or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Stored document file not found.")
    return FileResponse(
        path=file_path,
        media_type=doc["mime_type"],
        filename=Path(doc["original_filename"]).name,
        content_disposition_type="inline",
    )


@day2_router.get(
    "/documents/{document_id}",
    response_model=DocumentArtifactResponse,
    tags=["vision"],
)
def get_document(
    document_id: str,
    repo: ExecutionRepository = Depends(_exec_repo),
) -> DocumentArtifactResponse:
    doc = repo.get_document(document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document artifact not found.")
    return DocumentArtifactResponse(**doc)
