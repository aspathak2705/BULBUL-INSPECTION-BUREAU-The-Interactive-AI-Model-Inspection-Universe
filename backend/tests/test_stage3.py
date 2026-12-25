"""Bounded unit and mocked-transport tests for Stage 3 cases & voice departments."""

import base64
import io
import sqlite3
import wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from sarvamai.core.api_error import ApiError

from app.core.config import Settings
from app.main import create_app


def _make_wav_bytes(sample_rate: int = 22050, frames: int = 11025) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(b"\x00\x00" * frames)
    return buf.getvalue()


def _make_client(tmp_path: Path, api_key: str = "test-key") -> TestClient:
    settings = Settings(
        sarvam_api_key=api_key,
        sarvam_api_base_url="https://api.sarvam.ai",
        sarvam_bulbul_model="bulbul:v4-pro",
        bureau_database_url=f"sqlite:///{tmp_path / 'test_stage3.db'}",
        storage_path=str(tmp_path / "storage"),
        frontend_url="http://localhost:3000",
    )
    app = create_app(settings=settings)
    return TestClient(app)


def test_case_create_get_list_and_model_validation(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    bad = client.post(
        "/api/v1/cases",
        json={"title": "Invalid Model Case", "model": "fake-model"},
    )
    assert bad.status_code == 422

    res = client.post(
        "/api/v1/cases",
        json={
            "title": "Day 2 Voice Case",
            "description": "Stage 3 case registration test",
            "model": "bulbul:v4-pro",
        },
    )
    assert res.status_code == 201
    case = res.json()
    assert case["model"] == "bulbul:v4-pro"
    assert case["status"] == "registered"
    assert case["inspection_count"] == 0

    fetched = client.get(f"/api/v1/cases/{case['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == case["id"]
    assert fetched.json()["inspections"] == []

    listed = client.get("/api/v1/cases")
    assert listed.status_code == 200
    assert len(listed.json()) == 1


def test_historical_inspections_survive_additive_migration(tmp_path: Path) -> None:
    db_path = tmp_path / "legacy.db"
    # Create legacy Day 1 inspections table without case_id/department_id/evaluation_json
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE inspections (
                id TEXT PRIMARY KEY,
                model TEXT NOT NULL,
                status TEXT NOT NULL,
                text TEXT NOT NULL,
                target_language_code TEXT NOT NULL,
                speaker TEXT NOT NULL,
                generation_settings_json TEXT NOT NULL,
                api_request_id TEXT,
                error_code TEXT,
                error_message TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            INSERT INTO inspections VALUES (
                'legacy-1', 'bulbul:v4-pro', 'succeeded', 'Legacy text.',
                'en-IN', 'simran_en_customer', '{}', 'req-legacy', NULL, NULL,
                '2026-12-25T00:00:00+00:00'
            )
            """
        )
        conn.commit()

    settings = Settings(
        sarvam_api_key="test-key",
        bureau_database_url=f"sqlite:///{db_path}",
        storage_path=str(tmp_path / "storage"),
        frontend_url="http://localhost:3000",
    )
    client = TestClient(create_app(settings=settings))
    res = client.get("/api/v1/inspections/legacy-1")
    assert res.status_code == 200
    body = res.json()
    assert body["id"] == "legacy-1"
    assert body["case_id"] is None
    assert body["department_id"] is None


def test_all_three_departments_reuse_bulbul_and_persist_evidence(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    case_id = client.post(
        "/api/v1/cases",
        json={"title": "Three Dept Test", "model": "bulbul:v4-pro"},
    ).json()["id"]

    wav = _make_wav_bytes(sample_rate=22050, frames=11025)  # 0.500s
    mock_sdk = MagicMock()
    mock_sdk.text_to_speech.convert.return_value = SimpleNamespace(
        request_id="req-dept-1",
        audios=[base64.b64encode(wav).decode("ascii")],
        warnings=[],
    )

    with patch("app.integrations.sarvam.client.SarvamAI", return_value=mock_sdk):
        breaker = client.post(
            "/api/v1/departments/bulbul_breaker/inspect",
            json={
                "case_id": case_id,
                "text": "Order #48291 totals ₹14,750.50.",
                "target_language_code": "en-IN",
                "speaker": "simran_en_customer",
                "scenario_id": "nums-currency",
            },
        )
        emotion = client.post(
            "/api/v1/departments/emotionos/inspect",
            json={
                "case_id": case_id,
                "text": "Take your time, everything is saved.",
                "target_language_code": "en-IN",
                "speaker": "simran_en_customer",
                "intended_emotion": "calm",
            },
        )
        prosody = client.post(
            "/api/v1/departments/prosody_studio/inspect",
            json={
                "case_id": case_id,
                "text": "Verify the request ID, then play the waveform.",
                "target_language_code": "en-IN",
                "speaker": "simran_en_customer",
                "pace": 1.15,
                "pitch": 0.1,
                "loudness": 1.2,
            },
        )

    assert breaker.status_code == 200
    assert breaker.json()["department_id"] == "bulbul_breaker"
    assert breaker.json()["evaluation"]["measured_audio"]["duration_seconds"] == 0.5

    assert emotion.status_code == 200
    assert emotion.json()["department_id"] == "emotionos"
    assert emotion.json()["evaluation"]["emotion_validation_status"] == "not_independently_validated"

    assert prosody.status_code == 200
    p_eval = prosody.json()["evaluation"]
    assert p_eval["requested_parameters"]["pace"] == 1.15
    assert p_eval["requested_parameters"]["pitch"] == 0.1
    assert p_eval["requested_parameters"]["loudness"] == 1.2
    assert p_eval["prosody_validation_status"] == "requested_only_not_acoustically_measured"
    assert p_eval["measured_audio"]["sample_rate_hz"] == 22050

    case_detail = client.get(f"/api/v1/cases/{case_id}").json()
    assert case_detail["status"] == "in_progress"
    assert case_detail["inspection_count"] == 3
    assert len(case_detail["inspections"]) == 3


def test_missing_case_invalid_prosody_and_api_error(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    missing = client.post(
        "/api/v1/departments/bulbul_breaker/inspect",
        json={
            "case_id": "does-not-exist",
            "text": "Hello",
            "target_language_code": "en-IN",
            "speaker": "simran_en_customer",
        },
    )
    assert missing.status_code == 404

    case_id = client.post(
        "/api/v1/cases",
        json={"title": "Validation Test", "model": "bulbul:v4-pro"},
    ).json()["id"]

    bad_pace = client.post(
        "/api/v1/departments/prosody_studio/inspect",
        json={
            "case_id": case_id,
            "text": "Hello",
            "target_language_code": "en-IN",
            "speaker": "simran_en_customer",
            "pace": 4.0,
        },
    )
    assert bad_pace.status_code == 422

    mock_sdk = MagicMock()
    mock_sdk.text_to_speech.convert.side_effect = ApiError(
        status_code=429,
        body={"error": {"message": "Rate limit exceeded"}, "request_id": "req-429"},
    )
    with patch("app.integrations.sarvam.client.SarvamAI", return_value=mock_sdk):
        err_res = client.post(
            "/api/v1/departments/bulbul_breaker/inspect",
            json={
                "case_id": case_id,
                "text": "Hello",
                "target_language_code": "en-IN",
                "speaker": "simran_en_customer",
            },
        )
    assert err_res.status_code == 200
    assert err_res.json()["status"] == "failed"
    assert err_res.json()["error_code"] == "rate_limited"
    assert err_res.json()["api_request_id"] == "req-429"
