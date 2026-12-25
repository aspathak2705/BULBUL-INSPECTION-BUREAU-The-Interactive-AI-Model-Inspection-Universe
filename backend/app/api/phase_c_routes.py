"""FastAPI routes for Phase C Token Factory Laboratory."""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from app.schemas.day2 import ProductExecutionResponse
from app.services.inspection.token_factory_service import (
    BENCHMARK_SCENARIOS,
    TOKEN_FACTORY_MODELS,
    TokenFactoryService,
)

phase_c_router = APIRouter(prefix="/api/v1/token-factory")


class TokenFactoryRunRequest(BaseModel):
    model_id: str = Field(..., min_length=2, max_length=64)
    benchmark_id: str = Field(..., min_length=2, max_length=64)
    prompt: Optional[str] = Field(default=None, max_length=4000)
    case_id: Optional[str] = Field(default=None, max_length=100)
    temperature: float = Field(default=0.2, ge=0.0, le=1.5)


class TokenFactoryCompareResponse(BaseModel):
    benchmark_id: str
    token_factory_model: ProductExecutionResponse
    sarvam_105b: ProductExecutionResponse
    comparison_note: str


def _tf_svc(request: Request) -> TokenFactoryService:
    return request.app.state.token_factory_service


@phase_c_router.get("/models", tags=["token-factory"])
def list_token_factory_models() -> List[Dict[str, Any]]:
    return TOKEN_FACTORY_MODELS


@phase_c_router.get("/benchmarks", tags=["token-factory"])
def list_token_factory_benchmarks() -> List[Dict[str, Any]]:
    return BENCHMARK_SCENARIOS


@phase_c_router.post(
    "/run",
    response_model=ProductExecutionResponse,
    tags=["token-factory"],
)
def run_token_factory_benchmark(
    payload: TokenFactoryRunRequest,
    svc: TokenFactoryService = Depends(_tf_svc),
) -> ProductExecutionResponse:
    try:
        rec = svc.run_single(
            model_id=payload.model_id,
            benchmark_id=payload.benchmark_id,
            prompt=payload.prompt,
            case_id=payload.case_id,
            temperature=payload.temperature,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ProductExecutionResponse(**rec)


@phase_c_router.post(
    "/compare",
    response_model=TokenFactoryCompareResponse,
    tags=["token-factory"],
)
def compare_token_factory_with_105b(
    payload: TokenFactoryRunRequest,
    svc: TokenFactoryService = Depends(_tf_svc),
) -> TokenFactoryCompareResponse:
    try:
        res = svc.compare(
            model_id=payload.model_id,
            benchmark_id=payload.benchmark_id,
            prompt=payload.prompt,
            case_id=payload.case_id,
            temperature=payload.temperature,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return TokenFactoryCompareResponse(
        benchmark_id=res["benchmark_id"],
        token_factory_model=ProductExecutionResponse(**res["token_factory_model"]),
        sarvam_105b=ProductExecutionResponse(**res["sarvam_105b"]),
        comparison_note=res["comparison_note"],
    )
