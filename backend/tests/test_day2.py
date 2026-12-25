"""Bounded unit and mocked-transport tests for Day 2 multi-product engine."""

import base64
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from sarvamai.core.api_error import ApiError

from app.core.config import Settings
from app.main import create_app
from app.services.inspection.document_inspection import extract_usable_phrases
from app.services.inspection.text_metrics import compute_text_discrepancy, normalize_text


def _make_client(tmp_path: Path, api_key: str = "test-key") -> TestClient:
    settings = Settings(
        sarvam_api_key=api_key,
        sarvam_api_base_url="https://api.sarvam.ai",
        sarvam_bulbul_model="bulbul:v4-pro",
        bureau_database_url=f"sqlite:///{tmp_path / 'test_day2.db'}",
        storage_path=str(tmp_path / "storage"),
        frontend_url="http://localhost:3000",
        sarvam_vision_poll_timeout_seconds=5.0,
    )
    app = create_app(settings=settings)
    return TestClient(app)


def _seed_bulbul_inspection(client: TestClient, text: str = "Welcome to the Bureau.") -> str:
    wav = b"RIFF\x24\x00\x00\x00WAVEfmt "
    mock_sdk = MagicMock()
    mock_sdk.text_to_speech.convert.return_value = SimpleNamespace(
        request_id="req-bulbul-1",
        audios=[base64.b64encode(wav).decode("ascii")],
        warnings=[],
    )
    with patch("app.integrations.sarvam.client.SarvamAI", return_value=mock_sdk):
        res = client.post(
            "/api/v1/inspections/bulbul/generate",
            json={
                "text": text,
                "target_language_code": "en-IN",
                "speaker": "simran_en_customer",
            },
        )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "succeeded"
    return body["id"]


def test_text_normalization_and_wer_cer() -> None:
    assert normalize_text("Hello,  WORLD!") == "hello world"
    exact = compute_text_discrepancy("Welcome, Inspector!", "welcome inspector")
    assert exact["exact_match_normalized"] is True
    assert exact["wer"] == 0.0
    assert exact["cer"] == 0.0

    diff = compute_text_discrepancy("one two three four", "one too three")
    assert diff["wer"] == 0.5  # 1 sub + 1 del over 4 ref words
    assert diff["word_edits"]["substitutions"] == 1
    assert diff["word_edits"]["deletions"] == 1

    hindi = compute_text_discrepancy("नमस्ते, आप कैसे हैं?", "नमस्ते आप कैसे हैं")
    assert hindi["exact_match_normalized"] is True
    assert hindi["wer"] == 0.0


