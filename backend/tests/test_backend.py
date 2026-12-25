"""Bounded backend verification tests (Day 1).

No real external API calls are made here; tests verify schema validation,
SQLite persistence, SDK adapter error mapping, and safe audio serving.
"""

import base64
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from sarvamai.core.api_error import ApiError

from app.core.config import Settings
from app.main import create_app


def _make_client(tmp_path: Path, api_key: str = "") -> TestClient:
    settings = Settings(
        sarvam_api_key=api_key,
        sarvam_api_base_url="https://api.sarvam.ai",
        sarvam_bulbul_model="bulbul:v4-pro",
        bureau_database_url=f"sqlite:///{tmp_path / 'test.db'}",
        storage_path=str(tmp_path / "storage"),
        frontend_url="http://localhost:3000",
    )
    app = create_app(settings=settings)
    return TestClient(app)


def test_health_endpoint(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["database_ready"] is True
    assert body["storage_ready"] is True


def test_status_credentials_missing(tmp_path: Path) -> None:
    client = _make_client(tmp_path, api_key="")
    res = client.get("/api/v1/integrations/sarvam/bulbul/status")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "credentials_missing"
    assert body["credentials_configured"] is False
    assert body["pro_access_verified"] is False


def test_status_configured_unverified_does_not_claim_pro(tmp_path: Path) -> None:
    client = _make_client(tmp_path, api_key="test-key-not-verified")
    res = client.get("/api/v1/integrations/sarvam/bulbul/status")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "configured_unverified"
    assert body["credentials_configured"] is True
    assert body["pro_access_verified"] is False


def test_generate_blocked_when_key_missing_and_persisted(tmp_path: Path) -> None:
    client = _make_client(tmp_path, api_key="")
    res = client.post(
        "/api/v1/inspections/bulbul/generate",
        json={
            "text": "Welcome to the Sarvam AI Inspection Bureau.",
            "target_language_code": "en-IN",
            "speaker": "simran_en_customer",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "blocked"
    assert body["error_code"] == "credentials_missing"
    assert body["audio_artifact"] is None

    fetched = client.get(f"/api/v1/inspections/{body['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == body["id"]


def test_validation_rejects_over_500_chars(tmp_path: Path) -> None:
    client = _make_client(tmp_path, api_key="")
    res = client.post(
        "/api/v1/inspections/bulbul/generate",
        json={
            "text": "A" * 501,
            "target_language_code": "en-IN",
            "speaker": "simran_en_customer",
        },
    )
    assert res.status_code == 422


def test_validation_rejects_incompatible_speaker_language(tmp_path: Path) -> None:
    client = _make_client(tmp_path, api_key="")
    res = client.post(
        "/api/v1/inspections/bulbul/generate",
        json={
            "text": "Hello",
            "target_language_code": "ta-IN",
            "speaker": "ishita_hi_devotional",
        },
    )
    assert res.status_code == 422


def test_sarvam_422_maps_to_blocked_pro_restricted(tmp_path: Path) -> None:
    client = _make_client(tmp_path, api_key="test-key")
    mock_sdk = MagicMock()
    mock_sdk.text_to_speech.convert.side_effect = ApiError(
        status_code=422,
        body={"error": {"message": "Pro access not enabled"}, "request_id": "req-422"},
    )

    with patch("app.integrations.sarvam.client.SarvamAI", return_value=mock_sdk):
        res = client.post(
            "/api/v1/inspections/bulbul/generate",
            json={
                "text": "Test text.",
                "target_language_code": "en-IN",
                "speaker": "simran_en_customer",
            },
        )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "blocked"
    assert body["error_code"] == "pro_access_restricted"
    assert body["api_request_id"] == "req-422"
    assert body["api_metadata"]["http_status"] == 422

    status_res = client.get("/api/v1/integrations/sarvam/bulbul/status")
    assert status_res.json()["status"] == "access_restricted"
    assert status_res.json()["pro_access_verified"] is False


def test_sarvam_403_maps_to_auth_failed(tmp_path: Path) -> None:
    client = _make_client(tmp_path, api_key="bad-key")
    mock_sdk = MagicMock()
    mock_sdk.text_to_speech.convert.side_effect = ApiError(
        status_code=403,
        body={"error": {"message": "Invalid API key"}},
    )

    with patch("app.integrations.sarvam.client.SarvamAI", return_value=mock_sdk):
        res = client.post(
            "/api/v1/inspections/bulbul/generate",
            json={
                "text": "Test text.",
                "target_language_code": "en-IN",
                "speaker": "simran_en_customer",
            },
        )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "blocked"
    assert body["error_code"] == "auth_failed"


def test_sarvam_success_persists_audio_and_serves_file(tmp_path: Path) -> None:
    client = _make_client(tmp_path, api_key="test-key")
    sample_wav = b"RIFF\x24\x00\x00\x00WAVEfmt "
    encoded = base64.b64encode(sample_wav).decode("ascii")
    mock_sdk = MagicMock()
    mock_sdk.text_to_speech.convert.return_value = SimpleNamespace(
        request_id="req-ok-1",
        audios=[encoded],
        warnings=["sample warning"],
    )

    with patch("app.integrations.sarvam.client.SarvamAI", return_value=mock_sdk):
        res = client.post(
            "/api/v1/inspections/bulbul/generate",
            json={
                "text": "Welcome to the Sarvam AI Inspection Bureau.",
                "target_language_code": "en-IN",
                "speaker": "simran_en_customer",
            },
        )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "succeeded"
    assert body["api_request_id"] == "req-ok-1"
    assert body["api_metadata"]["warnings"] == ["sample warning"]
    assert body["audio_artifact"]["file_size_bytes"] == len(sample_wav)
    # Confirm SDK was called with language_code (not target_language_code)
    call_kwargs = mock_sdk.text_to_speech.convert.call_args.kwargs
    assert call_kwargs["language_code"] == "en-IN"
    assert call_kwargs["model"] == "bulbul:v4-pro"
    assert call_kwargs["speaker"] == "simran_en_customer"

    audio_res = client.get(body["audio_artifact"]["audio_url"])
    assert audio_res.status_code == 200
    assert audio_res.content == sample_wav
    assert audio_res.headers["content-type"] == "audio/wav"

    status_res = client.get("/api/v1/integrations/sarvam/bulbul/status")
    assert status_res.json()["status"] == "verified"
    assert status_res.json()["pro_access_verified"] is True
