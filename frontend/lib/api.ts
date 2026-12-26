import type {
  BulbulGeneratePayload,
  CaseRecord,
  CatalogProduct,
  DepartmentInspectPayload,
  DocumentArtifact,
  DocumentInspectResponse,
  HealthResponse,
  InspectionRecordResponse,
  IntegrationStatusResponse,
  ProductExecution,
  TranslationCompareResponse,
  TranslationTestCase,
} from "@/types/inspection";

const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000"
).replace(/\/$/, "");

export function getAudioFullUrl(relativeAudioUrl: string): string {
  if (relativeAudioUrl.startsWith("http")) {
    return relativeAudioUrl;
  }
  return `${API_BASE_URL}${relativeAudioUrl}`;
}

async function parseErrorDetail(response: Response): Promise<string> {
  try {
    const data = await response.json();
    if (typeof data?.detail === "string") {
      return data.detail;
    }
    if (Array.isArray(data?.detail)) {
      return data.detail
        .map((item: { msg?: string }) => item?.msg || "Validation error")
        .join("; ");
    }
  } catch {
    // ignore JSON parse failure
  }
  return `Request failed with HTTP ${response.status}.`;
}

export async function fetchBackendHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE_URL}/health`, { cache: "no-store" });
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return res.json();
}

export async function fetchBulbulStatus(): Promise<IntegrationStatusResponse> {
  const res = await fetch(
    `${API_BASE_URL}/api/v1/integrations/sarvam/bulbul/status`,
    { cache: "no-store" }
  );
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return res.json();
}

export async function generateBulbulInspection(
  payload: BulbulGeneratePayload
): Promise<InspectionRecordResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/inspections/bulbul/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return res.json();
}

export async function fetchRecentInspections(
  limit = 10
): Promise<InspectionRecordResponse[]> {
  const res = await fetch(`${API_BASE_URL}/api/v1/inspections?limit=${limit}`, {
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return res.json();
}

export async function fetchProductCatalog(): Promise<CatalogProduct[]> {
  const res = await fetch(`${API_BASE_URL}/api/v1/catalog/products`, {
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return res.json();
}

export async function fetchExecutions(
  productKey?: string,
  inspectionId?: string
): Promise<ProductExecution[]> {
  const params = new URLSearchParams();
  if (productKey) params.set("product_key", productKey);
  if (inspectionId) params.set("inspection_id", inspectionId);
  const qs = params.toString() ? `?${params.toString()}` : "";
  const res = await fetch(`${API_BASE_URL}/api/v1/executions${qs}`, {
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return res.json();
}

export async function runSaarasTranscribe(
  inspectionId: string,
  mode: "transcribe" | "translate" | "verbatim" | "translit" | "codemix" = "transcribe",
  languageCode?: string
): Promise<ProductExecution> {
  const res = await fetch(
    `${API_BASE_URL}/api/v1/inspections/${inspectionId}/saaras/transcribe`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mode, language_code: languageCode || null }),
    }
  );
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return res.json();
}

export async function fetchTranslationTestCases(): Promise<TranslationTestCase[]> {
  const res = await fetch(`${API_BASE_URL}/api/v1/translations/test-cases`, {
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return res.json();
}

export async function runTranslationCompare(payload: {
  text: string;
  source_language_code: string;
  target_language_code: string;
  mode: "formal" | "modern-colloquial" | "classic-colloquial" | "code-mixed";
}): Promise<TranslationCompareResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/translations/compare`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return res.json();
}

export async function runEvidenceAnalysis(
  inspectionId: string
): Promise<ProductExecution> {
  const res = await fetch(
    `${API_BASE_URL}/api/v1/inspections/${inspectionId}/analysis`,
    { method: "POST" }
  );
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return res.json();
}

export async function runPrismClassify(
  inspectionId: string
): Promise<ProductExecution> {
  const res = await fetch(
    `${API_BASE_URL}/api/v1/inspections/${inspectionId}/classify`,
    { method: "POST" }
  );
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return res.json();
}

export function getDocumentDownloadUrl(documentId: string): string {
  return `${API_BASE_URL}/api/v1/documents/${documentId}/download`;
}

