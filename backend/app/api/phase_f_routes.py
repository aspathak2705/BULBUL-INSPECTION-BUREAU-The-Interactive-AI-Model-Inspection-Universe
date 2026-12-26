"""FastAPI routes for Day 3–5 Voice Engine, Orchestrator, Central Authority & PDF Dossiers."""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.services.inspection.voice_investigation_service import CHAOS_SCENARIOS

phase_f_router = APIRouter(prefix="/api/v1", tags=["investigation-authority"])


class PronounceIQRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=500)
    language_code: str = Field(default="en-IN", min_length=2, max_length=16)
    speaker: str = Field(default="simran_en_customer", min_length=2, max_length=64)
    case_id: Optional[str] = None


class ChaosRunRequest(BaseModel):
    scenario_id: str = Field(..., min_length=2, max_length=64)
    language_code: str = Field(default="en-IN", min_length=2, max_length=16)
    speaker: str = Field(default="simran_en_customer", min_length=2, max_length=64)
    case_id: Optional[str] = None


class EmotionFadeRequest(BaseModel):
    passage: str = Field(..., min_length=10, max_length=500)
    language_code: str = Field(default="en-IN", min_length=2, max_length=16)
    speaker: str = Field(default="simran_en_customer", min_length=2, max_length=64)
    pace: float = Field(default=1.0, ge=0.5, le=2.0)
    case_id: Optional[str] = None


class HumanReviewRequest(BaseModel):
    method_reviewed: str = Field(default="comparison", min_length=1, max_length=64)
    emotional_consistency: Optional[int] = Field(default=None, ge=1, le=5)
    naturalness: Optional[int] = Field(default=None, ge=1, le=5)
    continuity: Optional[int] = Field(default=None, ge=1, le=5)
    delivery_change: Optional[int] = Field(default=None, ge=1, le=5)
    preference: Optional[str] = Field(default=None, max_length=32)
    notes: Optional[str] = Field(default=None, max_length=1000)


class OrchestratorPlanRequest(BaseModel):
    objective: str = Field(..., min_length=3, max_length=300)
    required_capabilities: List[str] = Field(..., min_length=1, max_length=10)
    source_language_code: str = "en-IN"
    target_language_code: str = "hi-IN"


class TranslationChainRequest(BaseModel):
    source_text: str = Field(..., min_length=1, max_length=500)
    source_language_code: str = Field(default="en-IN", min_length=2, max_length=16)
    target_language_code: str = Field(default="hi-IN", min_length=2, max_length=16)
    case_id: Optional[str] = None
    use_product_for_tts: str = "sarvam_translate"
    speaker: Optional[str] = None
    run_mayura: bool = True
    run_formal: bool = True


