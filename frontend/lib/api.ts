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
