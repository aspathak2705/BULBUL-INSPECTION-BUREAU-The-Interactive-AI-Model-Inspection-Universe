"""Mayura and Sarvam-Translate evaluation service."""

import json
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from uuid import uuid4

from app.core.config import Settings
from app.integrations.sarvam.translate import SarvamTranslateClient
from app.repositories.execution_repo import ExecutionRepository


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _save_evidence(settings: Settings, execution_id: str, payload: Dict[str, Any]) -> str:
    settings.evidence_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{execution_id}.json"
    evidence_root = settings.evidence_dir.resolve()
    target = (evidence_root / filename).resolve()
    if evidence_root not in target.parents:
        raise ValueError("Unsafe evidence storage path rejected.")
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return filename


class TranslationEvaluationService:
    def __init__(
        self,
        settings: Settings,
        exec_repo: ExecutionRepository,
        translate_client: SarvamTranslateClient,
    ) -> None:
        self._settings = settings
        self._exec_repo = exec_repo
        self._client = translate_client

    def run_single(
        self,
        *,
        product_key: str,  # "mayura" | "sarvam_translate"
        text: str,
        source_language_code: str,
        target_language_code: str,
        mode: str = "modern-colloquial",
        output_script: Optional[str] = None,
        numerals_format: Optional[str] = None,
        speaker_gender: Optional[str] = None,
        inspection_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        if product_key == "mayura":
            model_id = self._client.mayura_model
            effective_mode = mode
        elif product_key == "sarvam_translate":
            model_id = self._client.formal_model
            effective_mode = "formal"
        else:
            raise ValueError(f"Unsupported translation product_key '{product_key}'.")

        result = self._client.translate(
            text=text,
            source_language_code=source_language_code,
            target_language_code=target_language_code,
            model=model_id,
            mode=effective_mode,
            output_script=output_script,
            numerals_format=numerals_format,
            speaker_gender=speaker_gender,
        )

        execution_id = str(uuid4())
        created_at = _utc_now()
        input_payload: Dict[str, Any] = {
            "source_text": text,
            "source_language_code": source_language_code,
            "target_language_code": target_language_code,
            "mode": effective_mode,
            "model": model_id,
        }
        if output_script and product_key == "mayura":
            input_payload["output_script"] = output_script
        if numerals_format:
            input_payload["numerals_format"] = numerals_format
        if speaker_gender:
            input_payload["speaker_gender"] = speaker_gender

        metrics: Optional[Dict[str, Any]] = None
        output_payload: Optional[Dict[str, Any]] = None
        if result.outcome == "succeeded":
            translated = result.output.get("translated_text", "")
            output_payload = {
                **result.output,
                "source_text": text,
                "product_key": product_key,
            }
            metrics = {
                "source_char_count": len(text),
                "translated_char_count": len(translated),
                "length_ratio": round(len(translated) / len(text), 3) if text else None,
                "semantic_evaluation_note": (
                    "Length ratio is descriptive only; semantic accuracy is not automatically scored."
                ),
            }

        evidence_path = _save_evidence(
            self._settings,
            execution_id,
            {
                "execution_id": execution_id,
                "product_key": product_key,
                "model_id": model_id,
                "status": result.outcome,
                "input": input_payload,
                "output": output_payload,
                "metrics": metrics,
                "api_request_id": result.api_request_id,
                "http_status": result.http_status,
                "duration_ms": result.duration_ms,
                "warnings": result.warnings,
                "error_code": result.error_code,
                "error_message": result.error_message,
                "created_at": created_at,
            },
        )

        self._exec_repo.save_execution(
            execution_id=execution_id,
            inspection_id=inspection_id,
            product_key=product_key,
            model_id=model_id,
            operation=f"translate.{effective_mode}",
            status=result.outcome,
            language_code=f"{source_language_code}->{target_language_code}",
            input_ref=f"inspection:{inspection_id}" if inspection_id else "text:controlled_input",
            input_payload=input_payload,
            output_payload=output_payload,
            metrics=metrics,
            evidence_path=evidence_path,
            http_status=result.http_status,
            api_request_id=result.api_request_id,
            warnings=result.warnings,
            duration_ms=result.duration_ms,
            error_code=result.error_code,
            error_message=result.error_message,
            error_details=result.error_details,
            created_at=created_at,
        )
        saved = self._exec_repo.get_execution(execution_id)
        assert saved is not None
        return saved

    def compare(
        self,
        *,
        text: str,
        source_language_code: str,
        target_language_code: str,
        mayura_mode: str = "modern-colloquial",
        output_script: Optional[str] = None,
        numerals_format: Optional[str] = None,
        speaker_gender: Optional[str] = None,
        inspection_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        mayura_rec = self.run_single(
            product_key="mayura",
            text=text,
            source_language_code=source_language_code,
            target_language_code=target_language_code,
            mode=mayura_mode,
            output_script=output_script,
            numerals_format=numerals_format,
            speaker_gender=speaker_gender,
            inspection_id=inspection_id,
        )
        formal_rec = self.run_single(
            product_key="sarvam_translate",
            text=text,
            source_language_code=source_language_code,
            target_language_code=target_language_code,
            mode="formal",
            numerals_format=numerals_format,
            speaker_gender=speaker_gender,
            inspection_id=inspection_id,
        )
        return {
            "source_text": text,
            "source_language_code": source_language_code,
            "target_language_code": target_language_code,
            "mayura": mayura_rec,
            "sarvam_translate": formal_rec,
        }
