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
  decision_threshold?: number | null;
  threshold_source?: string | null;
  predicted_defect?: boolean | null;
  model_metrics?: Record<string, any> | null;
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

export interface Triage {
  route: "auto" | "human";
  reasons: string[];
  decision: "defect" | "normal";
  rule: string;
  ratio: number;
  classic_above: boolean | null;
  /** DEC-021 §B: otomatik karar rastgele denetime seçildi mi? */
  audit?: boolean;
}

/** DEC-021 §B: Kendini Kanıtlayan Sistem (garanti kartı). */
export interface Certification {
  target: { alpha: number; delta: number; band: string | null; audit_rate: number };
  lab: { n: number; errors: number };
  production: { n: number; errors: number; pending: number; evidence: number };
  evidence: number;
  threshold: number;
  certified: boolean;
  needed_clean_audits: number | null;
}

/** DEC-019 §3: açıklama ajanı (kararı vermez). */
export interface Explanation {
  text: string;
  source: "template" | "llm";
  llm_available?: boolean;
  note?: string;
  model?: string;
}

export interface BankCandidate {
  id: string;
  case_id: string;
  category: string;
  status: "pending" | "approved" | "declined" | "applied" | "failed";
  status_label: string;
  score: number | null;
  threshold: number | null;
  note: string | null;
  image_url: string;
  result: { version?: string; promoted?: boolean; summary?: string };
  created_at: string | null;
  decided_at: string | null;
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
    blur_check?: { checked: boolean; normalized_sharpness: number; threshold?: number; reason?: string } | null;
  } | null;
  trail: TrailStep[];
  route: {
    route: string;
    called: string[];
    not_called: { role_id: string; reason: string }[];
    reasons: string[];
    optional_steps: string[];
  } | null;
  verdict: {
    status: "clear" | "insufficient_evidence";
    reference_position: string;
    sides: Record<string, boolean>;
    uncertainties: string[];
    request: string | null;
  } | null;
  reviews: Review[];
  evidence: {
    claims: EvidenceClaim[];
    supported: number;
    total: number;
    unsupported: string[];
  } | null;
  advice: { priority: string; advice: string; limits: string } | null;
  judge?: { version: string; passed: boolean; score: number; critical_failed: string[];
    checks: { id: string; title: string; ok: boolean; critical: boolean; detail: string }[] } | null;
  consistency?: Consistency | null;
  triage?: Triage | null;
  explanation?: Explanation | null;
  created_at: string;
  asset: Asset;
}

/** "Ek kanıt iste": dönüşüm altında tutarlılık (gerçek başka açı değil; Öncelik 6). */
export interface Consistency {
  status: "completed" | "failed";
  summary: string;
  version?: string;
  views: { name: string; label: string; score: number; ratio: number; defect: boolean; image_url: string }[];
  n_views?: number;
  mean?: number;
  std?: number;
  cv?: number | null;
  threshold?: number;
  original_defect?: boolean;
  defect_votes?: number;
  agreement?: number;
  consistent?: boolean;
  verdict_text?: string;
  orientation_note?: string;
  disclaimer?: string;
}

export interface EvidenceClaim {
  claim_id: string;
  kind: "measured" | "literature";
  text_tr: string;
  supported: boolean;
  support: string;
  evidence?: { passage_id: string; title: string; url: string; location: string; text: string; license: string }[];
}

