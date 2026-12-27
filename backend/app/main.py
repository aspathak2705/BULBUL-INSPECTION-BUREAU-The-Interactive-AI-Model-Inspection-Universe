"""FastAPI application entrypoint for SARVAM AI INSPECTION BUREAU."""

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.day2_routes import day2_router
from app.api.phase_b_routes import phase_b_router
from app.api.phase_c_routes import phase_c_router
from app.api.phase_d_routes import phase_d_router
from app.api.phase_e_routes import phase_e_router
from app.api.phase_f_routes import phase_f_router
from app.api.routes import router
from app.api.stage3_routes import stage3_router
from app.core.config import Settings, get_settings
from app.core.database import init_db
from app.integrations.sarvam.client import SarvamBulbulClient
from app.integrations.sarvam.dictate import SarvamDictateClient
from app.integrations.sarvam.dubbing import SarvamDubbingClient
from app.integrations.sarvam.saaras import SarvamSaarasClient
from app.integrations.sarvam.token_factory import SarvamTokenFactoryClient
from app.integrations.sarvam.translate import SarvamTranslateClient
from app.integrations.sarvam.vision import SarvamVisionClient
from app.repositories.authority_repo import AuthorityRepository
from app.repositories.case_repo import CaseRepository
from app.repositories.dubbing_repo import DubbingRepository
from app.repositories.execution_repo import ExecutionRepository
from app.repositories.inspection_repo import InspectionRepository
from app.services.department_inspection_service import DepartmentInspectionService
from app.services.inspection.central_authority_service import CentralAuthorityService
from app.services.inspection.decision_classification import DecisionClassificationService
from app.services.inspection.dictate_evaluation import DictateEvaluationService
from app.services.inspection.document_inspection import DocumentInspectionService
from app.services.inspection.dubbing_service import DubbingService
from app.services.inspection.evidence_analysis import EvidenceAnalysisService
from app.services.inspection.orchestrator_service import BureauOrchestratorService
from app.services.inspection.pdf_report_service import PdfReportService
from app.services.inspection.speech_evaluation import SpeechEvaluationService
from app.services.inspection.token_factory_service import TokenFactoryService
from app.services.inspection.translation_evaluation import TranslationEvaluationService
from app.services.inspection.voice_investigation_service import VoiceInvestigationService
from app.services.inspection_service import InspectionService


