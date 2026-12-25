"""Bounded unit and mocked-transport tests for Phase B Dictate Division."""

import base64
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def _make_client(tmp_path: Path) -> TestClient:
    settings = Settings(
        sarvam_api_key="test-key",
        bureau_database_url=f"sqlite:///{tmp_path / 'test_phase_b.db'}",
        storage_path=str(tmp_path / "storage"),
        frontend_url="http://localhost:3000",
    )
    return TestClient(create_app(settings=settings))


def test_dictate_reuses_bulbul_audio_and_compares_with_saaras(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    wav = b"RIFF\x24\x00\x00\x00WAVEfmt "
    bulbul_sdk = MagicMock()
    bulbul_sdk.text_to_speech.convert.return_value = SimpleNamespace(
        request_id="req-b-1",
        audios=[base64.b64encode(wav).decode("ascii")],
        warnings=[],
    )
    with patch("app.integrations.sarvam.client.SarvamAI", return_value=bulbul_sdk):
        insp_id = client.post(
            "/api/v1/inspections/bulbul/generate",
            json={
                "text": "Welcome to the Bureau.",
                "target_language_code": "en-IN",
                "speaker": "simran_en_customer",
            },
        ).json()["id"]

    common_sdk = MagicMock()
    common_sdk.speech_to_text.transcribe.return_value = SimpleNamespace(
        request_id="req-saaras-b",
        transcript="Welcome to the Bureau.",
        language_code="en-IN",
        language_probability=0.99,
    )
    common_sdk.dictate.transcribe.return_value = SimpleNamespace(
        request_id="req-dictate-b",
        model="dictate-2026-12",
        transcript="um welcome to the bureau",
        text="Welcome to the Bureau.",
        language_code="en-IN",
        corrections=[],
        degraded=False,
        usage=None,
    )
    with patch("app.integrations.sarvam.common.SarvamAI", return_value=common_sdk):
        s_res = client.post(
            f"/api/v1/inspections/{insp_id}/saaras/transcribe",
            json={"mode": "transcribe"},
        )
        assert s_res.status_code == 200
        d_res = client.post(
            f"/api/v1/inspections/{insp_id}/dictate",
            json={"language_code": "en-IN"},
        )
    assert d_res.status_code == 200
    body = d_res.json()
    assert body["status"] == "succeeded"
    assert body["product_key"] == "dictate"
    assert body["model_id"] == "dictate-2026-12"
    assert body["api_request_id"] == "req-dictate-b"
    assert body["metrics"]["wer"] == 0.0
    comp = body["output_payload"]["saaras_comparison"]
    assert comp["exact_agreement_normalized"] is True

    cat = {p["product_key"]: p for p in client.get("/api/v1/catalog/products").json()}
    assert cat["dictate"]["live_verified"] is True
    assert cat["dictate"]["status"] == "LIVE_VERIFIED"


def test_dictate_upload_rejects_bad_ext_and_omits_fake_wer(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    bad = client.post(
        "/api/v1/dictate/upload",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert bad.status_code == 400

    common_sdk = MagicMock()
    common_sdk.dictate.transcribe.return_value = SimpleNamespace(
        request_id="req-up-1",
        model="dictate-2026-12",
        transcript="hello world",
        text="Hello world.",
        language_code="en-IN",
        corrections=[],
        degraded=False,
        usage=None,
    )
    with patch("app.integrations.sarvam.common.SarvamAI", return_value=common_sdk):
        ok = client.post(
            "/api/v1/dictate/upload",
            files={"file": ("clip.wav", b"RIFF\x24\x00\x00\x00WAVEfmt ", "audio/wav")},
            data={"language_code": "en-IN"},
        )
    assert ok.status_code == 200
    assert ok.json()["status"] == "succeeded"
    assert ok.json()["metrics"] is None  # no ground-truth reference text -> no fake WER