export interface Review {
  id: string;
  decision: "approve" | "reject" | "needs_evidence";
  decision_label: string;
  note: string | null;
  reviewer: string;
  prediction_id: string | null;
  created_at: string;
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
  current_sprint: number;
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

// ── Deneyler sekmesi ────────────────────────────────────────────────────────────────

export interface WorkSession {
  session_id: string;
  status: "active" | "paused" | "closed";
  elapsed_seconds: number;
  remaining_seconds: number;
  new_work_cutoff_seconds: number;
  limit_seconds: number;
  can_start_new_work: boolean;
  started_at: string;
  note: string | null;
}

export interface ExperimentCatalog {
  catalog_id: string;
  policies: { id: string; label: string }[];
  conditions: { id: string; label_tr: string; transform: Record<string, unknown> | null }[];
  actions: { id: string; label: string; family: string }[];
  guardrails: Record<string, number>;
  budget: Record<string, number>;
  categories: string[];
}

export interface HealthIssue {
  image_path: string;
  partition: string;
  issue_type: string;
  severity: "info" | "warning" | "blocking";
  disposition: string;
  measurement: Record<string, unknown>;
}

export interface HealthReport {
  category: string;
  run_id: string | null;
  rules_version?: string;
  created_at?: string;
  summary?: {
    experiments_allowed?: boolean;
    blocking?: number;
    images_checked?: number;
    per_partition?: Record<string, number>;
    near_duplicate?: { reliable?: boolean; images_with_partner_ratio?: number;
      closest_pairs?: { a: string; b: string; distance: number; crosses_partitions: boolean }[] };
    reference?: { mean_brightness: number; laplacian_variance: number };
  };
  issue_counts?: Record<string, number>;
  quarantined?: number;
  issues?: HealthIssue[];
  issues_truncated?: boolean;
}

export interface CampaignCandidate {
  step_index: number;
  action_id: string;
  label: string;
  family: string;
  decision: "accepted" | "rejected" | "failed" | "skipped";
  auroc: number | null;
  clean_auroc: number | null;
  delta: number | null;
  reason: string;
  wall_seconds: number | null;
  cpu_seconds: number | null;
  estimate_seconds: number | null;
  nominal_seconds?: number | null;
  decision_trace?: DecisionTrace | null;
}

export interface DecisionRow {
  action_id: string;
  label: string | null;
  family: string;
  mu0?: number;
  family_shift?: number;
  mu?: number;
  sigma?: number;
  nominal_seconds: number;
  score?: number;
  verdict?: string;
}

export interface DecisionTrace {
  selector: string;
  chosen: string | null;
  reason: string;
  bucket: string | null;
  table: DecisionRow[];
}

export interface Comparison {
  a: string;
  b: string;
  role: string;
  n_cells: number;
  mean_difference: number;
  ci95: [number, number];
  wins: number;
  ties: number;
  losses: number;
  p_sign_flip: number;
  p_holm?: number;
}

export interface MatrixResponse {
  protocol: {
    protocol_id: string;
    status: string;
    frozen_at: string | null;
    content_sha256: string | null;
    integrity: string[];
    nominal_budget_seconds: number | null;
    policies: string[];
    conditions: string[];
    seeds: number[];
    not_run: Record<string, string>;
    labels: Record<string, string>;
  } | null;
  progress: Record<string, number>;
  report: {
    summary: { policy: string; n: number; auc_norm_mean: number; auc_norm_sd: number; gain_mean: number;
      final_mean: number; nominal_spent_mean: number; candidates_mean: number; accepted_mean: number }[];
    confirmatory: Comparison[];
    exploratory: Comparison[];
    practical_difference: number;
    cells: { campaign_id: string; policy: string; condition: string; seed: number; gain: number; auc_norm: number }[];
  } | null;
  confirmation?: { campaigns: Record<string, { confirm_gain: number | null }> } | null;
}

export interface Campaign {
  id: string;
  policy: string;
  policy_label: string;
  category: string;
  condition: string;
  seed: number;
  status: "queued" | "running" | "paused" | "completed" | "failed";
  session_id: string | null;
  baseline_auroc: number | null;
  baseline_clean_auroc: number | null;
  incumbent_auroc: number | null;
  incumbent_clean_auroc: number | null;
  accepted: number;
  candidate_count: number;
  spent: { wall_seconds?: number; nominal_seconds?: number };
  protocol_id?: string | null;
  final_decision?: DecisionTrace | null;
  stop_reason: string | null;
  created_at: string;
  updated_at: string;
  incumbent_config?: Record<string, unknown> | null;
  plan?: { action_id: string; label: string }[];
  steps?: { step: string; role_id: string; status: string; output: Record<string, unknown>; duration_ms: number | null }[];
  candidates?: CampaignCandidate[];
}

// ---- Proje özeti (/api/project/summary) --------------------------------------------------------

export interface ProjectSummary {
  current_sprint: number | null;
  split: { available: boolean; total_images?: number; categories?: number; thesis_categories?: string[];
    partitions?: { id: string; label: string; count: number }[]; locked_sha256?: string };
  gallery: { available: boolean; total: number; anomalous: number;
    categories: { category: string; images: number; defects: string[] }[] };
  agents: { available: boolean; total?: number; routing?: string;
    departments?: { name: string; description: string; accent: string; agents: string[] }[] };
  models: { available: boolean; active?: string; encoder?: string;
    versions?: { id: string; note: string; type?: string; max_patches: number | null; categories: string[]; active: boolean }[] };
  final: { available: boolean; cells?: number; sign_kept?: { kept: number; total: number };
    inspection?: { category: string; mobilenet?: AurocCell; classic?: AurocCell }[];
    policies?: { policy: string; label: string; final_gain_mean: number; n: number }[];
    comparisons?: { a: string; b: string; role: string; mean_difference: number; ci95: [number, number] | null;
      p_holm: number | null; wins: number; ties: number; losses: number }[] };
  final_v3?: { available: boolean; run_id?: string; rows?: { category: string; run?: string; second_evaluation?: boolean; pc256?: V3Cell; v1?: V3Cell }[];
    summary?: { categories: number; auroc: number; balanced_accuracy: number; accuracy: number } | null;
    summary_first_opening?: { categories: number; auroc: number; balanced_accuracy: number; accuracy: number } | null };
  metrics_extended?: MetricsExtended;
  dbade_v2?: DbadeV2;
  decisions: { id: string; title: string; status: string }[];
  hitl?: HitlSummary | null;
}

export interface DbadeComparison { a: string; b: string; role: string; unit?: string; n_cells: number;
  mean_difference: number; ci95: [number, number] | null; wins: number; ties: number; losses: number;
  p_sign_flip: number | null; p_holm?: number | null }
export interface DbadeV2 { available: boolean; complete?: boolean; completed_campaigns?: number;
  expected_campaigns?: number; confirmatory?: DbadeComparison[]; gain_comparisons?: DbadeComparison[];
  summary?: { policy: string; n: number; auc_norm_mean: number; final_mean: number; gain_mean: number;
    nominal_spent_mean: number }[];
  confirmation?: { done: boolean; positive_gains: number; kept: number } }

export interface Confusion { tp: number; fp: number; tn: number; fn: number }
export interface AtThreshold { threshold: number; n: number; confusion: Confusion; precision: number | null;
  recall: number | null; specificity: number | null; f1: number | null; accuracy: number | null;
  balanced_accuracy: number | null }
export interface F1Max { f1_max: number | null; threshold: number | null }
export interface FinalImageMetrics { category: string; run_id: string; n: number; n_anomalous: number;
  n_normal: number; auroc: number | null; aupr: number | null; at_frozen_threshold: AtThreshold; f1_max: F1Max;
  second_evaluation?: boolean; by_defect?: Record<string, { n: number; caught: number; recall: number }> }
export interface DevConfirmMetrics { category: string; n: number; n_anomalous: number; n_normal: number;
  image: { auroc: number | null; aupr: number | null; at_frozen_threshold: AtThreshold; f1_max: F1Max };
  pixel: { pixel_auroc: number | null; pixel_ap: number | null; pixel_f1_max: number | null;
    aupro_0_3: number | null; resolution: number } }
export interface MetricsExtended { available: boolean; updated_at?: string; model?: string;
  final_image?: FinalImageMetrics[]; dev_confirm?: DevConfirmMetrics[];
  final_image_total?: { n: number; products: number; at_frozen_threshold: AtThreshold;
    macro: { auroc: number; aupr: number; f1_max: number } } | null }

export interface V3Cell { auroc: number; balanced_accuracy: number; accuracy: number; recall: number;
  specificity: number; f1: number; n: number; always_defect: number }

export interface AurocCell { auroc: number | null; low: number | null; high: number | null; n: number | null }

export interface Architecture {
  components: { id: string; name: string; ok: boolean | null; detail: string }[];
  case_graph: { chain: string; nodes: { step: string; requires: string; role: string; optional: boolean }[];
    edges: { from: string; to: string }[] };
}

export interface HitlRoutingCell {
  n: number; n_auto: number; auto_share: number; auto_accuracy: number | null; auto_errors: number;
  v3_errors: number; errors_routed_to_human: number; v3_accuracy: number; system_accuracy_upper: number;
}

export interface HitlSummary {
  routing: Record<string, Record<string, HitlRoutingCell>>;
  feedback?: Record<string, number>;
  raters?: { n_items: number; n_raters: number; pairs: { a: string; b: string; n: number; kappa1: number | null; kappa2: number | null }[];
    fleiss: Record<string, number | null> };
}
