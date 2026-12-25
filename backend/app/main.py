"""FastAPI application entrypoint for SARVAM AI INSPECTION BUREAU."""

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.core.config import Settings, get_settings
from app.core.database import init_db
from app.integrations.sarvam.client import SarvamBulbulClient
from app.repositories.inspection_repo import InspectionRepository
from app.services.inspection_service import InspectionService


def create_app(settings: Settings | None = None) -> FastAPI:
    resolved_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        init_db(resolved_settings.sqlite_path)
        resolved_settings.audio_dir.mkdir(parents=True, exist_ok=True)
        resolved_settings.evidence_dir.mkdir(parents=True, exist_ok=True)
        yield

    app = FastAPI(
        title="Sarvam AI Inspection Bureau API",
        version="0.1.0",
        lifespan=lifespan,
    )

    allowed_origins = {resolved_settings.frontend_url.rstrip("/")}
    if "://localhost:" in resolved_settings.frontend_url:
        allowed_origins.add(
            resolved_settings.frontend_url.replace("://localhost:", "://127.0.0.1:").rstrip("/")
        )
    elif "://127.0.0.1:" in resolved_settings.frontend_url:
        allowed_origins.add(
            resolved_settings.frontend_url.replace("://127.0.0.1:", "://localhost:").rstrip("/")
        )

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

    repo = InspectionRepository(resolved_settings.sqlite_path)
    sarvam_client = SarvamBulbulClient(resolved_settings)

    app.state.settings = resolved_settings
    app.state.inspection_service = InspectionService(
        settings=resolved_settings,
        repo=repo,
        sarvam_client=sarvam_client,
    )

    app.include_router(router)
    return app


app = create_app()
