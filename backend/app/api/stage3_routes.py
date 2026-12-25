"""FastAPI routes for Stage 3 case registration and department inspections."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.repositories.case_repo import CaseRepository
from app.repositories.inspection_repo import InspectionRepository
from app.schemas.cases import (
    CaseCreateRequest,
    CaseDetailResponse,
    CaseResponse,
    DepartmentId,
    DepartmentInspectionRequest,
)
from app.schemas.inspection import InspectionRecordResponse
from app.services.department_inspection_service import DepartmentInspectionService
from app.services.inspection_service import InspectionService

stage3_router = APIRouter(prefix="/api/v1")


def _case_repo(request: Request) -> CaseRepository:
    return request.app.state.case_repo


def _insp_repo(request: Request) -> InspectionRepository:
    return request.app.state.inspection_repo


def _insp_svc(request: Request) -> InspectionService:
    return request.app.state.inspection_service


def _dept_svc(request: Request) -> DepartmentInspectionService:
    return request.app.state.department_service


@stage3_router.post(
    "/cases",
    response_model=CaseResponse,
    status_code=201,
    tags=["cases"],
)
def create_case(
    payload: CaseCreateRequest,
    svc: DepartmentInspectionService = Depends(_dept_svc),
) -> CaseResponse:
    return CaseResponse(**svc.create_case(payload))


@stage3_router.get(
    "/cases",
    response_model=List[CaseResponse],
    tags=["cases"],
)
def list_cases(
    limit: int = Query(default=30, ge=1, le=100),
    repo: CaseRepository = Depends(_case_repo),
) -> List[CaseResponse]:
    return [CaseResponse(**r) for r in repo.list_cases(limit=limit)]


@stage3_router.get(
    "/cases/{case_id}",
    response_model=CaseDetailResponse,
    tags=["cases"],
)
def get_case(
    case_id: str,
    case_repo: CaseRepository = Depends(_case_repo),
    insp_repo: InspectionRepository = Depends(_insp_repo),
    insp_svc: InspectionService = Depends(_insp_svc),
) -> CaseDetailResponse:
    case = case_repo.get_case(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found.")
    raw_inspections = insp_repo.list_by_case(case_id)
    inspections = [insp_svc._to_response(r) for r in raw_inspections]
    return CaseDetailResponse(**case, inspections=inspections)


@stage3_router.get(
    "/cases/{case_id}/inspections",
    response_model=List[InspectionRecordResponse],
    tags=["cases"],
)
def list_case_inspections(
    case_id: str,
    case_repo: CaseRepository = Depends(_case_repo),
    insp_repo: InspectionRepository = Depends(_insp_repo),
    insp_svc: InspectionService = Depends(_insp_svc),
) -> List[InspectionRecordResponse]:
    if case_repo.get_case(case_id) is None:
        raise HTTPException(status_code=404, detail="Case not found.")
    return [insp_svc._to_response(r) for r in insp_repo.list_by_case(case_id)]


@stage3_router.post(
    "/departments/{department_id}/inspect",
    response_model=InspectionRecordResponse,
    tags=["departments"],
)
def run_department_inspection(
    department_id: DepartmentId,
    payload: DepartmentInspectionRequest,
    svc: DepartmentInspectionService = Depends(_dept_svc),
) -> InspectionRecordResponse:
    try:
        return svc.run_department_inspection(
            department_id=department_id,
            request=payload,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
