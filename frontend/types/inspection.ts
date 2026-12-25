export type InspectionStatus = "succeeded" | "blocked" | "failed";

export type IntegrationState =
  | "credentials_missing"
  | "configured_unverified"
  | "verified"
  | "access_restricted"
  | "unavailable";

export interface HealthResponse {
  status: "ok";
  service: string;
  database_ready: boolean;
  storage_ready: boolean;
}

export interface IntegrationStatusResponse {
  provider: "sarvam";
  model: string;
  status: IntegrationState;
  credentials_configured: boolean;
  pro_access_verified: boolean;
  message: string;
  last_http_status: number | null;
  last_request_id: string | null;
  last_checked_at: string | null;
}

export interface BulbulGeneratePayload {
  text: string;
  target_language_code: string;
  speaker: string;
  speech_sample_rate?: number;
  output_audio_codec?: "wav" | "mp3";
}

export interface AudioArtifactResponse {
  id: string;
  inspection_id: string;
  mime_type: string;
  file_size_bytes: number;
  audio_url: string;
  created_at: string;
}

export interface ApiMetadataResponse {
  http_status: number | null;
  api_request_id: string | null;
  warnings: unknown[];
  response_metadata: Record<string, unknown>;
  duration_ms: number;
  error_details: Record<string, unknown> | null;
  created_at: string;
}

export interface InspectionRecordResponse {
  id: string;
  model: string;
  status: InspectionStatus;
  text: string;
  target_language_code: string;
  speaker: string;
  generation_settings: Record<string, unknown>;
  api_request_id: string | null;
  error_code: string | null;
  error_message: string | null;
  created_at: string;
  case_id?: string | null;
  department_id?: string | null;
  evaluation?: Record<string, unknown> | null;
  audio_artifact: AudioArtifactResponse | null;
  api_metadata: ApiMetadataResponse | null;
}

export type CaseStatus = "registered" | "in_progress" | "completed" | "failed";

export interface CaseRecord {
  id: string;
  title: string;
  description: string | null;
  model: string;
  status: CaseStatus;
  inspection_count: number;
  created_at: string;
  updated_at: string;
}

export interface DepartmentInspectPayload {
  case_id: string;
  text: string;
  target_language_code: string;
  speaker: string;
  speech_sample_rate?: number;
  output_audio_codec?: "wav" | "mp3";
  scenario_id?: string;
  intended_emotion?: string;
  pace?: number;
  pitch?: number;
  loudness?: number;
  temperature?: number;
}

export type ExecutionStatus =
  | "succeeded"
  | "blocked"
  | "failed"
  | "pending"
  | "running";

export type CatalogStatus =
  | "PLANNED"
  | "IMPLEMENTED"
  | "LIVE_VERIFIED"
  | "BLOCKED";

export interface CatalogProduct {
  product_key: string;
  name: string;
  model_id: string;
  division: string;
  endpoint: string;
  sdk_method: string;
  supported_languages: string[];
  use_case: string;
  status: CatalogStatus;
  live_verified: boolean;
  last_request_id: string | null;
  last_duration_ms: number | null;
  last_error_code: string | null;
  last_checked_at: string | null;
}

export interface ProductExecution {
  id: string;
  inspection_id: string | null;
  product_key: string;
  model_id: string;
  operation: string;
  status: ExecutionStatus;
  language_code: string | null;
  input_ref: string | null;
  input_payload: Record<string, unknown>;
  output_payload: Record<string, unknown> | null;
  metrics: Record<string, unknown> | null;
  evidence_path: string | null;
  http_status: number | null;
  api_request_id: string | null;
  warnings: unknown[];
  duration_ms: number;
  error_code: string | null;
  error_message: string | null;
  error_details: Record<string, unknown> | null;
  created_at: string;
}

export interface TranslationTestCase {
  id: string;
  category: string;
  source_language_code: string;
  target_language_code: string;
  text: string;
}

export interface TranslationCompareResponse {
  source_text: string;
  source_language_code: string;
  target_language_code: string;
  mayura: ProductExecution;
  sarvam_translate: ProductExecution;
}

export interface DocumentArtifact {
  id: string;
  inspection_id: string | null;
  execution_id: string | null;
  case_id?: string | null;
  page_count?: number | null;
  block_count?: number | null;
  original_filename: string;
  mime_type: string;
  file_size_bytes: number;
  sha256: string;
  job_id: string | null;
  extracted_text: string | null;
  extracted_phrases: string[];
  created_at: string;
}

export interface DocumentInspectResponse {
  document: DocumentArtifact;
  execution: ProductExecution;
}
