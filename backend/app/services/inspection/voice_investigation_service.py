"""Day 3 Voice Investigation Engine: Voice Passport, PronounceIQ, Voice Chaos Lab, Emotion Fade.

Reuses existing InspectionService (Bulbul V4 Pro) and SpeechEvaluationService (Saaras V4).
"""

from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4
import re

from app.core.config import Settings
from app.repositories.authority_repo import AuthorityRepository
from app.repositories.inspection_repo import InspectionRepository
from app.schemas.inspection import BulbulGenerateRequest
from app.services.inspection.audio_metrics import measure_wav_acoustics
from app.services.inspection.speech_evaluation import SpeechEvaluationService
from app.services.inspection_service import InspectionService

CHAOS_SCENARIOS: List[Dict[str, str]] = [
    {
        "id": "chaos-long",
        "category": "Long sentence",
        "text": (
            "On the morning of December 27, 2026, the Chief Inspector walked through "
            "all seven wings of the Sarvam AI Inspection Bureau, reviewing audio "
            "artifacts, transcripts, translation logs, and dossier records before "
            "filing the final signed determination."
        ),
    },
    {
        "id": "chaos-punctuation",
        "category": "Punctuation-heavy",
        "text": "Wait — really?! Check Case #402: PASS, WARNING, or INCONCLUSIVE... record it now!",
    },
    {
        "id": "chaos-numbers-dates",
        "category": "Numbers and dates",
        "text": "Invoice #2026-884 totals ₹18,499.75 due on 31/12/2026 at 14:30 IST (ref: 0091-80-2211).",
    },
    {
        "id": "chaos-codemix",
        "category": "Code-mixed expression",
        "text": "Aaj ka Emotion Fade report ready hai — please Method A aur Method B dono sun lo.",
    },
    {
        "id": "chaos-abbreviations",
        "category": "Abbreviations & acronyms",
        "text": "HTTP/2, gRPC, TLS 1.3, WER, CER, and SQLite FKs verified at 127.0.0.1.",
    },
    {
        "id": "chaos-names",
        "category": "Unusual proper nouns",
        "text": "Dr. Thiruvananthapuram Krishnan met Renji Mori and Haruto Fujimoto in Kochi.",
    },
    {
        "id": "chaos-repeated",
        "category": "Repeated words",
        "text": "Verify, verify, verify the exact audio artifact before marking it complete.",
    },
]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _split_sentences(passage: str) -> List[str]:
    parts = [p.strip() for p in re.split(r"(?<=[.!?।])\s+", passage.strip()) if p.strip()]
    return parts if parts else [passage.strip()]


def _token_diff(source: str, hypothesis: str) -> List[Dict[str, str]]:
    a = source.strip().split()
    b = hypothesis.strip().split()
    matcher = SequenceMatcher(None, a, b)
    diffs: List[Dict[str, str]] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        diffs.append(
            {
                "op": tag,
                "source": " ".join(a[i1:i2]),
                "transcript": " ".join(b[j1:j2]),
            }
        )
    return diffs


def _resolve_audio_path(settings: Settings, raw_path: str) -> Optional[Path]:
    try:
        candidate = Path(raw_path)
        resolved = (
            candidate.resolve()
            if candidate.is_absolute()
            else (settings.audio_dir / raw_path).resolve()
        )
        if resolved.is_relative_to(settings.storage_root.resolve()) and resolved.is_file():
            return resolved
    except Exception:
        return None
    return None


