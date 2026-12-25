"""Bounded tests for Phase A Document Intelligence Division (Sarvam Vision)."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def _make_client(tmp_path: Path) -> TestClient:
    settings = Settings(
        sarvam_api_key="test-key",
        bureau_database_url=f"sqlite:///{tmp_path / 'test_phase_a.db'}",
        storage_path=str(tmp_path / "storage"),
        frontend_url="http://localhost:3000",
        sarvam_vision_poll_timeout_seconds=5.0,
    )
    return TestClient(create_app(settings=settings))


def test_empty_vision_extraction_marked_failed_not_live_verified(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    mock_sdk = MagicMock()
    mock_sdk.doc_ai.parse.return_value = SimpleNamespace(job_id="job-empty-1", status="completed")
    mock_sdk.doc_ai.get_results.return_value = {"documents": [{"pages": [{"blocks": []}]}]}

    with patch("app.integrations.sarvam.common.SarvamAI", return_value=mock_sdk):
        res = client.post(
            "/api/v1/documents/inspect",
            files={"file": ("blank.pdf", b"%PDF-1.4\n%blank", "application/pdf")},
            data={"language": "en"},
        )
    assert res.status_code == 200
    body = res.json()
    assert body["execution"]["status"] == "failed"
    assert body["execution"]["error_code"] == "empty_extraction"
    assert body["document"]["extracted_text"] is None
    assert body["document"]["page_count"] == 1
    assert body["document"]["block_count"] == 0

    cat = {p["product_key"]: p for p in client.get("/api/v1/catalog/products").json()}
    assert cat["sarvam_vision"]["live_verified"] is False
    assert cat["sarvam_vision"]["status"] != "LIVE_VERIFIED"


def test_vision_persists_case_id_counts_and_serves_download(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    case_id = client.post(
        "/api/v1/cases",
        json={"title": "Doc AI Phase A Case", "model": "bulbul:v4-pro"},
    ).json()["id"]

    pdf_bytes = b"%PDF-1.4\n%sample"
    mock_sdk = MagicMock()
    mock_sdk.doc_ai.parse.return_value = SimpleNamespace(job_id="job-ok-2", status="completed")
    mock_sdk.doc_ai.get_results.return_value = {
        "documents": [
            {
                "pages": [
                    {
                        "blocks": [
                            {"text": "Evaluation Criteria Sheet"},
                            {"text": "Check Hindi and English pronunciation."},
                        ]
                    },
                    {
                        "blocks": [
                            {"text": "Page two notes."},
                        ]
                    },
                ]
            }
        ]
    }

    with patch("app.integrations.sarvam.common.SarvamAI", return_value=mock_sdk):
        res = client.post(
            "/api/v1/documents/inspect",
            files={"file": ("eval.pdf", pdf_bytes, "application/pdf")},
            data={"language": "en", "case_id": case_id},
        )
    assert res.status_code == 200
    body = res.json()
    assert body["execution"]["status"] == "succeeded"
    doc = body["document"]
    assert doc["case_id"] == case_id
    assert doc["page_count"] == 2
    assert doc["block_count"] == 3
    assert len(doc["extracted_phrases"]) == 3

    listed = client.get(f"/api/v1/documents?case_id={case_id}").json()
    assert len(listed) == 1
    assert listed[0]["id"] == doc["id"]

    dl = client.get(f"/api/v1/documents/{doc['id']}/download")
    assert dl.status_code == 200
    assert dl.content == pdf_bytes
    assert dl.headers["content-type"] == "application/pdf"

    cat = {p["product_key"]: p for p in client.get("/api/v1/catalog/products").json()}
    assert cat["sarvam_vision"]["live_verified"] is True
    assert cat["sarvam_vision"]["status"] == "LIVE_VERIFIED"
