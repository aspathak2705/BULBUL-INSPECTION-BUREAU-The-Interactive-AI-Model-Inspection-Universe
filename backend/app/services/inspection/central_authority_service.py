"""Central Inspection Authority — deterministic case dossier aggregator and verdict engine.

Explicitly separates:
  A. Directly measured evidence (API statuses, request IDs, WER/CER, counts, acoustics)
  B. Model-generated assessments (Sarvam 105B, Sarvam Prism)
  C. Human assessments (1–5 listener ratings & notes)
  D. Heuristics (rule-based status checks)
  E. Missing evidence & limitations
"""

from datetime import datetime, timezone
from typing import Any, Dict, List

from app.repositories.authority_repo import AuthorityRepository
from app.repositories.case_repo import CaseRepository
from app.repositories.dubbing_repo import DubbingRepository
from app.repositories.execution_repo import ExecutionRepository
from app.repositories.inspection_repo import InspectionRepository

RULE_VERSION = "bureau-verdict-v1.0.0"

TRACKED_DEPARTMENTS = [
    ("bulbul_breaker", "Bulbul Breaker"),
    ("emotionos", "EmotionOS"),
    ("prosody_studio", "Prosody Studio"),
    ("pronounce_iq", "PronounceIQ"),
    ("voice_chaos_lab", "Voice Chaos Lab"),
    ("document_intelligence", "Document Intelligence"),
    ("dictate_division", "Dictate Division"),
    ("token_factory_lab", "Token Factory Lab"),
    ("content_studio", "Content Studio"),
]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class CentralAuthorityService:
    def __init__(
        self,
        *,
        case_repo: CaseRepository,
        inspection_repo: InspectionRepository,
        exec_repo: ExecutionRepository,
        dubbing_repo: DubbingRepository,
        authority_repo: AuthorityRepository,
    ) -> None:
        self._cases = case_repo
        self._inspections = inspection_repo
        self._execs = exec_repo
        self._dubbing = dubbing_repo
        self._authority = authority_repo

    def build_dossier(self, case_id: str) -> Dict[str, Any]:
        case = self._cases.get_case(case_id)
        if case is None:
            raise LookupError(f"Case '{case_id}' not found.")

        all_insp = self._inspections.list_inspections(limit=200)
        case_insps = [i for i in all_insp if i.get("case_id") == case_id]
        insp_ids = {i["id"] for i in case_insps}

        all_execs = self._execs.list_executions(limit=300)
        case_execs = [
            e
            for e in all_execs
            if (e.get("inspection_id") in insp_ids)
            or ((e.get("input_payload") or {}).get("case_id") == case_id)
        ]

        docs = self._execs.list_documents(case_id=case_id, limit=50)
        dubs = self._dubbing.list_jobs(case_id=case_id, limit=50)
        investigations = self._authority.list_investigations(case_id=case_id, limit=50)
        reviews = self._authority.list_reviews(case_id=case_id)
        orchestrations = self._authority.list_orchestrations(case_id=case_id, limit=30)
        events = self._authority.list_events(case_id, limit=100)
        prior_reports = [
            {
                "id": r["id"],
                "version": r["version"],
                "verdict": r["verdict"],
                "pdf_filename": r["pdf_filename"],
                "pdf_size_bytes": r["pdf_size_bytes"],
                "created_at": r["created_at"],
            }
            for r in self._authority.list_dossier_reports(case_id=case_id, limit=20)
        ]

        # Department completion tracker
        dept_tracker: List[Dict[str, Any]] = []
        for dept_id, label in TRACKED_DEPARTMENTS:
            st = self._compute_dept_status(
                dept_id,
                case_insps=case_insps,
                docs=docs,
                dubs=dubs,
                investigations=investigations,
                case_execs=case_execs,
            )
            dept_tracker.append({"department_id": dept_id, "label": label, "status": st})

        # Layer A: Directly measured evidence
        succeeded_insps = [i for i in case_insps if i["status"] == "succeeded"]
        failed_insps = [i for i in case_insps if i["status"] == "failed"]
        blocked_insps = [i for i in case_insps if i["status"] == "blocked"]
        wer_values = [
            (e.get("metrics") or {}).get("wer")
            for e in case_execs
            if (e.get("metrics") or {}).get("wer") is not None
        ]
        request_ids = sorted(
            {
                rid
                for rid in (
                    [i.get("api_request_id") for i in case_insps]
                    + [e.get("api_request_id") for e in case_execs]
                    + [d.get("job_id") for d in dubs]
                )
                if rid
            }
        )
        measured_evidence = {
            "total_inspections": len(case_insps),
            "succeeded_inspections": len(succeeded_insps),
            "failed_inspections": len(failed_insps),
            "blocked_inspections": len(blocked_insps),
            "audio_artifacts_count": sum(1 for i in case_insps if i.get("audio_artifact")),
            "document_artifacts_count": len(docs),
            "extracted_documents_count": sum(
                1 for d in docs if (d.get("extracted_text") or "").strip()
            ),
            "dubbing_jobs_count": len(dubs),
            "completed_dubbing_jobs": sum(1 for d in dubs if d.get("status") == "completed"),
            "voice_investigations_count": len(investigations),
            "product_executions_count": len(case_execs),
            "wer_samples": wer_values,
            "api_request_ids_count": len(request_ids),
            "api_request_ids_sample": request_ids[:25],
        }

        # Layer B: Model-generated assessments (never treated as ground truth)
        model_assessments = [
            {
                "execution_id": e["id"],
                "product_key": e["product_key"],
                "model_id": e["model_id"],
                "status": e["status"],
                "api_request_id": e.get("api_request_id"),
                "output_summary": (e.get("output_payload") or {}).get("classification")
                or (e.get("output_payload") or {}).get("summary")
                or str((e.get("output_payload") or {}).get("raw_text", ""))[:220],
                "note": "Model-generated assessment — NOT an objective ground-truth measurement.",
            }
            for e in case_execs
            if e["product_key"] in ("sarvam_105b", "sarvam_prism", "token_factory")
        ]

        # Layer C: Human assessments
        human_assessments = [
            {
                "review_id": r["id"],
                "investigation_id": r["investigation_id"],
                "method_reviewed": r["method_reviewed"],
                "emotional_consistency": r["emotional_consistency"],
                "naturalness": r["naturalness"],
                "continuity": r["continuity"],
                "delivery_change": r["delivery_change"],
                "preference": r["preference"],
                "notes": r["notes"],
                "created_at": r["created_at"],
            }
            for r in reviews
        ]

        # Layer D: Deterministic heuristics & warnings
        warnings: List[str] = []
        missing_evidence: List[str] = []
        if failed_insps:
            warnings.append(f"{len(failed_insps)} inspection execution(s) failed.")
        if blocked_insps:
            warnings.append(f"{len(blocked_insps)} inspection execution(s) blocked.")
        if any(w > 0.25 for w in wer_values):
            warnings.append("One or more Saaras WER readings exceeded 0.25 (discrepancy needs review).")
        if not succeeded_insps:
            missing_evidence.append("No succeeded Bulbul audio inspections attached to this case.")
        if not reviews:
            missing_evidence.append("No human listener ratings submitted for this case.")
        if not any(e["product_key"] == "saaras" and e["status"] == "succeeded" for e in case_execs):
            missing_evidence.append("No succeeded Saaras transcription analysis linked to this case.")
        if not docs:
            missing_evidence.append("No Document Intelligence artifact attached to this case.")

        verdict, rationale = self._evaluate_verdict(
            measured_evidence=measured_evidence,
            wer_values=wer_values,
            warnings=warnings,
            missing_evidence=missing_evidence,
        )

        return {
            "generated_at": _utc_now(),
            "rule_version": RULE_VERSION,
            "case": case,
            "verdict": verdict,
            "rationale": rationale,
            "department_tracker": dept_tracker,
            "evidence_layers": {
                "directly_measured": measured_evidence,
                "model_generated_assessments": model_assessments,
                "human_assessments": human_assessments,
                "heuristics_and_warnings": warnings,
                "missing_evidence_and_limitations": missing_evidence,
            },
            "artifacts": {
                "inspections": [
                    {
                        "id": i["id"],
                        "department_id": i.get("department_id"),
                        "model": i["model"],
                        "language_code": i["target_language_code"],
                        "speaker": i["speaker"],
                        "status": i["status"],
                        "api_request_id": i.get("api_request_id"),
                        "text_excerpt": (i.get("text") or "")[:140],
                        "error_message": i.get("error_message"),
                        "audio_artifact_id": (i.get("audio_artifact") or {}).get("id"),
                        "created_at": i["created_at"],
                    }
                    for i in case_insps
                ],
                "documents": [
                    {
                        "id": d["id"],
                        "original_filename": d["original_filename"],
                        "page_count": d.get("page_count"),
                        "block_count": d.get("block_count"),
                        "extracted_chars": len((d.get("extracted_text") or "").strip()),
                        "created_at": d["created_at"],
                    }
                    for d in docs
                ],
                "dubbing_jobs": [
                    {
                        "id": j["id"],
                        "job_id": j.get("job_id"),
                        "source_language_code": j["source_language_code"],
                        "target_language_codes": j["target_language_codes"],
                        "status": j["status"],
                        "progress": j["progress"],
                        "export_count": len(j.get("downloaded_exports", [])),
                        "created_at": j["created_at"],
                    }
                    for j in dubs
                ],
                "voice_investigations": [
                    {
                        "id": v["id"],
                        "investigation_type": v["investigation_type"],
                        "department_id": v["department_id"],
                        "status": v["status"],
                        "language_code": v["language_code"],
                        "speaker": v["speaker"],
                        "conclusion": v.get("conclusion"),
                        "created_at": v["created_at"],
                    }
                    for v in investigations
                ],
                "orchestrations": [
                    {
                        "id": o["id"],
                        "objective": o["objective"],
                        "status": o["status"],
                        "stage_count": len(o["stage_results"]),
                        "created_at": o["created_at"],
                    }
                    for o in orchestrations
                ],
            },
            "timeline": events,
            "prior_reports": prior_reports,
        }

    def _compute_dept_status(
        self,
        dept_id: str,
        *,
        case_insps: List[Dict[str, Any]],
        docs: List[Dict[str, Any]],
        dubs: List[Dict[str, Any]],
        investigations: List[Dict[str, Any]],
        case_execs: List[Dict[str, Any]],
    ) -> str:
        if dept_id == "document_intelligence":
            if not docs:
                return "not_started"
            return "completed" if any((d.get("extracted_text") or "").strip() for d in docs) else "failed"
        if dept_id == "content_studio":
            if not dubs:
                return "not_started"
            if any(d.get("status") == "completed" for d in dubs):
                return "completed"
            if any(d.get("status") == "failed" for d in dubs):
                return "failed"
            return "in_progress"
        if dept_id == "dictate_division":
            runs = [e for e in case_execs if e["product_key"] == "dictate"]
            if not runs:
                return "not_started"
            return "completed" if any(r["status"] == "succeeded" for r in runs) else "failed"
        if dept_id == "token_factory_lab":
            runs = [e for e in case_execs if e["product_key"] == "token_factory"]
            if not runs:
                return "not_started"
            return "completed" if any(r["status"] == "succeeded" for r in runs) else "failed"
        if dept_id in ("pronounce_iq", "voice_chaos_lab"):
            runs = [v for v in investigations if v["department_id"] == dept_id]
            if not runs:
                return "not_started"
            return "completed" if any(r["status"] == "succeeded" for r in runs) else "failed"
        if dept_id == "emotionos":
            inv_runs = [v for v in investigations if v["department_id"] == "emotionos"]
            ins_runs = [i for i in case_insps if i.get("department_id") == "emotionos"]
            if not inv_runs and not ins_runs:
                return "not_started"
            if any(r["status"] == "succeeded" for r in ins_runs) or any(
                r["status"] == "succeeded" for r in inv_runs
            ):
                return "completed"
            if any(r["status"] == "blocked" for r in ins_runs):
                return "blocked"
            return "failed"
        runs = [i for i in case_insps if i.get("department_id") == dept_id]
        if not runs:
            return "not_started"
        if any(r["status"] == "succeeded" for r in runs):
            return "completed"
        if any(r["status"] == "blocked" for r in runs):
            return "blocked"
        return "failed"

    def _evaluate_verdict(
        self,
        *,
        measured_evidence: Dict[str, Any],
        wer_values: List[float],
        warnings: List[str],
        missing_evidence: List[str],
    ) -> tuple[str, str]:
        succ = measured_evidence["succeeded_inspections"]
        fail = measured_evidence["failed_inspections"]
        blocked = measured_evidence["blocked_inspections"]

        if succ == 0 and fail == 0 and blocked == 0:
            return (
                "INCONCLUSIVE",
                "No executed inspections attached to this case yet. Mandatory evidence is missing.",
            )
        if succ == 0 and fail > 0:
            return (
                "FAILURE",
                "All attempted inspections on this case failed with zero succeeded audio artifacts.",
            )
        if succ == 0 and blocked > 0:
            return (
                "INCONCLUSIVE",
                "Inspections were blocked (credentials/entitlement); cannot establish model quality.",
            )
        if any(w > 0.35 for w in wer_values):
            return (
                "NEEDS REVIEW",
                "Severe Saaras transcript discrepancy (WER > 0.35) detected; human listening review required.",
            )
        if warnings or missing_evidence:
            return (
                "PASS WITH WARNINGS",
                (
                    f"Case produced {succ} succeeded inspection(s) with {len(warnings)} warning(s) "
                    f"and {len(missing_evidence)} missing evidence note(s). API success alone does not "
                    "prove subjective voice quality."
                ),
            )
        return (
            "PASS",
            "All recorded evidence checks succeeded without warnings or missing required artifacts.",
        )
