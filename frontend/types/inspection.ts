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
  audio_artifact: AudioArtifactResponse | null;
  api_metadata: ApiMetadataResponse | null;
}
