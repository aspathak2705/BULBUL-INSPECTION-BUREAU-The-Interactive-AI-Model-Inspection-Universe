"""Pydantic schemas for Stage 3 case registration and department inspections."""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator, model_validator

from app.models.bulbul_catalog import (
    MAX_TEXT_LENGTH,
    SPEAKERS_BY_ID,
    SUPPORTED_AUDIO_CODECS,
    SUPPORTED_LANGUAGE_CODES,
    SUPPORTED_SAMPLE_RATES,
    is_speaker_compatible,
)
from app.schemas.inspection import InspectionRecordResponse

DepartmentId = Literal["bulbul_breaker", "emotionos", "prosody_studio"]
CaseStatus = Literal["registered", "in_progress", "completed", "failed"]
ALLOWED_CASE_MODELS = {"bulbul:v4-pro"}


class CaseCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=120)
    description: Optional[str] = Field(default=None, max_length=500)
    model: str = Field(default="bulbul:v4-pro")

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, value: str) -> str:
        stripped = value.strip()
        if len(stripped) < 2:
            raise ValueError("Case title must be at least 2 non-space characters.")
        return stripped

    @field_validator("model")
    @classmethod
    def model_allowed(cls, value: str) -> str:
        if value not in ALLOWED_CASE_MODELS:
            raise ValueError(
                f"Unsupported model '{value}'. Allowed: {sorted(ALLOWED_CASE_MODELS)}."
            )
        return value


class CaseResponse(BaseModel):
    id: str
    title: str
    description: Optional[str] = None
    model: str
    status: CaseStatus
    inspection_count: int
    created_at: str
    updated_at: str


class CaseDetailResponse(CaseResponse):
    inspections: List[InspectionRecordResponse] = Field(default_factory=list)


class DepartmentInspectionRequest(BaseModel):
    case_id: str = Field(..., min_length=1, max_length=100)
    text: str = Field(..., min_length=1, max_length=MAX_TEXT_LENGTH)
    target_language_code: str = Field(default="en-IN", min_length=2, max_length=10)
    speaker: str = Field(default="simran_en_customer", min_length=1, max_length=100)
    speech_sample_rate: int = Field(default=22050)
    output_audio_codec: str = Field(default="wav")

    # Department-specific optional fields
    scenario_id: Optional[str] = Field(default=None, max_length=64)
    intended_emotion: Optional[str] = Field(default=None, max_length=64)
    pace: Optional[float] = Field(default=None, ge=0.5, le=2.0)
    pitch: Optional[float] = Field(default=None, ge=-0.75, le=0.75)
    loudness: Optional[float] = Field(default=None, ge=0.3, le=3.0)
    temperature: Optional[float] = Field(default=None, ge=0.01, le=2.0)

    @field_validator("text")
    @classmethod
    def text_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Inspection text must not be blank.")
        if len(value) > MAX_TEXT_LENGTH:
            raise ValueError(f"Text exceeds Bulbul V4 Pro limit of {MAX_TEXT_LENGTH} characters.")
        return value

    @field_validator("target_language_code")
    @classmethod
    def validate_lang(cls, value: str) -> str:
        if value not in SUPPORTED_LANGUAGE_CODES:
            raise ValueError(
                f"Unsupported language '{value}'. Supported: {sorted(SUPPORTED_LANGUAGE_CODES)}."
            )
        return value

    @field_validator("speaker")
    @classmethod
    def validate_speaker(cls, value: str) -> str:
        if value not in SPEAKERS_BY_ID:
            raise ValueError(
                f"Unknown speaker '{value}'. Supported: {sorted(SPEAKERS_BY_ID)}."
            )
        return value

    @field_validator("speech_sample_rate")
    @classmethod
    def validate_sr(cls, value: int) -> int:
        if value not in SUPPORTED_SAMPLE_RATES:
            raise ValueError(f"Unsupported sample rate {value}.")
        return value

    @field_validator("output_audio_codec")
    @classmethod
    def validate_codec(cls, value: str) -> str:
        lower = value.lower()
        if lower not in SUPPORTED_AUDIO_CODECS:
            raise ValueError(f"Unsupported output codec '{value}'.")
        return lower

    @model_validator(mode="after")
    def validate_pair(self) -> "DepartmentInspectionRequest":
        if not is_speaker_compatible(self.speaker, self.target_language_code):
            raise ValueError(
                f"Speaker '{self.speaker}' is not compatible with '{self.target_language_code}'."
            )
        return self