# ---- Day 3: Voice Passport / PronounceIQ / Chaos Lab / Emotion Fade ----
@phase_f_router.get("/voice/passport/{inspection_id}")
def get_voice_passport(inspection_id: str, request: Request) -> Dict[str, Any]:
    try:
        return request.app.state.voice_investigation_service.get_voice_passport(inspection_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@phase_f_router.get("/voice/chaos/scenarios")
def list_chaos_scenarios() -> List[Dict[str, str]]:
    return CHAOS_SCENARIOS


@phase_f_router.post("/voice/chaos/run")
def run_chaos_scenario(payload: ChaosRunRequest, request: Request) -> Dict[str, Any]:
    try:
        return request.app.state.voice_investigation_service.run_chaos_scenario(
            scenario_id=payload.scenario_id,
            language_code=payload.language_code,
            speaker=payload.speaker,
            case_id=payload.case_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@phase_f_router.post("/voice/pronounce-iq")
def run_pronounce_iq(payload: PronounceIQRequest, request: Request) -> Dict[str, Any]:
    try:
        return request.app.state.voice_investigation_service.run_pronounce_iq(
            text=payload.text,
            language_code=payload.language_code,
            speaker=payload.speaker,
            case_id=payload.case_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@phase_f_router.get("/voice/investigations")
def list_voice_investigations(
    request: Request,
    case_id: Optional[str] = None,
    investigation_type: Optional[str] = None,
    limit: int = 30,
) -> List[Dict[str, Any]]:
    return request.app.state.authority_repo.list_investigations(
        case_id=case_id,
        investigation_type=investigation_type,
        limit=max(1, min(limit, 50)),
    )


@phase_f_router.get("/voice/investigations/{investigation_id}")
def get_voice_investigation(investigation_id: str, request: Request) -> Dict[str, Any]:
    inv = request.app.state.authority_repo.get_investigation(investigation_id)
    if inv is None:
        raise HTTPException(status_code=404, detail="Investigation not found.")
    reviews = request.app.state.authority_repo.list_reviews(investigation_id=investigation_id)
    return {**inv, "human_reviews": reviews}


@phase_f_router.post("/voice/emotion-fade/run")
def run_emotion_fade(payload: EmotionFadeRequest, request: Request) -> Dict[str, Any]:
    try:
        return request.app.state.voice_investigation_service.run_emotion_fade(
            passage=payload.passage,
            language_code=payload.language_code,
            speaker=payload.speaker,
            pace=payload.pace,
            case_id=payload.case_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@phase_f_router.post("/voice/emotion-fade/{investigation_id}/analyze-saaras")
def analyze_emotion_fade(investigation_id: str, request: Request) -> Dict[str, Any]:
    try:
        return request.app.state.voice_investigation_service.analyze_emotion_fade_saaras(
            investigation_id
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@phase_f_router.post("/voice/investigations/{investigation_id}/review")
def submit_human_review(
    investigation_id: str,
    payload: HumanReviewRequest,
    request: Request,
) -> Dict[str, Any]:
    try:
        return request.app.state.voice_investigation_service.add_human_review(
            investigation_id=investigation_id,
            method_reviewed=payload.method_reviewed,
            emotional_consistency=payload.emotional_consistency,
            naturalness=payload.naturalness,
            continuity=payload.continuity,
            delivery_change=payload.delivery_change,
            preference=payload.preference,
            notes=payload.notes,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# ---- Day 4: Bureau Orchestrator & Cross-Model Workflow ----
@phase_f_router.post("/orchestrator/plan")
def plan_orchestration(payload: OrchestratorPlanRequest, request: Request) -> Dict[str, Any]:
    return request.app.state.orchestrator_service.build_plan(
        objective=payload.objective,
        required_capabilities=payload.required_capabilities,
        source_language_code=payload.source_language_code,
        target_language_code=payload.target_language_code,
    )


@phase_f_router.post("/workflows/translation-speech-chain")
def run_translation_speech_chain(
    payload: TranslationChainRequest,
    request: Request,
) -> Dict[str, Any]:
    try:
        return request.app.state.orchestrator_service.run_translation_speech_chain(
            source_text=payload.source_text,
            source_language_code=payload.source_language_code,
            target_language_code=payload.target_language_code,
            case_id=payload.case_id,
            use_product_for_tts=payload.use_product_for_tts,
            speaker=payload.speaker,
            run_mayura=payload.run_mayura,
            run_formal=payload.run_formal,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@phase_f_router.get("/orchestrator/runs")
def list_orchestrator_runs(
    request: Request,
    case_id: Optional[str] = None,
    limit: int = 20,
) -> List[Dict[str, Any]]:
    return request.app.state.authority_repo.list_orchestrations(
        case_id=case_id,
        limit=max(1, min(limit, 50)),
    )


# ---- Day 4–5: Central Inspection Authority & PDF Dossier ----
@phase_f_router.get("/cases/{case_id}/dossier")
def get_case_dossier(case_id: str, request: Request) -> Dict[str, Any]:
    try:
        return request.app.state.central_authority_service.build_dossier(case_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@phase_f_router.post("/cases/{case_id}/dossier/generate")
def generate_case_dossier_pdf(case_id: str, request: Request) -> Dict[str, Any]:
    try:
        rec = request.app.state.pdf_report_service.generate_dossier_pdf(case_id)
        return {
            "id": rec["id"],
            "case_id": rec["case_id"],
            "version": rec["version"],
            "verdict": rec["verdict"],
            "rule_version": rec["rule_version"],
            "rationale": rec["rationale"],
            "pdf_filename": rec["pdf_filename"],
            "pdf_size_bytes": rec["pdf_size_bytes"],
            "download_url": f"/api/v1/reports/{rec['id']}/download",
            "created_at": rec["created_at"],
        }
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@phase_f_router.get("/reports/{report_id}/download")
def download_dossier_pdf(report_id: str, request: Request) -> FileResponse:
    try:
        path, filename = request.app.state.pdf_report_service.resolve_report_pdf(report_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return FileResponse(path=path, media_type="application/pdf", filename=filename)
