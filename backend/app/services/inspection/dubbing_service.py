"""Service layer for Phase D Content Studio (Sarvam Dubbing API)."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
import json
import mimetypes
import uuid
import wave

from app.core.config import Settings
from app.integrations.sarvam.dubbing import (
    DUBBING_SUPPORTED_TARGET_LANGUAGES,
    DUBBING_TERMINAL_STATES,
    SarvamDubbingClient,
)
from app.repositories.dubbing_repo import DubbingRepository
from app.repositories.execution_repo import ExecutionRepository
from app.repositories.inspection_repo import InspectionRepository

DUBBING_RATE_INR_PER_MIN = 40.0  # Starter PAYG rate (editor_flow=False)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _probe_wav_duration_seconds(path: Path) -> Optional[float]:
    if path.suffix.lower() != ".wav":
        return None
    try:
        with wave.open(str(path), "rb") as wf:
            frames = wf.getnframes()
            rate = wf.getframerate()
            if rate > 0:
                return round(frames / float(rate), 2)
    except Exception:
        return None
    return None


def _estimate_cost_inr(
    duration_seconds: Optional[float], target_count: int
) -> Optional[float]:
    if duration_seconds is None or duration_seconds <= 0 or target_count <= 0:
        return None
    billed_seconds = max(1, int(round(duration_seconds)))
    return round((billed_seconds / 60.0) * DUBBING_RATE_INR_PER_MIN * target_count, 2)


def _safe_export_ext(export_type: str, content_type: str) -> str:
    if export_type == "srt":
        return ".srt"
    if export_type == "video":
        return ".mp4"
    guessed = mimetypes.guess_extension(content_type or "")
    if guessed in {".wav", ".mp3", ".m4a", ".mp4", ".ogg"}:
        return guessed
    return ".wav"


def _resolve_contained_path(root: Path, raw_path: str) -> Optional[Path]:
    try:
        candidate = Path(raw_path)
        resolved = candidate.resolve() if candidate.is_absolute() else (root / raw_path).resolve()
        root_resolved = root.resolve()
        if resolved.is_relative_to(root_resolved) and resolved.is_file():
            return resolved
    except Exception:
        return None
    return None


class DubbingService:
    def __init__(
        self,
        *,
        settings: Settings,
        inspection_repo: InspectionRepository,
        exec_repo: ExecutionRepository,
        dubbing_repo: DubbingRepository,
        dubbing_client: SarvamDubbingClient,
    ) -> None:
        self._settings = settings
        self._inspection_repo = inspection_repo
        self._exec_repo = exec_repo
        self._dubbing_repo = dubbing_repo
        self._client = dubbing_client

    def list_eligible_sources(self, limit: int = 25) -> List[Dict[str, Any]]:
        """List saved Bulbul audio artifacts eligible for dubbing without copying files."""
        inspections = self._inspection_repo.list_inspections(limit=limit)
        sources: List[Dict[str, Any]] = []
        for ins in inspections:
            if ins.get("status") != "succeeded":
                continue
            artifact = ins.get("audio_artifact")
            if not artifact:
                continue
            raw_path = artifact.get("storage_path")
            if not raw_path:
                continue
            p = _resolve_contained_path(self._settings.audio_dir, raw_path)
            if p is None:
                p = _resolve_contained_path(self._settings.storage_root, raw_path)
            if p is None:
                continue
            duration_s = _probe_wav_duration_seconds(p)
            sources.append(
                {
                    "inspection_id": ins["id"],
                    "case_id": ins.get("case_id"),
                    "department_id": ins.get("department_id"),
                    "audio_id": artifact.get("id"),
                    "filename": p.name,
                    "mime_type": artifact.get("mime_type") or "audio/wav",
                    "file_size_bytes": artifact.get("file_size_bytes") or p.stat().st_size,
                    "duration_seconds": duration_s,
                    "source_language_code": ins.get("target_language_code") or "en-IN",
                    "text_preview": (ins.get("text") or "")[:140],
                    "created_at": ins.get("created_at"),
                }
            )
        return sources

    def create_and_start_from_inspection(
        self,
        *,
        inspection_id: str,
        target_language_codes: List[str],
        source_language_code: Optional[str] = None,
        export_options: Optional[List[str]] = None,
        voice_cloning: bool = True,
        register: Optional[str] = None,
        pace_preset: Optional[str] = None,
        case_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        cleaned_targets: List[str] = []
        for code in target_language_codes:
            c = code.strip()
            if c and c not in cleaned_targets:
                cleaned_targets.append(c)
        if not cleaned_targets:
            raise ValueError("Select at least one target language code.")
        invalid = [c for c in cleaned_targets if c not in DUBBING_SUPPORTED_TARGET_LANGUAGES]
        if invalid:
            raise ValueError(f"Unsupported target language code(s): {', '.join(invalid)}")

        exports_req = export_options or ["audio"]
        for opt in exports_req:
            if opt not in {"audio", "video", "srt"}:
                raise ValueError(f"Unsupported export option: {opt}")

        ins = self._inspection_repo.get_inspection(inspection_id)
        if ins is None:
            raise LookupError(f"Inspection '{inspection_id}' not found.")
        if ins.get("status") != "succeeded" or not ins.get("audio_artifact"):
            raise ValueError("Selected inspection does not have a succeeded audio artifact.")

        artifact = ins["audio_artifact"]
        file_path = _resolve_contained_path(self._settings.audio_dir, artifact["storage_path"])
        if file_path is None:
            file_path = _resolve_contained_path(self._settings.storage_root, artifact["storage_path"])
        if file_path is None:
            raise FileNotFoundError("Saved source audio file is missing from Bureau storage.")

        src_lang = (source_language_code or ins.get("target_language_code") or "en-IN").strip()
        mime_type = artifact.get("mime_type") or mimetypes.guess_type(file_path.name)[0] or "audio/wav"
        duration_s = _probe_wav_duration_seconds(file_path)
        est_cost = _estimate_cost_inr(duration_s, len(cleaned_targets))
        linked_case_id = case_id or ins.get("case_id")

        now = _utc_now()
        record_id = str(uuid.uuid4())
        execution_id = str(uuid.uuid4())
        total_ms = 0

        # 1. Create job (always editor_flow=False for automated Bureau API export)
        create_res = self._client.create_job(
            source_language_code=src_lang,
            target_language_codes=cleaned_targets,
            export_options=exports_req,
            voice_cloning=voice_cloning,
            pace_preset=pace_preset,
            register=register,
            job_name=f"bureau-{inspection_id[:8]}-{record_id[:6]}",
            editor_flow=False,
        )
        total_ms += create_res.duration_ms

        if create_res.outcome != "succeeded":
            return self._record_failure(
                record_id=record_id,
                execution_id=execution_id,
                job_id=None,
                case_id=linked_case_id,
                inspection_id=inspection_id,
                source_audio_id=artifact.get("id"),
                source_filename=file_path.name,
                source_storage_path=str(file_path),
                source_duration_seconds=duration_s,
                src_lang=src_lang,
                cleaned_targets=cleaned_targets,
                exports_req=exports_req,
                voice_cloning=voice_cloning,
                register=register,
                pace_preset=pace_preset,
                status=create_res.outcome,
                http_status=create_res.http_status,
                api_request_id=create_res.api_request_id,
                warnings=create_res.warnings,
                duration_ms=total_ms,
                error_code=create_res.error_code,
                error_message=create_res.error_message,
                error_details=create_res.error_details,
                est_cost=est_cost,
                now=now,
            )

        job_id = str(create_res.output["job_id"])
        upload_url = create_res.output.get("upload_url")
        if not upload_url:
            return self._record_failure(
                record_id=record_id,
                execution_id=execution_id,
                job_id=job_id,
                case_id=linked_case_id,
                inspection_id=inspection_id,
                source_audio_id=artifact.get("id"),
                source_filename=file_path.name,
                source_storage_path=str(file_path),
                source_duration_seconds=duration_s,
                src_lang=src_lang,
                cleaned_targets=cleaned_targets,
                exports_req=exports_req,
                voice_cloning=voice_cloning,
                register=register,
                pace_preset=pace_preset,
                status="failed",
                http_status=502,
                api_request_id=create_res.api_request_id,
                warnings=create_res.warnings,
                duration_ms=total_ms,
                error_code="missing_upload_url",
                error_message="Sarvam Dubbing API did not return an upload_url.",
                error_details=None,
                est_cost=est_cost,
                now=now,
            )

        # 2. Upload media to signed Azure Blob URL (NO API key sent)
        upload_res = self._client.upload_media(
            upload_url=upload_url,
            file_path=file_path,
            content_type=mime_type,
        )
        total_ms += upload_res.duration_ms
        if upload_res.outcome != "succeeded":
            return self._record_failure(
                record_id=record_id,
                execution_id=execution_id,
                job_id=job_id,
                case_id=linked_case_id,
                inspection_id=inspection_id,
                source_audio_id=artifact.get("id"),
                source_filename=file_path.name,
                source_storage_path=str(file_path),
                source_duration_seconds=duration_s,
                src_lang=src_lang,
                cleaned_targets=cleaned_targets,
                exports_req=exports_req,
                voice_cloning=voice_cloning,
                register=register,
                pace_preset=pace_preset,
                status=upload_res.outcome,
                http_status=upload_res.http_status,
                api_request_id=create_res.api_request_id,
                warnings=create_res.warnings,
                duration_ms=total_ms,
                error_code=upload_res.error_code,
                error_message=upload_res.error_message,
                error_details=upload_res.error_details,
                est_cost=est_cost,
                now=now,
            )

        # 3. Start job
        start_res = self._client.start_job(job_id)
        total_ms += start_res.duration_ms
        if start_res.outcome != "succeeded":
            return self._record_failure(
                record_id=record_id,
                execution_id=execution_id,
                job_id=job_id,
                case_id=linked_case_id,
                inspection_id=inspection_id,
                source_audio_id=artifact.get("id"),
                source_filename=file_path.name,
                source_storage_path=str(file_path),
                source_duration_seconds=duration_s,
                src_lang=src_lang,
                cleaned_targets=cleaned_targets,
                exports_req=exports_req,
                voice_cloning=voice_cloning,
                register=register,
                pace_preset=pace_preset,
                status=start_res.outcome,
                http_status=start_res.http_status,
                api_request_id=start_res.api_request_id or create_res.api_request_id,
                warnings=start_res.warnings,
                duration_ms=total_ms,
                error_code=start_res.error_code,
                error_message=start_res.error_message,
                error_details=start_res.error_details,
                est_cost=est_cost,
                now=now,
            )

        initial_status = str(start_res.output.get("status") or "queued")
        evidence_path = self._write_evidence(
            execution_id=execution_id,
            payload={
                "product_key": "content_studio",
                "record_id": record_id,
                "job_id": job_id,
                "case_id": linked_case_id,
                "inspection_id": inspection_id,
                "source_filename": file_path.name,
                "source_duration_seconds": duration_s,
                "source_language_code": src_lang,
                "target_language_codes": cleaned_targets,
                "export_options": exports_req,
                "voice_cloning": voice_cloning,
                "editor_flow": False,
                "estimated_cost_inr": est_cost,
                "status": initial_status,
                "duration_ms": total_ms,
                "created_at": now,
            },
        )

        self._exec_repo.save_execution(
            execution_id=execution_id,
            inspection_id=inspection_id,
            product_key="content_studio",
            model_id="dubbing-api",
            operation="dubbing.create_upload_start",
            status="running",
            language_code=",".join(cleaned_targets),
            input_ref=f"inspection:{inspection_id}",
            input_payload={
                "case_id": linked_case_id,
                "source_audio_id": artifact.get("id"),
                "source_filename": file_path.name,
                "source_language_code": src_lang,
                "target_language_codes": cleaned_targets,
                "export_options": exports_req,
                "voice_cloning": voice_cloning,
                "editor_flow": False,
                "estimated_cost_inr": est_cost,
            },
            output_payload={
                "job_id": job_id,
                "status": initial_status,
                "downloaded_exports": [],
            },
            metrics={
                "source_duration_seconds": duration_s,
                "target_language_count": len(cleaned_targets),
                "estimated_cost_inr": est_cost,
            },
            evidence_path=evidence_path,
            http_status=200,
            api_request_id=job_id,
            warnings=[],
            duration_ms=total_ms,
            error_code=None,
            error_message=None,
            error_details=None,
            created_at=now,
        )

        self._dubbing_repo.create_record(
            record_id=record_id,
            job_id=job_id,
            case_id=linked_case_id,
            inspection_id=inspection_id,
            execution_id=execution_id,
            source_audio_id=artifact.get("id"),
            source_filename=file_path.name,
            source_storage_path=str(file_path),
            source_duration_seconds=duration_s,
            source_language_code=src_lang,
            target_language_codes=cleaned_targets,
            export_options=exports_req,
            voice_cloning=voice_cloning,
            editor_flow=False,
            register=register,
            pace_preset=pace_preset,
            status=initial_status,
            current_step="queued",
            current_step_label="Queued for dubbing",
            progress=5,
            exports=[],
            downloaded_exports=[],
            api_request_id=job_id,
            error_code=None,
            error_message=None,
            duration_ms=total_ms,
            created_at=now,
            updated_at=now,
        )
        return self._dubbing_repo.get_by_id(record_id) or {}

    def refresh_job(self, record_id: str) -> Dict[str, Any]:
        """Poll Sarvam live status + export status and download any completed exports."""
        rec = self._dubbing_repo.get_by_id(record_id)
        if rec is None:
            raise LookupError(f"Dubbing job '{record_id}' not found.")
        job_id = rec.get("job_id")
        if not job_id:
            return rec

        live_res = self._client.get_live_status(job_id)
        now = _utc_now()
        if live_res.outcome != "succeeded":
            self._dubbing_repo.update_status(
                record_id,
                status=rec["status"],
                current_step=rec.get("current_step"),
                current_step_label=rec.get("current_step_label"),
                progress=rec.get("progress", 0),
                exports=rec.get("exports", []),
                downloaded_exports=rec.get("downloaded_exports", []),
                error_code=live_res.error_code,
                error_message=live_res.error_message,
                updated_at=now,
            )
            return self._dubbing_repo.get_by_id(record_id) or rec

        new_status = str(live_res.output.get("status") or rec["status"])
        current_step = live_res.output.get("current_step")
        current_step_label = live_res.output.get("current_step_label")
        progress = int(live_res.output.get("progress") or 0)
        error_message = live_res.output.get("error_message")
        error_code = "job_failed" if new_status in {"failed", "deleted"} else None

        exports: List[Dict[str, Any]] = rec.get("exports", [])
        downloaded: List[Dict[str, Any]] = list(rec.get("downloaded_exports", []))
        downloaded_keys = {
            (d.get("target_language"), d.get("export_type")) for d in downloaded
        }

        if new_status in {"completed", "partial_failure"} or progress >= 85:
            exp_res = self._client.get_export_status(job_id)
            if exp_res.outcome == "succeeded":
                exports = exp_res.output.get("exports", [])
                for item in exports:
                    if item.get("status") != "completed":
                        continue
                    dl_url = item.get("download_url")
                    if not dl_url:
                        continue
                    key = (item.get("target_language"), item.get("export_type"))
                    if key in downloaded_keys:
                        continue
                    ext = _safe_export_ext(str(item.get("export_type")), "audio/wav")
                    export_file_id = str(uuid.uuid4())
                    dest = self._settings.dubbing_dir / f"{export_file_id}{ext}"
                    try:
                        dl_info = self._client.download_export(
                            download_url=dl_url,
                            dest_path=dest,
                            max_bytes=self._settings.max_dubbing_export_bytes,
                        )
                        downloaded.append(
                            {
                                "id": export_file_id,
                                "export_id": item.get("id"),
                                "target_language": item.get("target_language"),
                                "export_type": item.get("export_type"),
                                "filename": dest.name,
                                "storage_path": str(dest),
                                "content_type": dl_info["content_type"],
                                "file_size_bytes": dl_info["bytes"],
                                "downloaded_at": now,
                            }
                        )
                        downloaded_keys.add(key)
                    except Exception as exc:
                        if not error_message:
                            error_message = f"Export download failed: {type(exc).__name__}"
                        error_code = error_code or "export_download_failed"

        # Strip signed download_url from persisted exports so expiring URLs aren't relied on
        sanitized_exports = [
            {k: v for k, v in e.items() if k != "download_url"} for e in exports
        ]

        self._dubbing_repo.update_status(
            record_id,
            status=new_status,
            current_step=current_step,
            current_step_label=current_step_label,
            progress=progress,
            exports=sanitized_exports,
            downloaded_exports=downloaded,
            error_code=error_code,
            error_message=error_message,
            updated_at=now,
        )

        # Record terminal verification row in product_executions once completed/partial_failure
        if new_status in {"completed", "partial_failure"} and downloaded:
            exec_status = "succeeded"
            already_verified = any(
                e.get("operation") == "dubbing.export_completed"
                and (e.get("output_payload") or {}).get("job_id") == job_id
                for e in self._exec_repo.list_executions(product_key="content_studio", limit=20)
            )
            if not already_verified:
                verify_exec_id = str(uuid.uuid4())
                evidence_path = self._write_evidence(
                    execution_id=verify_exec_id,
                    payload={
                        "product_key": "content_studio",
                        "record_id": record_id,
                        "job_id": job_id,
                        "case_id": rec.get("case_id"),
                        "inspection_id": rec.get("inspection_id"),
                        "status": new_status,
                        "downloaded_exports": [
                            {k: v for k, v in d.items() if k != "storage_path"}
                            for d in downloaded
                        ],
                        "completed_at": now,
                    },
                )
                self._exec_repo.save_execution(
                    execution_id=verify_exec_id,
                    inspection_id=rec.get("inspection_id"),
                    product_key="content_studio",
                    model_id="dubbing-api",
                    operation="dubbing.export_completed",
                    status=exec_status,
                    language_code=",".join(rec.get("target_language_codes") or []),
                    input_ref=f"dubbing_job:{job_id}",
                    input_payload={
                        "case_id": rec.get("case_id"),
                        "source_language_code": rec.get("source_language_code"),
                        "target_language_codes": rec.get("target_language_codes"),
                    },
                    output_payload={
                        "job_id": job_id,
                        "status": new_status,
                        "export_count": len(downloaded),
                    },
                    metrics={
                        "progress": progress,
                        "export_count": len(downloaded),
                    },
                    evidence_path=evidence_path,
                    http_status=200,
                    api_request_id=job_id,
                    warnings=["partial_failure"] if new_status == "partial_failure" else [],
                    duration_ms=live_res.duration_ms,
                    error_code=None,
                    error_message=None,
                    error_details=None,
                    created_at=now,
                )

        return self._dubbing_repo.get_by_id(record_id) or rec

    def list_jobs(self, case_id: Optional[str] = None, limit: int = 25) -> List[Dict[str, Any]]:
        return self._dubbing_repo.list_jobs(case_id=case_id, limit=limit)

    def get_job(self, record_id: str) -> Optional[Dict[str, Any]]:
        return self._dubbing_repo.get_by_id(record_id)

    def resolve_export_file(self, record_id: str, export_id: str) -> tuple[Path, str, str]:
        rec = self._dubbing_repo.get_by_id(record_id)
        if rec is None:
            raise LookupError(f"Dubbing job '{record_id}' not found.")
        for item in rec.get("downloaded_exports", []):
            if item.get("id") == export_id:
                p = _resolve_contained_path(self._settings.dubbing_dir, item.get("storage_path", ""))
                if p is None:
                    raise FileNotFoundError("Downloaded export file not found on disk.")
                ct = item.get("content_type") or ""
                if not ct or ct == "binary/octet-stream" or ct == "application/octet-stream":
                    ct = mimetypes.guess_type(p.name)[0] or "audio/wav"
                return p, ct, item.get("filename") or p.name
        raise LookupError(f"Export '{export_id}' not found on dubbing job '{record_id}'.")

    def is_terminal(self, status: str) -> bool:
        return status in DUBBING_TERMINAL_STATES

    def _record_failure(
        self,
        *,
        record_id: str,
        execution_id: str,
        job_id: Optional[str],
        case_id: Optional[str],
        inspection_id: str,
        source_audio_id: Optional[str],
        source_filename: str,
        source_storage_path: str,
        source_duration_seconds: Optional[float],
        src_lang: str,
        cleaned_targets: List[str],
        exports_req: List[str],
        voice_cloning: bool,
        register: Optional[str],
        pace_preset: Optional[str],
        status: str,
        http_status: Optional[int],
        api_request_id: Optional[str],
        warnings: List[Any],
        duration_ms: int,
        error_code: Optional[str],
        error_message: Optional[str],
        error_details: Optional[Dict[str, Any]],
        est_cost: Optional[float],
        now: str,
    ) -> Dict[str, Any]:
        self._exec_repo.save_execution(
            execution_id=execution_id,
            inspection_id=inspection_id,
            product_key="content_studio",
            model_id="dubbing-api",
            operation="dubbing.create_upload_start",
            status=status,
            language_code=",".join(cleaned_targets),
            input_ref=f"inspection:{inspection_id}",
            input_payload={
                "case_id": case_id,
                "source_filename": source_filename,
                "source_language_code": src_lang,
                "target_language_codes": cleaned_targets,
                "estimated_cost_inr": est_cost,
            },
            output_payload={"job_id": job_id} if job_id else None,
            metrics={"source_duration_seconds": source_duration_seconds},
            evidence_path=None,
            http_status=http_status,
            api_request_id=api_request_id or job_id,
            warnings=warnings,
            duration_ms=duration_ms,
            error_code=error_code,
            error_message=error_message,
            error_details=error_details,
            created_at=now,
        )
        self._dubbing_repo.create_record(
            record_id=record_id,
            job_id=job_id,
            case_id=case_id,
            inspection_id=inspection_id,
            execution_id=execution_id,
            source_audio_id=source_audio_id,
            source_filename=source_filename,
            source_storage_path=source_storage_path,
            source_duration_seconds=source_duration_seconds,
            source_language_code=src_lang,
            target_language_codes=cleaned_targets,
            export_options=exports_req,
            voice_cloning=voice_cloning,
            editor_flow=False,
            register=register,
            pace_preset=pace_preset,
            status=status,
            current_step="failed",
            current_step_label=error_message or "Failed",
            progress=0,
            exports=[],
            downloaded_exports=[],
            api_request_id=api_request_id or job_id,
            error_code=error_code,
            error_message=error_message,
            duration_ms=duration_ms,
            created_at=now,
            updated_at=now,
        )
        return self._dubbing_repo.get_by_id(record_id) or {}

    def _write_evidence(self, *, execution_id: str, payload: Dict[str, Any]) -> str:
        self._settings.evidence_dir.mkdir(parents=True, exist_ok=True)
        path = self._settings.evidence_dir / f"{execution_id}.json"
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return str(path)
