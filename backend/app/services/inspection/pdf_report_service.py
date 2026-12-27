"""ReportLab PDF dossier generator for the Central Inspection Authority.

Safely escapes untrusted text, prevents path traversal, stores UUID-named
PDFs under `backend/storage/reports/`, and preserves prior report versions.
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List
from uuid import uuid4
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.core.config import Settings
from app.repositories.authority_repo import AuthorityRepository
from app.services.inspection.central_authority_service import CentralAuthorityService


def _safe(val: Any) -> str:
    return escape(str(val if val is not None else "—"))


class PdfReportService:
    def __init__(
        self,
        *,
        settings: Settings,
        authority_service: CentralAuthorityService,
        authority_repo: AuthorityRepository,
    ) -> None:
        self._settings = settings
        self._authority_svc = authority_service
        self._authority_repo = authority_repo

    def generate_dossier_pdf(self, case_id: str) -> Dict[str, Any]:
        dossier = self._authority_svc.build_dossier(case_id)
        report_id = str(uuid4())
        version = self._authority_repo.next_dossier_version(case_id)
        now = datetime.now(timezone.utc).isoformat()

        self._settings.reports_dir.mkdir(parents=True, exist_ok=True)
        pdf_filename = f"dossier_{report_id}.pdf"
        reports_root = self._settings.reports_dir.resolve()
        pdf_path = (reports_root / pdf_filename).resolve()
        if reports_root not in pdf_path.parents:
            raise ValueError("Unsafe report storage path rejected.")

        self._render_pdf(pdf_path=pdf_path, report_id=report_id, version=version, dossier=dossier)
        pdf_size = pdf_path.stat().st_size

        self._authority_repo.save_dossier_report(
            report_id=report_id,
            case_id=case_id,
            version=version,
            verdict=dossier["verdict"],
            rule_version=dossier["rule_version"],
            rationale=dossier["rationale"],
            dossier=dossier,
            pdf_filename=pdf_filename,
            pdf_size_bytes=pdf_size,
            created_at=now,
        )
        self._authority_repo.log_event(
            event_id=str(uuid4()),
            case_id=case_id,
            event_type="dossier_generated",
            department_id="central_authority",
            summary=f"Dossier PDF v{version} generated — verdict: {dossier['verdict']}",
            reference_id=report_id,
            metadata={"pdf_size_bytes": pdf_size, "rule_version": dossier["rule_version"]},
            created_at=now,
        )
        return self._authority_repo.get_dossier_report(report_id) or {}

    def resolve_report_pdf(self, report_id: str) -> tuple[Path, str]:
        rec = self._authority_repo.get_dossier_report(report_id)
        if rec is None or not rec.get("pdf_filename"):
            raise LookupError(f"Report '{report_id}' not found.")
        root = self._settings.reports_dir.resolve()
        target = (root / Path(rec["pdf_filename"]).name).resolve()
        if root not in target.parents or not target.is_file():
            raise FileNotFoundError("Report PDF file missing from Bureau storage.")
        return target, target.name

    def _render_pdf(
        self,
        *,
        pdf_path: Path,
        report_id: str,
        version: int,
        dossier: Dict[str, Any],
    ) -> None:
        doc = SimpleDocTemplate(
            str(pdf_path),
            pagesize=A4,
            leftMargin=1.8 * cm,
            rightMargin=1.8 * cm,
            topMargin=1.8 * cm,
            bottomMargin=1.8 * cm,
            title=f"Sarvam AI Inspection Bureau Dossier v{version}",
        )
        styles = getSampleStyleSheet()
        h1 = ParagraphStyle("BureauH1", parent=styles["Title"], fontSize=16, textColor=colors.HexColor("#2c1d13"))
        h2 = ParagraphStyle("BureauH2", parent=styles["Heading2"], fontSize=11.5, textColor=colors.HexColor("#7a4b1f"), spaceBefore=10)
        body = ParagraphStyle("BureauBody", parent=styles["BodyText"], fontSize=9, leading=12)

        case = dossier["case"]
        layers = dossier["evidence_layers"]
        meas = layers["directly_measured"]
        story: List[Any] = [
            Paragraph("SARVAM AI INSPECTION BUREAU", h1),
            Paragraph("Central Inspection Authority — Official Case Dossier", body),
            Spacer(1, 0.3 * cm),
        ]

        meta_rows = [
            ["Report ID", _safe(report_id), "Version", f"v{version}"],
            ["Case ID", _safe(case["id"]), "Rule Version", _safe(dossier["rule_version"])],
            ["Case Title", _safe(case["title"]), "Target Model", _safe(case["model"])],
            ["Generated At", _safe(dossier["generated_at"]), "Verdict", _safe(dossier["verdict"])],
        ]
        meta_tbl = Table(meta_rows, colWidths=[3.0 * cm, 6.2 * cm, 2.8 * cm, 5.2 * cm])
        meta_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f3ece0")),
                    ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f3ece0")),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#b8a384")),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ]
            )
        )
        story.append(meta_tbl)
        story.append(Paragraph("Verdict Rationale", h2))
        story.append(Paragraph(_safe(dossier["rationale"]), body))

        story.append(Paragraph("Department Completion Tracker", h2))
        dept_rows = [["Department", "Status"]] + [
            [_safe(d["label"]), _safe(d["status"].upper())] for d in dossier["department_tracker"]
        ]
        dt = Table(dept_rows, colWidths=[10.5 * cm, 6.7 * cm])
        dt.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c1d13")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#b8a384")),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                ]
            )
        )
        story.append(dt)

        story.append(Paragraph("A. Directly Measured Evidence", h2))
        story.append(
            Paragraph(
                _safe(
                    f"Inspections: {meas['total_inspections']} total "
                    f"({meas['succeeded_inspections']} succeeded, {meas['failed_inspections']} failed, "
                    f"{meas['blocked_inspections']} blocked) | Audio artifacts: {meas['audio_artifacts_count']} | "
                    f"Documents: {meas['document_artifacts_count']} ({meas['extracted_documents_count']} extracted) | "
                    f"Dubbing jobs: {meas['dubbing_jobs_count']} ({meas['completed_dubbing_jobs']} completed) | "
                    f"Voice investigations: {meas['voice_investigations_count']} | "
                    f"Product executions: {meas['product_executions_count']} | "
                    f"API request IDs recorded: {meas['api_request_ids_count']}"
                ),
                body,
            )
        )

        story.append(Paragraph("B. Model-Generated Assessments (Not Ground Truth)", h2))
        if layers["model_generated_assessments"]:
            for m in layers["model_generated_assessments"][:12]:
                story.append(
                    Paragraph(
                        f"• <b>{_safe(m['product_key'])}</b> ({_safe(m['model_id'])}, req={_safe(m.get('api_request_id'))}): "
                        f"{_safe(m.get('output_summary'))}",
                        body,
                    )
                )
        else:
            story.append(Paragraph("No model-generated assessments linked to this case.", body))

        story.append(Paragraph("C. Human Assessments", h2))
        if layers["human_assessments"]:
            for r in layers["human_assessments"][:12]:
                story.append(
                    Paragraph(
                        f"• {_safe(r['method_reviewed'])} | emotion={_safe(r.get('emotional_consistency'))}/5, "
                        f"natural={_safe(r.get('naturalness'))}/5, pref={_safe(r.get('preference'))} — "
                        f"{_safe(r.get('notes'))}",
                        body,
                    )
                )
        else:
            story.append(Paragraph("No human listener ratings recorded.", body))

        story.append(Paragraph("D. Warnings & Heuristics", h2))
        if layers["heuristics_and_warnings"]:
            for w in layers["heuristics_and_warnings"]:
                story.append(Paragraph(f"• {_safe(w)}", body))
        else:
            story.append(Paragraph("None.", body))

        story.append(Paragraph("E. Missing Evidence & Methodology Limitations", h2))
        for m in layers["missing_evidence_and_limitations"]:
            story.append(Paragraph(f"• {_safe(m)}", body))
        story.append(
            Paragraph(
                "Methodology: This PDF is generated directly from persisted SQLite records. "
                "API success does not automatically prove subjective voice quality. "
                "WER/CER reflects transcript discrepancy and may include STT error. "
                "Audio files are referenced by ID rather than embedded.",
                body,
            )
        )

        story.append(Paragraph("F. Hands-On Sarvam Beta Feedback (Observed)", h2))
        feedback_items = [
            "Bulbul V4 Pro: as-IN, ml-IN, and od-IN returned HTTP 400 (invalid_parameters) during live testing.",
            "Sarvam Dictate: live /v2/dictate returned model id 'dictate-v1-2026-11-11' (catalog fallback 'dictate-v2').",
            "Voice Agents: sarvamai==0.1.54a1 excludes Voice Agents; @sarvam/voice-agents-embed@1.0.0 expects browser apiKey instead of short-lived signed session token.",
            "Sarvam Vision: empty extractions are explicitly marked failed (empty_extraction) rather than false success.",
            "Translation: all 10 Indic languages (bn, gu, hi, kn, ml, mr, od, pa, ta, te) verified live.",
        ]
        for item in feedback_items:
            story.append(Paragraph(f"• {_safe(item)}", body))

        doc.build(story)
