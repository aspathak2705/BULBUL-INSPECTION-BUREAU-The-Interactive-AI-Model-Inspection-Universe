import type {
  BulbulGeneratePayload,
  HealthResponse,
  InspectionRecordResponse,
  IntegrationStatusResponse,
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