def _auto_hydrate_demo_db(settings: Settings) -> None:
    """In demo mode on ephemeral storage, hydrate an empty DB from newest encrypted backup."""
    import logging
    import sqlite3
    import sys
    from pathlib import Path

    logger = logging.getLogger("bureau.startup")
    if settings.deployment_mode != "demo":
        return
    if settings.artifact_storage_backend != "supabase":
        return
    if not settings.demo_backup_encryption_key.strip():
        return
    if not settings.sqlite_path.is_file():
        return
    try:
        with sqlite3.connect(f"file:{settings.sqlite_path.as_posix()}?mode=ro", uri=True) as conn:
            count = conn.execute("SELECT COUNT(*) FROM cases").fetchone()[0]
        if count > 0:
            return
    except Exception:
        return

    try:
        scripts_dir = str(Path(__file__).resolve().parents[1] / "scripts")
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        from app.storage.artifact_storage import build_artifact_storage
        from demo_db_backup import list_backups, restore_backup

        storage = build_artifact_storage(settings)
        backups = list_backups(storage=storage)
        if not backups:
            return
        newest = backups[0]
        res = restore_backup(
            backup_id=newest["backup_id"],
            target_db_path=settings.sqlite_path,
            storage=storage,
            encryption_key=settings.demo_backup_encryption_key,
            confirm=True,
        )
        logger.info("Auto-hydrated demo DB from backup %s (integrity=%s)", res["restored_backup_id"], res["integrity"])
    except Exception as exc:
        logger.warning("Demo DB auto-hydrate skipped: %s", type(exc).__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    resolved_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        init_db(resolved_settings.sqlite_path)
        _auto_hydrate_demo_db(resolved_settings)
        resolved_settings.audio_dir.mkdir(parents=True, exist_ok=True)
        resolved_settings.evidence_dir.mkdir(parents=True, exist_ok=True)
        resolved_settings.documents_dir.mkdir(parents=True, exist_ok=True)
        resolved_settings.dubbing_dir.mkdir(parents=True, exist_ok=True)
        resolved_settings.reports_dir.mkdir(parents=True, exist_ok=True)
        yield

    app = FastAPI(
        title="Sarvam AI Inspection Bureau API",
        version="0.2.0",
        lifespan=lifespan,
    )

    allowed_origins = set()
    for raw_origin in resolved_settings.frontend_url.split(","):
        origin = raw_origin.strip().rstrip("/")
        if not origin:
            continue
        allowed_origins.add(origin)
        if "://localhost:" in origin:
            allowed_origins.add(origin.replace("://localhost:", "://127.0.0.1:"))
        elif "://127.0.0.1:" in origin:
            allowed_origins.add(origin.replace("://127.0.0.1:", "://localhost:"))
    if not allowed_origins:
        allowed_origins.add("http://localhost:3000")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=sorted(allowed_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    init_db(resolved_settings.sqlite_path)
    resolved_settings.audio_dir.mkdir(parents=True, exist_ok=True)
    resolved_settings.evidence_dir.mkdir(parents=True, exist_ok=True)
    resolved_settings.documents_dir.mkdir(parents=True, exist_ok=True)
    resolved_settings.dubbing_dir.mkdir(parents=True, exist_ok=True)
    resolved_settings.reports_dir.mkdir(parents=True, exist_ok=True)

    repo = InspectionRepository(resolved_settings.sqlite_path)
    case_repo = CaseRepository(resolved_settings.sqlite_path)
    exec_repo = ExecutionRepository(resolved_settings.sqlite_path)
    dubbing_repo = DubbingRepository(resolved_settings.sqlite_path)
    authority_repo = AuthorityRepository(resolved_settings.sqlite_path)
    sarvam_client = SarvamBulbulClient(resolved_settings)
    saaras_client = SarvamSaarasClient(resolved_settings)
    dictate_client = SarvamDictateClient(resolved_settings)
    dubbing_client = SarvamDubbingClient(resolved_settings)
    translate_client = SarvamTranslateClient(resolved_settings)
    token_factory_client = SarvamTokenFactoryClient(resolved_settings)
    vision_client = SarvamVisionClient(resolved_settings)

    inspection_service = InspectionService(
        settings=resolved_settings,
        repo=repo,
        sarvam_client=sarvam_client,
    )

    app.state.settings = resolved_settings
    app.state.case_repo = case_repo
    app.state.inspection_repo = repo
    app.state.execution_repo = exec_repo
    app.state.inspection_service = inspection_service
    app.state.department_service = DepartmentInspectionService(
        settings=resolved_settings,
        case_repo=case_repo,
        inspection_repo=repo,
        inspection_service=inspection_service,
        sarvam_client=sarvam_client,
    )
    app.state.speech_service = SpeechEvaluationService(
        settings=resolved_settings,
        inspection_repo=repo,
        exec_repo=exec_repo,
        saaras_client=saaras_client,
    )
    app.state.translation_service = TranslationEvaluationService(
        settings=resolved_settings,
        exec_repo=exec_repo,
        translate_client=translate_client,
    )
    app.state.analysis_service = EvidenceAnalysisService(
        settings=resolved_settings,
        inspection_repo=repo,
        exec_repo=exec_repo,
        token_factory=token_factory_client,
    )
    app.state.prism_service = DecisionClassificationService(
        settings=resolved_settings,
        inspection_repo=repo,
        exec_repo=exec_repo,
        token_factory=token_factory_client,
    )
    app.state.vision_service = DocumentInspectionService(
        settings=resolved_settings,
        exec_repo=exec_repo,
        vision_client=vision_client,
    )
    app.state.dictate_service = DictateEvaluationService(
        settings=resolved_settings,
        inspection_repo=repo,
        exec_repo=exec_repo,
        dictate_client=dictate_client,
    )
    app.state.token_factory_service = TokenFactoryService(
        settings=resolved_settings,
        exec_repo=exec_repo,
        tf_client=token_factory_client,
    )
    app.state.dubbing_repo = dubbing_repo
    app.state.dubbing_service = DubbingService(
        settings=resolved_settings,
        inspection_repo=repo,
        exec_repo=exec_repo,
        dubbing_repo=dubbing_repo,
        dubbing_client=dubbing_client,
    )
    app.state.authority_repo = authority_repo
    app.state.voice_investigation_service = VoiceInvestigationService(
        settings=resolved_settings,
        inspection_repo=repo,
        inspection_service=inspection_service,
        speech_service=app.state.speech_service,
        authority_repo=authority_repo,
    )
    app.state.orchestrator_service = BureauOrchestratorService(
        settings=resolved_settings,
        translation_service=app.state.translation_service,
        inspection_service=inspection_service,
        speech_service=app.state.speech_service,
        authority_repo=authority_repo,
    )
    app.state.central_authority_service = CentralAuthorityService(
        case_repo=case_repo,
        inspection_repo=repo,
        exec_repo=exec_repo,
        dubbing_repo=dubbing_repo,
        authority_repo=authority_repo,
    )
    app.state.pdf_report_service = PdfReportService(
        settings=resolved_settings,
        authority_service=app.state.central_authority_service,
        authority_repo=authority_repo,
    )

    app.include_router(router)
    app.include_router(day2_router)
    app.include_router(stage3_router)
    app.include_router(phase_b_router)
    app.include_router(phase_c_router)
    app.include_router(phase_d_router)
    app.include_router(phase_e_router)
    app.include_router(phase_f_router)
    return app


app = create_app()
