// API'nin döndürdüğü verilerin tipleri (src/adapt_vision/domain/schemas.py ile aynı alanlar).

export interface Asset {
  id: string;
  category: string | null;
  defect_type: string | null;
  is_anomaly: boolean | null;
  official_split: string | null;
  width: number;
  height: number;
  sha256: string;
  source_id: string;
  image_url: string;
  mask_url: string | null;
}

export interface Case {
  id: string;
  asset_id: string;
  title: string;
  note: string | null;
  status: string;
  status_label: string;
  analysis: Record<string, unknown> | null;
  created_at: string;
  asset: Asset;
}

export interface OfficeEvent {
  seq: number;
  event_id: string;
  schema_version: string;
  trace_id: string;
  session_id: string | null;
  run_id: string | null;
  task_id: string | null;
  role_id: string | null;
  event_type: string;
  status: string | null;
  occurred_at: string;
  summary: string;
  progress: Record<string, unknown> | null;
  artifact_refs: unknown[];
  cost_delta: Record<string, unknown> | null;
  error_code: string | null;
  mode: "live" | "replay" | "synthetic";
}

export interface EventPage {
  events: OfficeEvent[];
  last_seq: number;
}

export interface RoleState {
  role_id: string;
  display_name: string;
  backend_roles: string[];
  desk: { x: number; z: number };
  color: string;
  description: string;
  status: string;
  current_task: string | null;
  last_seq: number | null;
}

export interface OfficeState {
  mode: "live" | "replay" | "synthetic";
  server_time: string;
  last_seq: number;
  roles: RoleState[];
}

export const ROLE_STATUS_LABELS: Record<string, string> = {
  idle: "Boşta",
  queued: "Sırada",
  assigned: "Görev aldı",
  running: "Çalışıyor",
  waiting_tool: "Araç sonucu bekliyor",
  waiting_human: "Senin onayını bekliyor",
  paused: "Duraklatıldı",
  completed: "Tamamladı",
  failed: "Hata",
  cancelled: "İptal edildi",
};
