"""Pydantic v2 schemas for Day 2 multi-product inspection workflows."""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator

ExecutionStatus = Literal["succeeded", "blocked", "failed", "pending", "running"]
CatalogStatus = Literal["PLANNED", "IMPLEMENTED", "LIVE_VERIFIED", "BLOCKED"]


class ProductExecutionResponse(BaseModel):
    id: str
    inspection_id: Optional[str] = None
    product_key: str
    model_id: str
    operation: str
    status: ExecutionStatus
    language_code: Optional[str] = None
    input_ref: Optional[str] = None
    input_payload: Dict[str, Any] = Field(default_factory=dict)
    output_payload: Optional[Dict[str, Any]] = None
    metrics: Optional[Dict[str, Any]] = None
    evidence_path: Optional[str] = None
    http_status: Optional[int] = None
    api_request_id: Optional[str] = None
    warnings: List[Any] = Field(default_factory=list)
    duration_ms: int
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    error_details: Optional[Dict[str, Any]] = None
    created_at: str


class CatalogProductResponse(BaseModel):
    product_key: str
    name: str
    model_id: str
    division: str
    endpoint: str
    sdk_method: str
    supported_languages: List[str]
    use_case: str
    status: CatalogStatus
    live_verified: bool
    last_request_id: Optional[str] = None
    last_duration_ms: Optional[int] = None
    last_error_code: Optional[str] = None
    last_checked_at: Optional[str] = None


class SaarasTranscribeRequest(BaseModel):
    mode: Literal["transcribe", "translate", "verbatim", "translit", "codemix"] = "transcribe"
    language_code: Optional[str] = Field(default=None, max_length=16)
    keyterms: Optional[List[str]] = Field(default=None, max_length=50)


class TranslationRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=1000)
    source_language_code: str = Field(default="en-IN", min_length=2, max_length=16)
    target_language_code: str = Field(default="hi-IN", min_length=2, max_length=16)
    mode: Literal[
        "formal", "modern-colloquial", "classic-colloquial", "code-mixed"
    ] = "modern-colloquial"
    output_script: Optional[
        Literal["roman", "fully-native", "spoken-form-in-native"]
    ] = None
    numerals_format: Optional[Literal["international", "native"]] = None
    speaker_gender: Optional[Literal["Male", "Female"]] = None
    inspection_id: Optional[str] = None

    @field_validator("text")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Source text must not be blank.")
        return value


class TranslationCompareResponse(BaseModel):
    source_text: str
    source_language_code: str
    target_language_code: str
    mayura: ProductExecutionResponse
    sarvam_translate: ProductExecutionResponse


class TranslationTestCase(BaseModel):
    id: str
    category: str
    source_language_code: str
    target_language_code: str
    text: str


class DocumentArtifactResponse(BaseModel):
    id: str
    inspection_id: Optional[str] = None
    execution_id: Optional[str] = None
    case_id: Optional[str] = None
    page_count: Optional[int] = None
    block_count: Optional[int] = None
    original_filename: str
    mime_type: str
    file_size_bytes: int
    sha256: str
    job_id: Optional[str] = None
    extracted_text: Optional[str] = None
    extracted_phrases: List[str] = Field(default_factory=list)
    created_at: str


class DocumentInspectResponse(BaseModel):
    document: DocumentArtifactResponse
    execution: ProductExecutionResponse
