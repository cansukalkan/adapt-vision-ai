// SENTETİK DEMO senaryosu: bütün departmanların nasıl birlikte çalışacağını göstermek içindir.
//
// - Tamamen tarayıcıda üretilir; backend'e hiçbir şey yazılmaz.
// - Her olayın modu "synthetic"tir ve ekranda kalıcı "SENTETİK DEMO" rozeti görünür.
// - Buradaki sayılar ve cümleler örnektir; gerçek bir sonuç veya tez bulgusu değildir.

import type { OfficeEvent } from "../shared/types";

export const SYNTHETIC_TRACE = "sentetik_demo";

type Step =
  | { handoff: [string, string]; summary: string }
  | { role: string; status: string; summary: string; type?: string; progress?: [number, number] };

const SCRIPT: Step[] = [
  { role: "supervisor", status: "running", summary: "Örnek vaka kabul ediliyor" },
  { role: "supervisor", status: "completed", type: "tool_completed",
    summary: "Rota: Veri → Görsel → Hata → Deney → D-BADE → Kanıt → Denetim → Bakım" },
  { handoff: ["supervisor", "data_reliability"], summary: "Dosya kontrolü için devredildi" },
  { role: "data_reliability", status: "running", summary: "Parmak izi ve kalite kontrolü" },
  { role: "data_reliability", status: "completed", type: "tool_completed",
    summary: "Dosya sağlam; örnek uyarı: hafif bulanıklık" },
  { handoff: ["data_reliability", "vision_analyst"], summary: "Görsel analize devredildi" },
  { role: "vision_analyst", status: "running", summary: "Normal referans bankası", progress: [30, 100] },
  { role: "vision_analyst", status: "running", summary: "Normal referans bankası", progress: [70, 100] },
  { role: "vision_analyst", status: "completed", type: "tool_completed",
    summary: "Örnek skor üretildi ve ısı haritası çizildi" },
  { handoff: ["vision_analyst", "failure_analyst"], summary: "Hata profili için devredildi" },
  { role: "failure_analyst", status: "running", summary: "Yanlış alarm ve kaçırma hipotezleri" },
  { role: "failure_analyst", status: "completed", type: "tool_completed",
    summary: "Örnek hipotez: aydınlatma farkı" },
  { handoff: ["failure_analyst", "experiment_planner"], summary: "Deney planı için devredildi" },
  { role: "experiment_planner", status: "running", summary: "İzinli katalogdan deney adayları" },
  { role: "experiment_planner", status: "completed", type: "tool_completed",
    summary: "2 aday: ışık normalizasyonu, banka boyutu" },
  { handoff: ["experiment_planner", "dbade_decision"], summary: "Seçim için devredildi" },
  { role: "dbade_decision", status: "running", summary: "Bütçe ve beklenen fayda karşılaştırılıyor" },
  { role: "dbade_decision", status: "completed", type: "tool_completed",
    summary: "Seçilen: ışık normalizasyonu (örnek)" },
  { handoff: ["dbade_decision", "experiment_runner"], summary: "Deney sunucuya gönderildi" },
  { role: "experiment_runner", status: "running", summary: "İzole deney çalışıyor", progress: [1, 3] },
  { role: "experiment_runner", status: "running", summary: "İzole deney çalışıyor", progress: [3, 3] },
  { role: "experiment_runner", status: "completed", type: "tool_completed",
    summary: "Deney bitti (örnek maliyet kaydı)" },
  { handoff: ["dbade_decision", "evidence_researcher"], summary: "Kanıt araştırmasına devredildi" },
  { role: "evidence_researcher", status: "running", summary: "Onaylı belgelerde pasaj aranıyor" },
  { role: "evidence_researcher", status: "completed", type: "tool_completed",
    summary: "1 destekleyen, 1 çelişen örnek pasaj" },
  { handoff: ["evidence_researcher", "validator"], summary: "Denetime devredildi" },
  { role: "validator", status: "running", summary: "İddialar kaynaklarla karşılaştırılıyor" },
  { role: "validator", status: "completed", type: "tool_completed",
    summary: "Desteksiz 1 iddia çıkarıldı (örnek)" },
  { handoff: ["validator", "maintenance_advisor"], summary: "Bakım önerisi için devredildi" },
  { role: "maintenance_advisor", status: "running", summary: "İnceleme önceliği hazırlanıyor" },
  { role: "maintenance_advisor", status: "completed", type: "tool_completed",
    summary: "Öneri: ek fotoğraf ve uzman incelemesi (örnek)" },
  { handoff: ["maintenance_advisor", "supervisor"], summary: "Rapor koordinatöre döndü" },
  { role: "supervisor", status: "completed", type: "tool_completed", summary: "Örnek rapor toplandı" },
  { role: "human_review", status: "waiting_human", type: "review_requested",
    summary: "Örnek vaka insan onayını bekliyor" },
];

export function buildSyntheticScenario(startSeq = 1, now = new Date()): OfficeEvent[] {
  return SCRIPT.map((step, index) => {
    const seq = startSeq + index;
    const base: OfficeEvent = {
      seq,
      event_id: `syn_${seq}`,
      schema_version: "1.0",
      trace_id: SYNTHETIC_TRACE,
      session_id: null,
      run_id: null,
      task_id: null,
      role_id: null,
      target_role_id: null,
      event_type: "tool_started",
      status: null,
      occurred_at: new Date(now.getTime() + index * 1000).toISOString(),
      summary: step.summary,
      progress: null,
      artifact_refs: [],
      cost_delta: null,
      error_code: null,
      mode: "synthetic",
    };
    if ("handoff" in step) {
      return { ...base, event_type: "handoff", role_id: step.handoff[0], target_role_id: step.handoff[1] };
    }
    const progress = step.progress ? { completed: step.progress[0], total: step.progress[1] } : null;
    return {
      ...base,
      role_id: step.role,
      status: step.status,
      event_type: step.type ?? (progress ? "tool_progress" : "tool_started"),
      progress,
    };
  });
}
