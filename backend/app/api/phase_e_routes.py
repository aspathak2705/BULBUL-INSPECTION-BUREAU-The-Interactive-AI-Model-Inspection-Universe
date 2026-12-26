"""FastAPI routes for Phase E Voice Agents (Samvaad) read-only Bureau tools.

Live Voice Agent WebSocket sessions require dashboard-provisioned identifiers
(`SARVAM_VOICE_AGENT_ORG_ID`, `SARVAM_VOICE_AGENT_WORKSPACE_ID`, `SARVAM_VOICE_AGENT_APP_ID`).
When unconfigured, `/status` reports the exact blocker honestly without simulating sessions.
"""

import hmac
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request

phase_e_router = APIRouter(prefix="/api/v1/voice-agent", tags=["voice-agents"])


def _verify_tool_token(
    request: Request,
    authorization: Optional[str] = Header(default=None),
) -> None:
    expected = request.app.state.settings.bureau_voice_agent_tool_token.strip()
    if not expected:
        raise HTTPException(
            status_code=503,
            detail=(
                "BUREAU_VOICE_AGENT_TOOL_TOKEN is not configured. "
                "Refusing unauthenticated external tool calls."
            ),
        )
    provided = ""
    if authorization and authorization.lower().startswith("bearer "):
        provided = authorization[7:].strip()
    if not provided or not hmac.compare_digest(provided, expected):
        raise HTTPException(status_code=401, detail="Invalid or missing bearer token.")


@phase_e_router.get("/status")
def voice_agent_status(request: Request) -> Dict[str, Any]:
    s = request.app.state.settings
    missing: List[str] = []
    if not s.sarvam_voice_agent_org_id.strip():
        missing.append("SARVAM_VOICE_AGENT_ORG_ID")
    if not s.sarvam_voice_agent_workspace_id.strip():
        missing.append("SARVAM_VOICE_AGENT_WORKSPACE_ID")
    if not s.sarvam_voice_agent_app_id.strip():
        missing.append("SARVAM_VOICE_AGENT_APP_ID")
    if not s.bureau_voice_agent_tool_token.strip():
        missing.append("BUREAU_VOICE_AGENT_TOOL_TOKEN")

    configured = len(missing) == 0
    return {
        "configured": configured,
        "status": "READY_FOR_CONNECT" if configured else "BLOCKED",
        "blocker": (
            None
            if configured
            else "Dashboard-provisioned Sarvam Voice Agent IDs and tool bearer token are not configured."
        ),
        "missing_env_vars": missing,
        "dashboard_ids": (
            {
                "org_id": s.sarvam_voice_agent_org_id.strip(),
                "workspace_id": s.sarvam_voice_agent_workspace_id.strip(),
                "app_id": s.sarvam_voice_agent_app_id.strip(),
            }
            if configured
            else None
        ),
        "read_only_tools": [
            "list_cases",
            "get_case_details",
            "list_inspections",
            "get_inspection_details",
            "compare_inspections",
            "get_document_evidence",
            "get_product_execution",
            "list_dubbing_jobs",
        ],
    }


@phase_e_router.get("/tools/list_cases", dependencies=[Depends(_verify_tool_token)])
def tool_list_cases(request: Request, limit: int = 10) -> List[Dict[str, Any]]:
    return request.app.state.case_repo.list_cases(limit=max(1, min(limit, 25)))


@phase_e_router.get("/tools/get_case_details", dependencies=[Depends(_verify_tool_token)])
def tool_get_case_details(request: Request, case_id: str) -> Dict[str, Any]:
    case = request.app.state.case_repo.get_case(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found.")
    inspections = [
        i
        for i in request.app.state.inspection_repo.list_inspections(limit=50)
        if i.get("case_id") == case_id
    ]
    documents = request.app.state.execution_repo.list_documents(case_id=case_id, limit=20)
    dubbing = request.app.state.dubbing_repo.list_jobs(case_id=case_id, limit=20)
    return {
        "case": case,
        "inspection_count": len(inspections),
        "inspections": [
            {
                "id": i["id"],
                "department_id": i.get("department_id"),
                "status": i["status"],
                "target_language_code": i["target_language_code"],
            }
            for i in inspections
        ],
        "document_count": len(documents),
        "dubbing_job_count": len(dubbing),
    }


@phase_e_router.get("/tools/list_inspections", dependencies=[Depends(_verify_tool_token)])
def tool_list_inspections(request: Request, limit: int = 10) -> List[Dict[str, Any]]:
    rows = request.app.state.inspection_repo.list_inspections(limit=max(1, min(limit, 25)))
    return [
        {
            "id": r["id"],
            "case_id": r.get("case_id"),
            "department_id": r.get("department_id"),
            "model": r["model"],
            "status": r["status"],
            "target_language_code": r["target_language_code"],
            "speaker": r["speaker"],
            "created_at": r["created_at"],
        }
        for r in rows
    ]


@phase_e_router.get("/tools/get_inspection_details", dependencies=[Depends(_verify_tool_token)])
def tool_get_inspection_details(request: Request, inspection_id: str) -> Dict[str, Any]:
    row = request.app.state.inspection_repo.get_inspection(inspection_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Inspection not found.")
    return row


@phase_e_router.get("/tools/compare_inspections", dependencies=[Depends(_verify_tool_token)])
def tool_compare_inspections(
    request: Request,
    inspection_a_id: str,
    inspection_b_id: str,
) -> Dict[str, Any]:
    a = request.app.state.inspection_repo.get_inspection(inspection_a_id)
    b = request.app.state.inspection_repo.get_inspection(inspection_b_id)
    if a is None or b is None:
        raise HTTPException(status_code=404, detail="One or both inspections not found.")
    return {"inspection_a": a, "inspection_b": b}


@phase_e_router.get("/tools/get_document_evidence", dependencies=[Depends(_verify_tool_token)])
def tool_get_document_evidence(request: Request, document_id: str) -> Dict[str, Any]:
    doc = request.app.state.execution_repo.get_document(document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {k: v for k, v in doc.items() if k != "storage_path"}


@phase_e_router.get("/tools/get_product_execution", dependencies=[Depends(_verify_tool_token)])
def tool_get_product_execution(request: Request, execution_id: str) -> Dict[str, Any]:
    ex = request.app.state.execution_repo.get_execution(execution_id)
    if ex is None:
        raise HTTPException(status_code=404, detail="Execution not found.")
    return ex


@phase_e_router.get("/tools/list_dubbing_jobs", dependencies=[Depends(_verify_tool_token)])
def tool_list_dubbing_jobs(
    request: Request,
    case_id: Optional[str] = None,
    limit: int = 10,
) -> List[Dict[str, Any]]:
    jobs = request.app.state.dubbing_repo.list_jobs(
        case_id=case_id,
        limit=max(1, min(limit, 25)),
    )
    return [
        {
            "id": j["id"],
            "job_id": j["job_id"],
            "case_id": j["case_id"],
            "source_language_code": j["source_language_code"],
            "target_language_codes": j["target_language_codes"],
            "status": j["status"],
            "progress": j["progress"],
            "export_count": len(j.get("downloaded_exports", [])),
            "created_at": j["created_at"],
        }
        for j in jobs
    ]
