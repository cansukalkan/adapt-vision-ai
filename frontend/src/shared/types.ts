// API'nin döndürdüğü verilerin tipleri (src/adapt_vision/domain/schemas.py ve office/layout.py).

export type EventMode = "live" | "replay" | "synthetic";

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

export interface Analysis {
  prediction_id: string;
  score: number;
  normal_reference_max: number | null;
  ratio_to_reference: number | null;
  reference_position: "above" | "within" | null;
  heatmap_url: string | null;
  overlay_url: string | null;
  model_version: string;
  notes: string[];
  created_at: string;
}

export interface TrailStep {
  step: string;
  role_id: string;
  status: string;
  summary: string;
  flags: string[];
  duration_ms: number | null;
  created_at: string;
}

export interface Case {
  id: string;
  asset_id: string;
  title: string;
  note: string | null;
  status: string;
  status_label: string;
  analysis: Analysis | null;
  quality: {
    status: string;
    summary: string | null;
    flags: string[];
    measurements: Record<string, number> | null;
    rules_version: string | null;
  } | null;
  trail: TrailStep[];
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
  target_role_id: string | null;
  event_type: string;
  status: string | null;
  occurred_at: string;
  summary: string;
  progress: { completed?: number; total?: number; unit?: string } | null;
  artifact_refs: unknown[];
  cost_delta: Record<string, unknown> | null;
  error_code: string | null;
  mode: EventMode;
}

export interface EventPage {
  events: OfficeEvent[];
  last_seq: number;
}

export interface Point {
  x: number;
  z: number;
}

export interface Department {
  department_id: string;
  name: string;
  color: string;
  accent: string;
  center: Point;
  size: { w: number; d: number };
  entrance: Point;
  description: string;
}

export interface AgentDef {
  role_id: string;
  display_name: string;
  department_id: string;
  backend_role: string;
  desk: Point;
  facing: "+z" | "-z";
  shirt: string;
  active_from_sprint: number;
  duty: string;
}

export interface StationDef {
  role_id: string;
  display_name: string;
  department_id: string | null;
  kind: "server_rack" | "review_desk";
  position: Point;
  active_from_sprint: number;
  duty: string;
}

export interface Layout {
  floor: { width: number; depth: number };
  corridor_z: number;
  departments: Department[];
  agents: AgentDef[];
  stations: StationDef[];
}

export interface AgentState {
  role_id: string;
  status: string;
  current_task: string | null;
  trace_id: string | null;
  last_seq: number | null;
  last_event_at: string | null;
}

export interface OfficeState {
  mode: EventMode;
  server_time: string;
  last_seq: number;
  agents: AgentState[];
  worker: { online: boolean; status: string | null; last_seen_at: string | null; current_job_id: string | null };
  queue: { queued: number; running: number };
}

export const STATUS_LABELS: Record<string, string> = {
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

export const ACTIVE_STATUSES = new Set(["assigned", "running", "waiting_tool", "waiting_human"]);

export interface ModelMeasurement {
  image: {
    n: number; n_anomalous: number; n_normal: number; auroc: number | null; auprc: number | null;
    auroc_ci95: { low: number | null; high: number | null };
  };
  pixel: { pixel_auroc: number | null; resolution: number };
  partition: string;
  split_id: string;
  model_version: string;
  measured_at: string;
}

export interface ModelQuality {
  category: string;
  models: { mobilenet?: ModelMeasurement; classic?: ModelMeasurement };
}
