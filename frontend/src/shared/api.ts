// Backend API istemcisi. Bütün istekler aynı adresteki /api altına gider.

import type {
  Asset, Campaign, Case, EventPage, ExperimentCatalog, HealthReport, Layout, ModelQuality,
  Architecture, BankCandidate, Certification, Explanation, MatrixResponse, MetricsExtended, OfficeState, ProjectSummary, WorkSession,
} from "./types";

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string,
    message: string,
  ) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, {
      ...init,
      headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    });
  } catch {
    throw new ApiError(0, "NETWORK", "Sunucuya ulaşılamıyor. 'uv run adapt serve' açık mı?");
  }
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const error = body?.error;
    throw new ApiError(
      response.status,
      error?.code ?? body?.status ?? "HTTP_ERROR",
      error?.message ?? `İstek başarısız (HTTP ${response.status})`,
    );
  }
  return body as T;
}

export const api = {
  layout: () => request<Layout>("/api/office/layout"),
  officeState: () => request<OfficeState>("/api/office/state"),
  events: (afterSeq: number, limit = 100) =>
    request<EventPage>(`/api/office/events?after_seq=${afterSeq}&limit=${limit}`),
  traceEvents: (traceId: string) =>
    request<EventPage>(`/api/office/events?trace_id=${encodeURIComponent(traceId)}&limit=500`),
  assets: () => request<Asset[]>("/api/assets"),
  cases: () => request<Case[]>("/api/cases"),
  certification: () => request<Certification>("/api/certification"),
  caseDetail: (id: string) => request<Case>(`/api/cases/${encodeURIComponent(id)}`),
  analyze: (id: string) => request<Case>(`/api/cases/${encodeURIComponent(id)}/analyze`, { method: "POST" }),
  review: (id: string, decision: "approve" | "reject" | "needs_evidence", note?: string) =>
    request<Case>(`/api/cases/${encodeURIComponent(id)}/review`, {
      method: "POST", body: JSON.stringify({ decision, note: note || null }),
    }),
  explain: (id: string) =>
    request<Explanation>(`/api/cases/${encodeURIComponent(id)}/explanation`, { method: "POST" }),
  bankCandidates: () => request<BankCandidate[]>("/api/bank-candidates"),
  decideCandidate: (id: string, decision: "approve" | "decline") =>
    request<BankCandidate>(`/api/bank-candidates/${encodeURIComponent(id)}/decision`, {
      method: "POST", body: JSON.stringify({ decision }),
    }),
  modelQuality: (category: string) =>
    request<ModelQuality>(`/api/models/quality/${encodeURIComponent(category)}`),
  createCase: (body: { asset_id: string; title?: string; idempotency_key: string }) =>
    request<Case>("/api/cases", { method: "POST", body: JSON.stringify(body) }),
  experimentCatalog: () => request<ExperimentCatalog>("/api/experiments/catalog"),
  projectSummary: () => request<ProjectSummary>("/api/project/summary"),
  projectMetrics: () => request<MetricsExtended>("/api/project/metrics"),
  architecture: () => request<Architecture>("/api/project/architecture"),
  agentCards: () => request<{ agents: { role_id: string; display_name: string }[] }>("/api/a2a/agents"),
  dataHealth: () => request<{ reports: HealthReport[] }>("/api/data-health"),
  currentSession: () => request<{ session: WorkSession | null }>("/api/sessions/current"),
  startSession: (note?: string) =>
    request<{ session: WorkSession }>("/api/sessions", { method: "POST", body: JSON.stringify({ note }) }),
  sessionAction: (action: "pause" | "resume" | "close") =>
    request<{ session: WorkSession }>(`/api/sessions/current/${action}`, { method: "POST" }),
  campaigns: () => request<{ campaigns: Campaign[] }>("/api/campaigns?limit=200"),
  matrix: () => request<MatrixResponse>("/api/experiments/matrix"),
  campaign: (id: string) => request<{ campaign: Campaign }>(`/api/campaigns/${encodeURIComponent(id)}`),
  createCampaign: (body: { policy: string; condition: string; seed: number; category: string }) =>
    request<{ campaign: Campaign }>("/api/campaigns", { method: "POST", body: JSON.stringify(body) }),
};