class VoiceInvestigationService:
    def __init__(
        self,
        *,
        settings: Settings,
        inspection_repo: InspectionRepository,
        inspection_service: InspectionService,
        speech_service: SpeechEvaluationService,
        authority_repo: AuthorityRepository,
    ) -> None:
        self._settings = settings
        self._inspections = inspection_repo
        self._inspection_svc = inspection_service
        self._speech_svc = speech_service
        self._authority = authority_repo

    def get_voice_passport(self, inspection_id: str) -> Dict[str, Any]:
        ins = self._inspections.get_inspection(inspection_id)
        if ins is None:
            raise LookupError(f"Inspection '{inspection_id}' not found.")
        artifact = ins.get("audio_artifact")
        acoustics: Optional[Dict[str, Any]] = None
        if artifact and artifact.get("storage_path"):
            p = _resolve_audio_path(self._settings, artifact["storage_path"])
            if p is not None:
                acoustics = measure_wav_acoustics(p)

        return {
            "provider": "Sarvam AI",
            "model_id": ins["model"],
            "inspection_id": ins["id"],
            "case_id": ins.get("case_id"),
            "department_id": ins.get("department_id"),
            "speaker_id": ins["speaker"],
            "language_code": ins["target_language_code"],
            "exact_source_text": ins["text"],
            "synthesis_settings": ins.get("generation_settings", {}),
            "api_request_id": ins.get("api_request_id"),
            "status": ins["status"],
            "created_at": ins["created_at"],
            "duration_ms": (ins.get("metadata") or {}).get("duration_ms"),
            "audio_artifact": (
                {
                    "id": artifact["id"],
                    "mime_type": artifact["mime_type"],
                    "file_size_bytes": artifact["file_size_bytes"],
                    "audio_url": f"/api/v1/audio/{artifact['id']}",
                }
                if artifact
                else None
            ),
            "acoustic_measurements": acoustics,
            "unavailable_fields": [
                "internal_prosody_curve",
                "speaker_embedding_vector",
                "verified_emotion_score",
            ],
            "warnings": (ins.get("metadata") or {}).get("warnings", []),
            "limitations": (
                "Voice Passport reflects requested generation configuration and measurable PCM properties. "
                "Fields not exposed by the Sarvam API are listed in unavailable_fields."
            ),
        }

    def run_pronounce_iq(
        self,
        *,
        text: str,
        language_code: str,
        speaker: str,
        case_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        # 1. Generate real Bulbul speech
        gen_res = self._inspection_svc.run_bulbul_generation(
            BulbulGenerateRequest(
                text=text,
                target_language_code=language_code,
                speaker=speaker,
            )
        )
        inv_id = str(uuid4())
        now = _utc_now()
        saaras_result: Optional[Dict[str, Any]] = None
        token_diffs: List[Dict[str, str]] = []
        acoustics: Optional[Dict[str, Any]] = None

        if gen_res.status == "succeeded" and gen_res.audio_artifact:
            p = _resolve_audio_path(self._settings, f"{gen_res.id}.wav")
            if p is not None:
                acoustics = measure_wav_acoustics(p)
            saaras_result = self._speech_svc.evaluate_inspection_audio(
                inspection_id=gen_res.id,
                mode="transcribe",
                language_code=language_code,
            )
            if saaras_result.get("status") == "succeeded":
                transcript = (saaras_result.get("output_payload") or {}).get("transcript", "")
                token_diffs = _token_diff(text, transcript)

        status = "succeeded" if gen_res.status == "succeeded" else "failed"
        conclusion = (
            "Transcript mismatch is supporting evidence only — not automatic proof of TTS failure. "
            "Review source audio alongside Saaras transcript and STT limitations."
            if saaras_result and saaras_result.get("status") == "succeeded"
            else "Speech generation or Saaras analysis did not complete; see status and error details."
        )
        self._authority.save_investigation(
            investigation_id=inv_id,
            case_id=case_id,
            investigation_type="pronounce_iq",
            department_id="pronounce_iq",
            status=status,
            source_text=text,
            language_code=language_code,
            speaker=speaker,
            model_id=gen_res.model,
            settings_payload={"language_code": language_code, "speaker": speaker},
            results_payload={
                "inspection_id": gen_res.id,
                "api_request_id": gen_res.api_request_id,
                "audio_artifact_id": gen_res.audio_artifact.id if gen_res.audio_artifact else None,
                "generation_status": gen_res.status,
                "error_message": gen_res.error_message,
                "token_diff": token_diffs,
            },
            saaras_analysis=saaras_result,
            acoustic_metrics=acoustics,
            conclusion=conclusion,
            created_at=now,
            updated_at=now,
        )
        if case_id:
            self._authority.log_event(
                event_id=str(uuid4()),
                case_id=case_id,
                event_type="pronounce_iq_completed",
                department_id="pronounce_iq",
                summary=f"PronounceIQ run ({status}) for {language_code}/{speaker}",
                reference_id=inv_id,
                created_at=now,
            )
        return self._authority.get_investigation(inv_id) or {}

    def run_chaos_scenario(
        self,
        *,
        scenario_id: str,
        language_code: str,
        speaker: str,
        case_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        scenario = next((s for s in CHAOS_SCENARIOS if s["id"] == scenario_id), None)
        if scenario is None:
            raise ValueError(f"Unknown Voice Chaos scenario '{scenario_id}'.")

        gen_res = self._inspection_svc.run_bulbul_generation(
            BulbulGenerateRequest(
                text=scenario["text"],
                target_language_code=language_code,
                speaker=speaker,
            )
        )
        inv_id = str(uuid4())
        now = _utc_now()
        acoustics: Optional[Dict[str, Any]] = None
        if gen_res.status == "succeeded" and gen_res.audio_artifact:
            p = _resolve_audio_path(self._settings, f"{gen_res.id}.wav")
            if p is not None:
                acoustics = measure_wav_acoustics(p)

        self._authority.save_investigation(
            investigation_id=inv_id,
            case_id=case_id,
            investigation_type="voice_chaos",
            department_id="voice_chaos_lab",
            status="succeeded" if gen_res.status == "succeeded" else "failed",
            source_text=scenario["text"],
            language_code=language_code,
            speaker=speaker,
            model_id=gen_res.model,
            settings_payload={"scenario_id": scenario_id, "category": scenario["category"]},
            results_payload={
                "inspection_id": gen_res.id,
                "api_request_id": gen_res.api_request_id,
                "audio_artifact_id": gen_res.audio_artifact.id if gen_res.audio_artifact else None,
                "generation_status": gen_res.status,
                "error_message": gen_res.error_message,
            },
            saaras_analysis=None,
            acoustic_metrics=acoustics,
            conclusion=(
                f"Bounded chaos scenario '{scenario['category']}' executed ({gen_res.status}). "
                "Single scenario does not represent comprehensive robustness."
            ),
            created_at=now,
            updated_at=now,
        )
        if case_id:
            self._authority.log_event(
                event_id=str(uuid4()),
                case_id=case_id,
                event_type="voice_chaos_completed",
                department_id="voice_chaos_lab",
                summary=f"Voice Chaos '{scenario['category']}' ({gen_res.status})",
                reference_id=inv_id,
                created_at=now,
            )
        return self._authority.get_investigation(inv_id) or {}

    def run_emotion_fade(
        self,
        *,
        passage: str,
        language_code: str,
        speaker: str,
        pace: float = 1.0,
        case_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        sentences = _split_sentences(passage)
        if len(sentences) < 2:
            raise ValueError("Emotion Fade Investigation requires at least 2 sentences.")
        if len(sentences) > 6:
            raise ValueError("Bounded Emotion Fade supports at most 6 sentences per run.")

        # Method A — full multi-sentence passage in a single Bulbul call
        method_a_res = self._inspection_svc.run_bulbul_generation(
            BulbulGenerateRequest(
                text=passage.strip(),
                target_language_code=language_code,
                speaker=speaker,
                pace=pace,
            )
        )
        method_a_acoustics: Optional[Dict[str, Any]] = None
        if method_a_res.status == "succeeded" and method_a_res.audio_artifact:
            p = _resolve_audio_path(self._settings, f"{method_a_res.id}.wav")
            if p is not None:
                method_a_acoustics = measure_wav_acoustics(p)

        # Method B — exact same sentences generated independently
        method_b_items: List[Dict[str, Any]] = []
        for idx, sent in enumerate(sentences):
            res_b = self._inspection_svc.run_bulbul_generation(
                BulbulGenerateRequest(
                    text=sent,
                    target_language_code=language_code,
                    speaker=speaker,
                    pace=pace,
                )
            )
            ac_b: Optional[Dict[str, Any]] = None
            if res_b.status == "succeeded" and res_b.audio_artifact:
                p = _resolve_audio_path(self._settings, f"{res_b.id}.wav")
                if p is not None:
                    ac_b = measure_wav_acoustics(p)
            method_b_items.append(
                {
                    "index": idx,
                    "text": sent,
                    "inspection_id": res_b.id,
                    "api_request_id": res_b.api_request_id,
                    "audio_artifact_id": res_b.audio_artifact.id if res_b.audio_artifact else None,
                    "status": res_b.status,
                    "error_message": res_b.error_message,
                    "acoustics": ac_b,
                }
            )

        all_ok = method_a_res.status == "succeeded" and all(
            it["status"] == "succeeded" for it in method_b_items
        )
        inv_id = str(uuid4())
        now = _utc_now()
        self._authority.save_investigation(
            investigation_id=inv_id,
            case_id=case_id,
            investigation_type="emotion_fade",
            department_id="emotionos",
            status="succeeded" if all_ok else "partial_failure",
            source_text=passage.strip(),
            language_code=language_code,
            speaker=speaker,
            model_id=method_a_res.model,
            settings_payload={"pace": pace, "sentence_count": len(sentences)},
            results_payload={
                "sentences": sentences,
                "method_a": {
                    "label": "Multi-sentence single call",
                    "text": passage.strip(),
                    "inspection_id": method_a_res.id,
                    "api_request_id": method_a_res.api_request_id,
                    "audio_artifact_id": (
                        method_a_res.audio_artifact.id if method_a_res.audio_artifact else None
                    ),
                    "status": method_a_res.status,
                    "error_message": method_a_res.error_message,
                    "acoustics": method_a_acoustics,
                },
                "method_b": {
                    "label": "Separate-sentence calls",
                    "items": method_b_items,
                },
            },
            saaras_analysis=None,
            acoustic_metrics={
                "method_a": method_a_acoustics,
                "method_b_durations_s": [
                    (it.get("acoustics") or {}).get("duration_seconds") for it in method_b_items
                ],
            },
            conclusion=(
                "INCONCLUSIVE — awaiting Saaras transcription and/or human listener ratings. "
                "Acoustic measurements alone cannot determine emotional continuity."
            ),
            created_at=now,
            updated_at=now,
        )
        if case_id:
            self._authority.log_event(
                event_id=str(uuid4()),
                case_id=case_id,
                event_type="emotion_fade_completed",
                department_id="emotionos",
                summary=f"Emotion Fade Investigation ({len(sentences)} sentences, {('ok' if all_ok else 'partial')})",
                reference_id=inv_id,
                created_at=now,
            )
        return self._authority.get_investigation(inv_id) or {}

    def analyze_emotion_fade_saaras(self, investigation_id: str) -> Dict[str, Any]:
        inv = self._authority.get_investigation(investigation_id)
        if inv is None:
            raise LookupError(f"Investigation '{investigation_id}' not found.")
        res = inv["results"]
        lang = inv["language_code"]
        method_a_id = (res.get("method_a") or {}).get("inspection_id")
        analysis_a = (
            self._speech_svc.evaluate_inspection_audio(
                inspection_id=method_a_id, mode="transcribe", language_code=lang
            )
            if method_a_id and (res.get("method_a") or {}).get("status") == "succeeded"
            else None
        )
        analysis_b: List[Dict[str, Any]] = []
        for item in (res.get("method_b") or {}).get("items", []):
            if item.get("status") == "succeeded" and item.get("inspection_id"):
                analysis_b.append(
                    self._speech_svc.evaluate_inspection_audio(
                        inspection_id=item["inspection_id"],
                        mode="transcribe",
                        language_code=lang,
                    )
                )
        payload = {"method_a": analysis_a, "method_b": analysis_b, "analyzed_at": _utc_now()}
        now = _utc_now()
        self._authority.update_investigation_analysis(
            investigation_id,
            saaras_analysis=payload,
            conclusion=(
                "Saaras analysis attached as supporting transcript evidence. "
                "Human listener ratings remain required to judge emotional fade or naturalness."
            ),
            updated_at=now,
        )
        return self._authority.get_investigation(investigation_id) or {}

    def add_human_review(
        self,
        *,
        investigation_id: str,
        method_reviewed: str,
        emotional_consistency: Optional[int],
        naturalness: Optional[int],
        continuity: Optional[int],
        delivery_change: Optional[int],
        preference: Optional[str],
        notes: Optional[str],
    ) -> Dict[str, Any]:
        inv = self._authority.get_investigation(investigation_id)
        if inv is None:
            raise LookupError(f"Investigation '{investigation_id}' not found.")
        for label, val in [
            ("emotional_consistency", emotional_consistency),
            ("naturalness", naturalness),
            ("continuity", continuity),
            ("delivery_change", delivery_change),
        ]:
            if val is not None and not (1 <= val <= 5):
                raise ValueError(f"{label} must be between 1 and 5.")
        review_id = str(uuid4())
        now = _utc_now()
        self._authority.save_human_review(
            review_id=review_id,
            investigation_id=investigation_id,
            case_id=inv.get("case_id"),
            method_reviewed=method_reviewed,
            emotional_consistency=emotional_consistency,
            naturalness=naturalness,
            continuity=continuity,
            delivery_change=delivery_change,
            preference=preference,
            notes=notes,
            created_at=now,
        )
        if inv.get("case_id"):
            self._authority.log_event(
                event_id=str(uuid4()),
                case_id=inv["case_id"],
                event_type="human_review_submitted",
                department_id=inv["department_id"],
                summary=f"Human review submitted ({method_reviewed}, pref={preference or 'unspecified'})",
                reference_id=review_id,
                created_at=now,
            )
        return {
            "id": review_id,
            "investigation_id": investigation_id,
            "method_reviewed": method_reviewed,
            "emotional_consistency": emotional_consistency,
            "naturalness": naturalness,
            "continuity": continuity,
            "delivery_change": delivery_change,
            "preference": preference,
            "notes": notes,
            "created_at": now,
            "note": "Human rating stored separately from automated measurements.",
        }
