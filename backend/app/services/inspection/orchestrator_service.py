"""Day 4 Bureau Orchestrator & Cross-Model Translation -> Bulbul -> Saaras Chain.

Deterministic, capability-aware workflow engine reusing existing Sarvam adapters.
Zero silent model fallbacks; skips unsupported combinations explicitly.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

from app.core.config import Settings
from app.models.bulbul_catalog import SUPPORTED_LANGUAGES, SUPPORTED_SPEAKERS
from app.repositories.authority_repo import AuthorityRepository
from app.schemas.inspection import BulbulGenerateRequest
from app.services.inspection.speech_evaluation import SpeechEvaluationService
from app.services.inspection.translation_evaluation import TranslationEvaluationService
from app.services.inspection_service import InspectionService

BULBUL_SUPPORTED_CODES = {l["code"] for l in SUPPORTED_LANGUAGES}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _default_speaker_for(lang_code: str) -> Optional[str]:
    for s in SUPPORTED_SPEAKERS:
        if lang_code in s["language_codes"]:
            return s["id"]
    return None


CAPABILITY_REGISTRY: Dict[str, Dict[str, Any]] = {
    "translation": {
        "department_id": "translation_division",
        "products": ["mayura", "sarvam_translate"],
        "requires": ["text", "source_language_code", "target_language_code"],
    },
    "speech_generation": {
        "department_id": "bulbul_breaker",
        "products": ["bulbul"],
        "requires": ["text", "target_language_code", "speaker"],
    },
    "speech_transcription": {
        "department_id": "saaras_division",
        "products": ["saaras"],
        "requires": ["audio_artifact"],
    },
    "document_parsing": {
        "department_id": "document_intelligence",
        "products": ["sarvam_vision"],
        "requires": ["document_file"],
    },
    "dubbing": {
        "department_id": "content_studio",
        "products": ["content_studio"],
        "requires": ["audio_artifact", "target_language_code"],
    },
    "evidence_analysis": {
        "department_id": "central_authority",
        "products": ["sarvam_105b", "sarvam_prism"],
        "requires": ["case_id"],
    },
}


class BureauOrchestratorService:
    def __init__(
        self,
        *,
        settings: Settings,
        translation_service: TranslationEvaluationService,
        inspection_service: InspectionService,
        speech_service: SpeechEvaluationService,
        authority_repo: AuthorityRepository,
    ) -> None:
        self._settings = settings
        self._translate = translation_service
        self._inspection_svc = inspection_service
        self._speech_svc = speech_service
        self._authority = authority_repo

    def build_plan(
        self,
        *,
        objective: str,
        required_capabilities: List[str],
        source_language_code: str = "en-IN",
        target_language_code: str = "hi-IN",
    ) -> Dict[str, Any]:
        selected: List[Dict[str, Any]] = []
        skipped: List[Dict[str, str]] = []
        unsupported: List[str] = []

        for cap in required_capabilities:
            spec = CAPABILITY_REGISTRY.get(cap)
            if spec is None:
                unsupported.append(cap)
                skipped.append({"capability": cap, "reason": "Unknown capability in registry."})
                continue
            if cap == "speech_generation" and target_language_code not in BULBUL_SUPPORTED_CODES:
                skipped.append(
                    {
                        "capability": cap,
                        "reason": (
                            f"bulbul:v4-pro catalog does not support '{target_language_code}'. "
                            "No silent fallback applied."
                        ),
                    }
                )
                continue
            selected.append(
                {
                    "capability": cap,
                    "department_id": spec["department_id"],
                    "products": spec["products"],
                    "requires": spec["requires"],
                    "order": len(selected) + 1,
                }
            )

        return {
            "objective": objective,
            "source_language_code": source_language_code,
            "target_language_code": target_language_code,
            "selected_stages": selected,
            "skipped_stages": skipped,
            "unsupported_capabilities": unsupported,
            "api_key_configured": self._settings.has_sarvam_key,
        }

    def run_translation_speech_chain(
        self,
        *,
        source_text: str,
        source_language_code: str,
        target_language_code: str,
        case_id: Optional[str] = None,
        use_product_for_tts: str = "sarvam_translate",
        speaker: Optional[str] = None,
        run_mayura: bool = True,
        run_formal: bool = True,
    ) -> Dict[str, Any]:
        """Execute Mayura / Sarvam-Translate -> Bulbul (if supported) -> Saaras chain."""
        now = _utc_now()
        orch_id = str(uuid4())
        stages: List[Dict[str, Any]] = []
        chosen_translated_text: Optional[str] = None
        chosen_provider: Optional[str] = None

        # 1. Mayura conversational translation
        if run_mayura:
            m_res = self._translate.run_single(
                product_key="mayura",
                text=source_text,
                source_language_code=source_language_code,
                target_language_code=target_language_code,
                mode="modern-colloquial",
            )
            ok = m_res["status"] == "succeeded"
            stages.append(
                {
                    "stage": "mayura_translation",
                    "product_key": "mayura",
                    "model_id": m_res["model_id"],
                    "status": "PASS" if ok else "FAILURE",
                    "execution_id": m_res["id"],
                    "api_request_id": m_res.get("api_request_id"),
                    "output_text": (m_res.get("output_payload") or {}).get("translated_text"),
                    "error_message": m_res.get("error_message"),
                    "duration_ms": m_res.get("duration_ms"),
                }
            )
            if ok and use_product_for_tts == "mayura":
                chosen_translated_text = (m_res.get("output_payload") or {}).get("translated_text")
                chosen_provider = "mayura"
        else:
            stages.append(
                {
                    "stage": "mayura_translation",
                    "product_key": "mayura",
                    "status": "NOT_RUN",
                    "reason": "Skipped by request configuration.",
                }
            )

        # 2. Sarvam-Translate formal translation
        if run_formal:
            f_res = self._translate.run_single(
                product_key="sarvam_translate",
                text=source_text,
                source_language_code=source_language_code,
                target_language_code=target_language_code,
                mode="formal",
            )
            ok = f_res["status"] == "succeeded"
            stages.append(
                {
                    "stage": "sarvam_translate_formal",
                    "product_key": "sarvam_translate",
                    "model_id": f_res["model_id"],
                    "status": "PASS" if ok else "FAILURE",
                    "execution_id": f_res["id"],
                    "api_request_id": f_res.get("api_request_id"),
                    "output_text": (f_res.get("output_payload") or {}).get("translated_text"),
                    "error_message": f_res.get("error_message"),
                    "duration_ms": f_res.get("duration_ms"),
                }
            )
            if ok and (chosen_translated_text is None or use_product_for_tts == "sarvam_translate"):
                chosen_translated_text = (f_res.get("output_payload") or {}).get("translated_text")
                chosen_provider = "sarvam_translate"
        else:
            stages.append(
                {
                    "stage": "sarvam_translate_formal",
                    "product_key": "sarvam_translate",
                    "status": "NOT_RUN",
                    "reason": "Skipped by request configuration.",
                }
            )

        # 3. Bulbul TTS (only if translated text exists AND target lang is supported!)
        tts_inspection_id: Optional[str] = None
        if not chosen_translated_text:
            stages.append(
                {
                    "stage": "bulbul_tts",
                    "product_key": "bulbul",
                    "status": "INCONCLUSIVE",
                    "reason": "Upstream translation produced no output text.",
                }
            )
        elif target_language_code not in BULBUL_SUPPORTED_CODES:
            stages.append(
                {
                    "stage": "bulbul_tts",
                    "product_key": "bulbul",
                    "status": "NOT_RUN",
                    "reason": (
                        f"bulbul:v4-pro does not support '{target_language_code}'. "
                        "Translation evidence preserved; TTS skipped explicitly."
                    ),
                }
            )
        else:
            eff_speaker = speaker or _default_speaker_for(target_language_code)
            if not eff_speaker:
                stages.append(
                    {
                        "stage": "bulbul_tts",
                        "product_key": "bulbul",
                        "status": "NOT_RUN",
                        "reason": f"No compatible speaker configured for '{target_language_code}'.",
                    }
                )
            else:
                gen = self._inspection_svc.run_bulbul_generation(
                    BulbulGenerateRequest(
                        text=chosen_translated_text,
                        target_language_code=target_language_code,
                        speaker=eff_speaker,
                    )
                )
                ok = gen.status == "succeeded"
                if ok:
                    tts_inspection_id = gen.id
                stages.append(
                    {
                        "stage": "bulbul_tts",
                        "product_key": "bulbul",
                        "model_id": gen.model,
                        "speaker": eff_speaker,
                        "source_translation_product": chosen_provider,
                        "status": "PASS" if ok else "FAILURE",
                        "inspection_id": gen.id,
                        "audio_artifact_id": gen.audio_artifact.id if gen.audio_artifact else None,
                        "api_request_id": gen.api_request_id,
                        "error_message": gen.error_message,
                    }
                )

        # 4. Saaras V4 STT verification (only if TTS succeeded)
        if tts_inspection_id:
            saaras_res = self._speech_svc.evaluate_inspection_audio(
                inspection_id=tts_inspection_id,
                mode="transcribe",
                language_code=target_language_code,
            )
            ok = saaras_res["status"] == "succeeded"
            wer = (saaras_res.get("metrics") or {}).get("wer")
            st = "PASS" if (ok and (wer is None or wer <= 0.15)) else ("WARNING" if ok else "FAILURE")
            stages.append(
                {
                    "stage": "saaras_stt",
                    "product_key": "saaras",
                    "model_id": saaras_res["model_id"],
                    "status": st,
                    "execution_id": saaras_res["id"],
                    "api_request_id": saaras_res.get("api_request_id"),
                    "transcript": (saaras_res.get("output_payload") or {}).get("transcript"),
                    "metrics": saaras_res.get("metrics"),
                    "attribution_note": (
                        "WER/CER reflects discrepancy between translated text and Saaras transcript. "
                        "Cannot isolate TTS vs STT error without human listening review."
                    ),
                    "error_message": saaras_res.get("error_message"),
                    "duration_ms": saaras_res.get("duration_ms"),
                }
            )
        else:
            stages.append(
                {
                    "stage": "saaras_stt",
                    "product_key": "saaras",
                    "status": "NOT_RUN",
                    "reason": "Requires succeeded upstream Bulbul audio artifact.",
                }
            )

        statuses = [s["status"] for s in stages]
        if "FAILURE" in statuses:
            overall = "partial_failure" if "PASS" in statuses else "failed"
        elif "WARNING" in statuses or "INCONCLUSIVE" in statuses:
            overall = "completed_with_warnings"
        elif "PASS" in statuses:
            overall = "succeeded"
        else:
            overall = "inconclusive"

        plan = self.build_plan(
            objective=f"Cross-model chain ({source_language_code} -> {target_language_code})",
            required_capabilities=["translation", "speech_generation", "speech_transcription"],
            source_language_code=source_language_code,
            target_language_code=target_language_code,
        )
        self._authority.save_orchestration(
            orchestration_id=orch_id,
            case_id=case_id,
            objective=f"Translation -> Bulbul -> Saaras ({source_language_code}->{target_language_code})",
            required_capabilities=["translation", "speech_generation", "speech_transcription"],
            plan=plan,
            stage_results=stages,
            status=overall,
            created_at=now,
            updated_at=now,
        )
        if case_id:
            self._authority.log_event(
                event_id=str(uuid4()),
                case_id=case_id,
                event_type="orchestration_completed",
                department_id="central_authority",
                summary=f"Cross-model chain ({source_language_code}->{target_language_code}): {overall}",
                reference_id=orch_id,
                created_at=now,
            )
        return self._authority.get_orchestration(orch_id) or {}
