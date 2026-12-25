"""Pydantic schemas for health, integration status, and Bulbul inspections."""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator, model_validator

from app.models.bulbul_catalog import (
    MAX_TEXT_LENGTH,
    SUPPORTED_AUDIO_CODECS,
    SUPPORTED_LANGUAGE_CODES,
    SUPPORTED_SAMPLE_RATES,
    SPEAKERS_BY_ID,
    is_speaker_compatible,
)

InspectionStatus = Literal["succeeded", "blocked", "failed"]
IntegrationState = Literal[
    "credentials_missing",
    "configured_unverified",
    "verified",
    "access_restricted",
    "unavailable",
]


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: str
    database_ready: bool
    storage_ready: bool


class IntegrationStatusResponse(BaseModel):
    provider: Literal["sarvam"] = "sarvam"
    model: str
    status: IntegrationState
    credentials_configured: bool
    pro_access_verified: bool
    message: str
    last_http_status: Optional[int] = None
    last_request_id: Optional[str] = None
    last_checked_at: Optional[str] = None


class BulbulGenerateRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=MAX_TEXT_LENGTH)
    target_language_code: str = Field(..., min_length=2, max_length=10)
    speaker: str = Field(..., min_length=1, max_length=100)
    speech_sample_rate: int = Field(default=22050)
    output_audio_codec: str = Field(default="wav")
    pace: Optional[float] = Field(default=None, ge=0.5, le=2.0)

    @field_validator("text")
    @classmethod
    def validate_text_not_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Text must not be blank.")
        if len(value) > MAX_TEXT_LENGTH:
            raise ValueError(f"Text exceeds Bulbul V4 Pro limit of {MAX_TEXT_LENGTH} characters.")
        return value

    @field_validator("target_language_code")
    @classmethod
    def validate_language(cls, value: str) -> str:
        if value not in SUPPORTED_LANGUAGE_CODES:
            raise ValueError(
                f"Unsupported language '{value}'. Supported: {sorted(SUPPORTED_LANGUAGE_CODES)}."
            )
        return value

    @field_validator("speaker")
    @classmethod
    def validate_speaker_known(cls, value: str) -> str:
        if value not in SPEAKERS_BY_ID:
            raise ValueError(
                f"Unknown or unverified speaker '{value}'. Supported: {sorted(SPEAKERS_BY_ID)}."
            )
        return value

    @field_validator("speech_sample_rate")
    @classmethod
    def validate_sample_rate(cls, value: int) -> int:
        if value not in SUPPORTED_SAMPLE_RATES:
            raise ValueError(
                f"Unsupported sample rate {value}. Supported: {sorted(SUPPORTED_SAMPLE_RATES)}."
            )
        return value

    @field_validator("output_audio_codec")
    @classmethod
    def validate_codec(cls, value: str) -> str:
        lower = value.lower()
        if lower not in SUPPORTED_AUDIO_CODECS:
            raise ValueError(
                f"Unsupported output codec '{value}'. Supported: {sorted(SUPPORTED_AUDIO_CODECS)}."
            )
        return lower

    @model_validator(mode="after")
    def validate_speaker_language_pair(self) -> "BulbulGenerateRequest":
        if not is_speaker_compatible(self.speaker, self.target_language_code):
            allowed = SPEAKERS_BY_ID[self.speaker]["language_codes"]
            raise ValueError(
                f"Speaker '{self.speaker}' is not verified for '{self.target_language_code}'. "
                f"Allowed languages for this speaker: {allowed}."
            )
        return self


class AudioArtifactResponse(BaseModel):
    id: str
    inspection_id: str
    mime_type: str
    file_size_bytes: int
    audio_url: str
    created_at: str


class ApiMetadataResponse(BaseModel):
    http_status: Optional[int] = None
    api_request_id: Optional[str] = None
    warnings: List[Any] = Field(default_factory=list)
    response_metadata: Dict[str, Any] = Field(default_factory=dict)
    duration_ms: int
    error_details: Optional[Dict[str, Any]] = None
    created_at: str


class InspectionRecordResponse(BaseModel):
    id: str
    model: str
    status: InspectionStatus
    text: str
    target_language_code: str
    speaker: str
    generation_settings: Dict[str, Any]
    api_request_id: Optional[str] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    created_at: str
    case_id: Optional[str] = None
    department_id: Optional[str] = None
    evaluation: Optional[Dict[str, Any]] = None
    audio_artifact: Optional[AudioArtifactResponse] = None
    api_metadata: Optional[ApiMetadataResponse] = None
