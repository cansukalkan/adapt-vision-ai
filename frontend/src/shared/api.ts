// Backend API istemcisi. Bütün istekler aynı adresteki /api altına gider.

import type { Asset, Case, EventPage, Layout, ModelQuality, OfficeState } from "./types";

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
  caseDetail: (id: string) => request<Case>(`/api/cases/${encodeURIComponent(id)}`),
  analyze: (id: string) => request<Case>(`/api/cases/${encodeURIComponent(id)}/analyze`, { method: "POST" }),
  modelQuality: (category: string) =>
    request<ModelQuality>(`/api/models/quality/${encodeURIComponent(category)}`),
  createCase: (body: { asset_id: string; title?: string; idempotency_key: string }) =>
    request<Case>("/api/cases", { method: "POST", body: JSON.stringify(body) }),
};