export async function uploadAndInspectDocument(
  file: File,
  language = "en",
  inspectionId?: string,
  caseId?: string
): Promise<DocumentInspectResponse> {
  const form = new FormData();
  form.append("file", file);
  form.append("language", language);
  if (inspectionId) form.append("inspection_id", inspectionId);
  if (caseId) form.append("case_id", caseId);
  const res = await fetch(`${API_BASE_URL}/api/v1/documents/inspect`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return res.json();
}

export async function fetchDocuments(caseId?: string): Promise<DocumentArtifact[]> {
  const qs = caseId ? `?case_id=${encodeURIComponent(caseId)}` : "";
  const res = await fetch(`${API_BASE_URL}/api/v1/documents${qs}`, {
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return res.json();
}

export async function createCase(payload: {
  title: string;
  description?: string;
  model: string;
}): Promise<CaseRecord> {
  const res = await fetch(`${API_BASE_URL}/api/v1/cases`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return res.json();
}

export async function fetchCases(limit = 30): Promise<CaseRecord[]> {
  const res = await fetch(`${API_BASE_URL}/api/v1/cases?limit=${limit}`, {
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return res.json();
}

export async function runDepartmentInspection(
  departmentId: "bulbul_breaker" | "emotionos" | "prosody_studio",
  payload: DepartmentInspectPayload
): Promise<InspectionRecordResponse> {
  const res = await fetch(
    `${API_BASE_URL}/api/v1/departments/${departmentId}/inspect`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }
  );
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return res.json();
}

export async function runDictateOnInspection(
  inspectionId: string,
  payload: { language_code?: string; case_id?: string } = {}
): Promise<ProductExecution> {
  const res = await fetch(
    `${API_BASE_URL}/api/v1/inspections/${inspectionId}/dictate`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }
  );
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return res.json();
}

export async function uploadAndDictateAudio(
  file: File,
  languageCode?: string,
  caseId?: string
): Promise<ProductExecution> {
  const form = new FormData();
  form.append("file", file);
  if (languageCode) form.append("language_code", languageCode);
  if (caseId) form.append("case_id", caseId);
  const res = await fetch(`${API_BASE_URL}/api/v1/dictate/upload`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return res.json();
}

export interface TokenFactoryModelOption {
  id: string;
  display_name: string;
  owned_by: string;
  context_length: number;
  access_label: string;
  capabilities: string;
}

export interface TokenFactoryBenchmark {
  id: string;
  title: string;
  description: string;
  default_prompt: string;
  required_keys: string[];
}

export interface TokenFactoryCompareResponse {
  benchmark_id: string;
  token_factory_model: ProductExecution;
  sarvam_105b: ProductExecution;
  comparison_note: string;
}

export async function fetchTokenFactoryModels(): Promise<TokenFactoryModelOption[]> {
  const res = await fetch(`${API_BASE_URL}/api/v1/token-factory/models`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function fetchTokenFactoryBenchmarks(): Promise<TokenFactoryBenchmark[]> {
  const res = await fetch(`${API_BASE_URL}/api/v1/token-factory/benchmarks`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function runTokenFactoryBenchmark(payload: {
  model_id: string;
  benchmark_id: string;
  prompt?: string;
  case_id?: string;
  temperature?: number;
}): Promise<ProductExecution> {
  const res = await fetch(`${API_BASE_URL}/api/v1/token-factory/run`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function compareTokenFactoryWith105b(payload: {
  model_id: string;
  benchmark_id: string;
  prompt?: string;
  case_id?: string;
  temperature?: number;
}): Promise<TokenFactoryCompareResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/token-factory/compare`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export interface DubbingConfig {
  supported_target_languages: string[];
  rate_inr_per_minute_per_language: number;
  editor_flow_default: boolean;
  pricing_note: string;
}

export interface DubbingSource {
  inspection_id: string;
  case_id: string | null;
  department_id: string | null;
  audio_id: string | null;
  filename: string;
  mime_type: string;
  file_size_bytes: number;
  duration_seconds: number | null;
  source_language_code: string;
  text_preview: string;
  created_at: string;
}

export interface DubbingExportDownload {
  id: string;
  export_id: string | null;
  target_language: string;
  export_type: string;
  filename: string;
  content_type: string;
  file_size_bytes: number;
  downloaded_at: string;
}

export interface DubbingJobRecord {
  id: string;
  job_id: string | null;
  case_id: string | null;
  inspection_id: string | null;
  execution_id: string | null;
  source_filename: string;
  source_duration_seconds: number | null;
  source_language_code: string;
  target_language_codes: string[];
  export_options: string[];
  voice_cloning: boolean;
  editor_flow: boolean;
  status: string;
  current_step: string | null;
  current_step_label: string | null;
  progress: number;
  exports: Array<{
    id: string;
    export_type: string;
    target_language: string;
    status: string;
    is_stale: boolean;
  }>;
  downloaded_exports: DubbingExportDownload[];
  api_request_id: string | null;
  error_code: string | null;
  error_message: string | null;
  duration_ms: number;
  created_at: string;
  updated_at: string;
}

export async function fetchDubbingConfig(): Promise<DubbingConfig> {
  const res = await fetch(`${API_BASE_URL}/api/v1/dubbing/config`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function fetchDubbingSources(limit = 25): Promise<DubbingSource[]> {
  const res = await fetch(`${API_BASE_URL}/api/v1/dubbing/sources?limit=${limit}`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function fetchDubbingJobs(caseId?: string): Promise<DubbingJobRecord[]> {
  const qs = caseId ? `?case_id=${encodeURIComponent(caseId)}` : "";
  const res = await fetch(`${API_BASE_URL}/api/v1/dubbing/jobs${qs}`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function createDubbingJob(payload: {
  inspection_id: string;
  target_language_codes: string[];
  source_language_code?: string;
  export_options?: string[];
  voice_cloning?: boolean;
  case_id?: string;
}): Promise<DubbingJobRecord> {
  const res = await fetch(`${API_BASE_URL}/api/v1/dubbing/jobs`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function refreshDubbingJob(recordId: string): Promise<DubbingJobRecord> {
  const res = await fetch(`${API_BASE_URL}/api/v1/dubbing/jobs/${recordId}/refresh`, {
    method: "POST",
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export function getDubbingExportAudioUrl(recordId: string, exportId: string): string {
  return `${API_BASE_URL}/api/v1/dubbing/jobs/${recordId}/exports/${exportId}/audio`;
}

export interface CaseDossierSummary {
  generated_at: string;
  rule_version: string;
  case: CaseRecord;
  verdict: string;
  rationale: string;
  department_tracker: Array<{ department_id: string; label: string; status: string }>;
  evidence_layers: {
    directly_measured: Record<string, unknown>;
    model_generated_assessments: Array<Record<string, unknown>>;
    human_assessments: Array<Record<string, unknown>>;
    heuristics_and_warnings: string[];
    missing_evidence_and_limitations: string[];
  };
  timeline: Array<{ id: string; event_type: string; summary: string; created_at: string }>;
  prior_reports: Array<{
    id: string;
    version: number;
    verdict: string;
    pdf_filename: string | null;
    pdf_size_bytes: number | null;
    created_at: string;
  }>;
}

export interface GeneratedDossierReport {
  id: string;
  case_id: string;
  version: number;
  verdict: string;
  rule_version: string;
  rationale: string;
  pdf_filename: string;
  pdf_size_bytes: number;
  download_url: string;
  created_at: string;
}

export async function fetchCaseDossier(caseId: string): Promise<CaseDossierSummary> {
  const res = await fetch(`${API_BASE_URL}/api/v1/cases/${caseId}/dossier`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function generateCaseDossierPdf(caseId: string): Promise<GeneratedDossierReport> {
  const res = await fetch(`${API_BASE_URL}/api/v1/cases/${caseId}/dossier/generate`, {
    method: "POST",
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export function getDossierPdfDownloadUrl(reportId: string): string {
  return `${API_BASE_URL}/api/v1/reports/${reportId}/download`;
}

export interface VoiceInvestigationRecord {
  id: string;
  case_id: string | null;
  investigation_type: string;
  department_id: string;
  status: string;
  source_text: string;
  language_code: string;
  speaker: string;
  model_id: string;
  results: Record<string, unknown>;
  saaras_analysis: Record<string, unknown> | null;
  acoustic_metrics: Record<string, unknown> | null;
  conclusion: string | null;
  created_at: string;
}

export async function fetchVoiceInvestigations(caseId?: string): Promise<VoiceInvestigationRecord[]> {
  const qs = caseId ? `?case_id=${encodeURIComponent(caseId)}` : "";
  const res = await fetch(`${API_BASE_URL}/api/v1/voice/investigations${qs}`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function runEmotionFadeInvestigation(payload: {
  passage: string;
  language_code: string;
  speaker: string;
  pace?: number;
  case_id?: string;
}): Promise<VoiceInvestigationRecord> {
  const res = await fetch(`${API_BASE_URL}/api/v1/voice/emotion-fade/run`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function analyzeEmotionFadeSaaras(investigationId: string): Promise<VoiceInvestigationRecord> {
  const res = await fetch(`${API_BASE_URL}/api/v1/voice/emotion-fade/${investigationId}/analyze-saaras`, {
    method: "POST",
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function submitHumanReview(
  investigationId: string,
  payload: {
    method_reviewed: string;
    emotional_consistency?: number;
    naturalness?: number;
    continuity?: number;
    delivery_change?: number;
    preference?: string;
    notes?: string;
  }
): Promise<Record<string, unknown>> {
  const res = await fetch(`${API_BASE_URL}/api/v1/voice/investigations/${investigationId}/review`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function runTranslationSpeechChain(payload: {
  source_text: string;
  source_language_code: string;
  target_language_code: string;
  case_id?: string;
  use_product_for_tts?: string;
}): Promise<Record<string, unknown>> {
  const res = await fetch(`${API_BASE_URL}/api/v1/workflows/translation-speech-chain`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export interface VoiceAgentStatusResponse {
  configured: boolean;
  status: "READY_FOR_CONNECT" | "BLOCKED";
  blocker: string | null;
  missing_env_vars: string[];
  dashboard_ids?: {
    org_id: string;
    workspace_id: string;
    app_id: string;
  } | null;
  read_only_tools: string[];
}

export async function fetchVoiceAgentStatus(): Promise<VoiceAgentStatusResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/voice-agent/status`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export function getApiBaseUrl(): string {
  return API_BASE_URL;
}

export function formatApiError(err: unknown, fallback: string): string {
  if (err instanceof TypeError && /failed to fetch/i.test(err.message)) {
    return (
      `Cannot reach Bureau API (${API_BASE_URL}). ` +
      `Check that the backend is awake and FRONTEND_URL allows this origin.`
    );
  }
  return err instanceof Error ? err.message : fallback;
}

export async function fetchOrchestratorRuns(caseId?: string): Promise<Array<Record<string, unknown>>> {
  const qs = caseId ? `?case_id=${encodeURIComponent(caseId)}` : "";
  const res = await fetch(`${API_BASE_URL}/api/v1/orchestrator/runs${qs}`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}
