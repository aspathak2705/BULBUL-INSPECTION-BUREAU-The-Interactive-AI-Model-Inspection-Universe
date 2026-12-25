"""Bounded tests for Phase C Token Factory Laboratory."""

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.services.inspection.token_factory_service import evaluate_benchmark


def _make_client(tmp_path: Path) -> TestClient:
    settings = Settings(
        sarvam_api_key="test-key",
        bureau_database_url=f"sqlite:///{tmp_path / 'test_phase_c.db'}",
        storage_path=str(tmp_path / "storage"),
        frontend_url="http://localhost:3000",
    )
    return TestClient(create_app(settings=settings))


def test_deterministic_benchmark_scoring() -> None:
    ext = evaluate_benchmark(
        "structured_extraction",
        {"case_id": "B-2048", "date": "15 August 2026", "city": "Bengaluru", "amount_inr": 12450.5},
        320,
    )
    assert ext["json_valid"] is True
    assert ext["field_completeness"] == 1.0
    assert ext["expected_field_matches"] == {"case_id": True, "city": True}

    ev = evaluate_benchmark(
        "evidence_reasoning",
        {
            "verified_facts": ["fact"],
            "interpretations": ["interp"],
            "unsupported_assumptions": ["claim"],
            "cited_ids": ["ev-1", "ev-fake"],
        },
        410,
    )
    assert ev["valid_citations"] == ["ev-1"]
    assert ev["hallucinated_citations"] == ["ev-fake"]


def test_token_factory_rejects_unavailable_model(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    res = client.post(
        "/api/v1/token-factory/run",
        json={"model_id": "kimi-k3.1-pro", "benchmark_id": "structured_extraction"},
    )
    assert res.status_code == 400


def test_token_factory_compare_creates_distinct_product_records(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    payload_str = json.dumps(
        {"case_id": "B-2048", "date": "15 August 2026", "city": "Bengaluru", "amount_inr": 12450.5}
    )
    mock_sdk = MagicMock()
    mock_sdk.chat.completions_v2.side_effect = [
        SimpleNamespace(
            id="req-qwen-1",
            model="qwen38-27b",
            choices=[SimpleNamespace(message=SimpleNamespace(content=payload_str))],
            usage=SimpleNamespace(model_dump=lambda: {"prompt_tokens": 50, "completion_tokens": 30, "total_tokens": 80}),
        ),
        SimpleNamespace(
            id="req-105b-1",
            model="sarvam-105b",
            choices=[SimpleNamespace(message=SimpleNamespace(content=payload_str))],
            usage=SimpleNamespace(model_dump=lambda: {"prompt_tokens": 50, "completion_tokens": 28, "total_tokens": 78}),
        ),
    ]
    with patch("app.integrations.sarvam.common.SarvamAI", return_value=mock_sdk):
        res = client.post(
            "/api/v1/token-factory/compare",
            json={"model_id": "qwen38-27b", "benchmark_id": "structured_extraction"},
        )
    assert res.status_code == 200
    body = res.json()
    assert body["token_factory_model"]["product_key"] == "token_factory"
    assert body["token_factory_model"]["model_id"] == "qwen38-27b"
    assert body["sarvam_105b"]["product_key"] == "sarvam_105b"
    assert body["sarvam_105b"]["model_id"] == "sarvam-105b"

    cat = {p["product_key"]: p for p in client.get("/api/v1/catalog/products").json()}
    assert cat["token_factory"]["live_verified"] is True
    assert cat["token_factory"]["status"] == "LIVE_VERIFIED"