def test_catalog_starts_implemented_not_live_verified(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    res = client.get("/api/v1/catalog/products")
    assert res.status_code == 200
    products = res.json()
    assert len(products) == 11
    assert all(p["live_verified"] is False for p in products)
    for p in products:
        if p["product_key"] == "voice_agents":
            assert p["status"] == "BLOCKED"
        else:
            assert p["status"] == "IMPLEMENTED"


def test_saaras_transcribe_computes_wer_and_persists(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    inspection_id = _seed_bulbul_inspection(client, "Welcome to the Bureau.")

    mock_sdk = MagicMock()
    mock_sdk.speech_to_text.transcribe.return_value = SimpleNamespace(
        request_id="req-saaras-1",
        transcript="Welcome to the Bureau",
        language_code="en-IN",
        language_probability=0.99,
    )
    with patch("app.integrations.sarvam.common.SarvamAI", return_value=mock_sdk):
        res = client.post(
            f"/api/v1/inspections/{inspection_id}/saaras/transcribe",
            json={"mode": "transcribe"},
        )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "succeeded"
    assert body["model_id"] == "saaras:v4"
    assert body["api_request_id"] == "req-saaras-1"
    assert body["metrics"]["exact_match_normalized"] is True
    assert body["metrics"]["wer"] == 0.0
    kwargs = mock_sdk.speech_to_text.transcribe.call_args.kwargs
    assert kwargs["model"] == "saaras:v4"
    assert kwargs["mode"] == "transcribe"

    cat = {p["product_key"]: p for p in client.get("/api/v1/catalog/products").json()}
    assert cat["saaras"]["status"] == "LIVE_VERIFIED"
    assert cat["saaras"]["live_verified"] is True


def test_saaras_error_maps_explicitly(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    inspection_id = _seed_bulbul_inspection(client)

    mock_sdk = MagicMock()
    mock_sdk.speech_to_text.transcribe.side_effect = ApiError(
        status_code=429,
        body={"error": {"message": "Rate limit exceeded"}, "request_id": "req-429"},
    )
    with patch("app.integrations.sarvam.common.SarvamAI", return_value=mock_sdk):
        res = client.post(
            f"/api/v1/inspections/{inspection_id}/saaras/transcribe",
            json={"mode": "transcribe"},
        )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "failed"
    assert body["error_code"] == "rate_limited"
    assert body["api_request_id"] == "req-429"


def test_translation_compare_creates_independent_records(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    mock_sdk = MagicMock()
    mock_sdk.text.translate.side_effect = [
        SimpleNamespace(
            request_id="req-mayura-1",
            translated_text="अरे, सुबह की रिपोर्ट हो गई क्या?",
            source_language_code="en-IN",
        ),
        SimpleNamespace(
            request_id="req-formal-1",
            translated_text="क्या प्रातःकालीन प्रतिवेदन पूर्ण हो गया?",
            source_language_code="en-IN",
        ),
    ]
    with patch("app.integrations.sarvam.common.SarvamAI", return_value=mock_sdk):
        res = client.post(
            "/api/v1/translations/compare",
            json={
                "text": "Hey, did the morning report finish?",
                "source_language_code": "en-IN",
                "target_language_code": "hi-IN",
                "mode": "modern-colloquial",
            },
        )
    assert res.status_code == 200
    body = res.json()
    assert body["mayura"]["model_id"] == "mayura:v1"
    assert body["mayura"]["api_request_id"] == "req-mayura-1"
    assert body["sarvam_translate"]["model_id"] == "sarvam-translate:v1"
    assert body["sarvam_translate"]["operation"] == "translate.formal"
    assert body["sarvam_translate"]["api_request_id"] == "req-formal-1"
    assert body["mayura"]["id"] != body["sarvam_translate"]["id"]


def test_sarvam_105b_filters_hallucinated_evidence_ids(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    inspection_id = _seed_bulbul_inspection(client)

    mock_payload = {
        "summary": "Bulbul generation succeeded with audio persisted.",
        "observed_findings": ["Audio file saved."],
        "possible_explanations": ["No ASR run yet."],
        "supporting_evidence_ids": [inspection_id, "fake-id-999"],
        "limitations": ["No human listening score yet."],
        "recommended_follow_up_tests": ["Run Saaras V4 transcription."],
    }
    mock_sdk = MagicMock()
    mock_sdk.chat.completions_v2.return_value = SimpleNamespace(
        id="chat-105b-1",
        model="sarvam-105b",
        choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(mock_payload)))],
        usage=None,
    )
    with patch("app.integrations.sarvam.common.SarvamAI", return_value=mock_sdk):
        res = client.post(f"/api/v1/inspections/{inspection_id}/analysis")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "succeeded"
    analysis = body["output_payload"]["analysis"]
    assert analysis["supporting_evidence_ids"] == [inspection_id]
    assert analysis["unverified_evidence_ids"] == ["fake-id-999"]
    assert len(body["warnings"]) == 1


def test_sarvam_prism_classifies_with_probabilities(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    inspection_id = _seed_bulbul_inspection(client)

    mock_resp = MagicMock()
    mock_resp.model_dump.return_value = {
        "model": "sarvam-prism",
        "answers": {
            "verdict": {
                "value": "INCONCLUSIVE",
                "probabilities": {
                    "PASS": 0.15,
                    "WARNING": 0.25,
                    "FAILURE": 0.05,
                    "INCONCLUSIVE": 0.55,
                },
                "confidence": 0.55,
            }
        },
        "usage": {"input_tokens": 100, "output_tokens": 10},
    }
    mock_sdk = MagicMock()
    mock_sdk.decisions.create.return_value = mock_resp
    with patch("app.integrations.sarvam.common.SarvamAI", return_value=mock_sdk):
        res = client.post(f"/api/v1/inspections/{inspection_id}/classify")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "succeeded"
    assert body["output_payload"]["classification"] == "INCONCLUSIVE"
    assert body["output_payload"]["probabilities"]["INCONCLUSIVE"] == 0.55
    assert "not a statistically calibrated probability" in body["output_payload"]["disclaimer"]


def test_vision_upload_validation_and_phrase_extraction(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    # Reject bad extension
    bad_ext = client.post(
        "/api/v1/documents/inspect",
        files={"file": ("notes.exe", b"MZ1234", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    # Reject mismatched magic bytes
    bad_magic = client.post(
        "/api/v1/documents/inspect",
        files={"file": ("notes.pdf", b"not-a-pdf", "application/pdf")},
    )
    assert bad_magic.status_code == 400

    # Valid PDF header with mocked Doc AI parse (nested documents->pages->blocks schema)
    mock_sdk = MagicMock()
    mock_sdk.doc_ai.parse.return_value = SimpleNamespace(job_id="job-vis-1", status="completed")
    mock_sdk.doc_ai.get_results.return_value = {
        "documents": [
            {
                "pages": [
                    {
                        "blocks": [
                            {"text": "Evaluation Sheet"},
                            {"text": "Welcome to the Bureau."},
                            {"text": "Case number 2048."},
                        ]
                    }
                ]
            }
        ]
    }
    with patch("app.integrations.sarvam.common.SarvamAI", return_value=mock_sdk):
        ok = client.post(
            "/api/v1/documents/inspect",
            files={"file": ("sheet.pdf", b"%PDF-1.4\n%test", "application/pdf")},
            data={"language": "en"},
        )
    assert ok.status_code == 200
    body = ok.json()
    assert body["execution"]["status"] == "succeeded"
    assert body["execution"]["model_id"] == "sarvam-vision-v1"
    assert "Welcome to the Bureau." in body["document"]["extracted_phrases"]

    phrases = extract_usable_phrases("1. Hello world\n- Second phrase\n# Header")
    assert phrases == ["Hello world", "Second phrase", "Header"]
