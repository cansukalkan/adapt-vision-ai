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

// Zincir: [rol, çalışırken yazan, bitince yazan]. Her halka bir önceki rolden görev devri alır.
// 30 ajanın ve iki istasyonun hepsi en az bir kez çalışır (DEC-006).
const CHAIN: [string, string, string][] = [
  ["supervisor", "Örnek vaka kabul ediliyor", "Vaka kabul edildi"],
  ["queue_manager", "İş kuyruğa alınıyor", "İş sahiplenildi (örnek)"],
  ["router", "Rota kuralla belirleniyor", "Rota: kalite → görsel → ikinci görüş → deney → kanıt"],
  ["integrity_checker", "Parmak izi ve açılabilirlik", "Dosya sağlam"],
  ["split_guardian", "Bölüm kontrolü", "Araştırmaya açık bölüm (dev)"],
  ["quality_inspector", "Bulanıklık ve pozlama ölçülüyor", "Örnek uyarı: düşük pozlama"],
  ["duplicate_detector", "Yakın tekrar aranıyor", "Tekrar yok"],
  ["data_reliability", "Kalite bulgusu yorumlanıyor", "Işık normalizasyonuyla yeniden analiz istendi"],
  ["lineage_keeper", "Türetilmiş görüntü kaydı", "Veri sürümü yazıldı (örnek)"],
  ["bank_keeper", "Normal referans bankası", "Banka önbellekten yüklendi"],
  ["feature_extractor", "Özellikler çıkarılıyor", "Özellik haritası hazır"],
  ["patch_matcher", "Bölgeler eşleştiriliyor", "Örnek skor üretildi"],
  ["heatmap_artist", "Isı haritası çiziliyor", "Isı haritası ve bindirme hazır"],
  ["vision_analyst", "Skor referansla karşılaştırılıyor", "Skor referans sınırına yakın"],
  ["failure_analyst", "Klasik modelle ikinci görüş", "Örnek hipotez: aydınlatma farkı"],
  ["campaign_manager", "Örnek kampanya açılıyor", "Kampanya açıldı"],
  ["condition_designer", "Koşul tanımlanıyor", "Koşul: aydınlatma kayması (örnek)"],
  ["experiment_planner", "İzinli katalogdan adaylar", "2 aday hazır"],
  ["policy_selector", "Aday sırası", "Sıra: ışık normalizasyonu, banka boyutu"],
  ["cost_estimator", "Süre tahmini", "Tahmin oturuma sığıyor"],
  ["session_manager", "Oturum kapısı", "Yeni iş başlatılabilir"],
  ["dbade_decision", "Bütçe ve beklenen fayda", "Seçilen: ışık normalizasyonu (örnek)"],
  ["experiment_runner", "İzole deney çalışıyor", "Deney bitti (örnek maliyet kaydı)"],
  ["acceptance_judge", "Kabul kapısı uygulanıyor", "KABUL (örnek)"],
  ["budget_keeper", "Bütçe sayılıyor", "Bütçe içinde"],
  ["evidence_researcher", "Onaylı belgelerde pasaj aranıyor", "1 destekleyen, 1 çelişen örnek pasaj"],
  ["schema_gatekeeper", "Mesaj şeması denetleniyor", "Şema geçerli"],
  ["permission_gatekeeper", "Eylem izni denetleniyor", "İzinli eylem"],
  ["validator", "İddialar kaynaklarla karşılaştırılıyor", "Desteksiz 1 iddia çıkarıldı (örnek)"],
  ["maintenance_advisor", "İnceleme önceliği hazırlanıyor", "Öneri: ek fotoğraf ve uzman incelemesi (örnek)"],
  ["reporter", "Rapor yazılıyor", "Örnek rapor hazır"],
];

const SCRIPT: Step[] = [];
CHAIN.forEach(([role, working, done], index) => {
  if (index > 0) SCRIPT.push({ handoff: [CHAIN[index - 1][0], role], summary: `Görev devredildi: ${working}` });
  SCRIPT.push({ role, status: "running", summary: working });
  if (role === "bank_keeper" || role === "experiment_runner") {
    SCRIPT.push({ role, status: "running", summary: working, progress: [2, 3] });
  }
  SCRIPT.push({ role, status: "completed", type: "tool_completed", summary: done });
});
SCRIPT.push(
  { handoff: ["reporter", "human_review"], summary: "Rapor İnsan Onay Masası'na gönderildi" },
  { role: "human_review", status: "waiting_human", type: "review_requested",
    summary: "Örnek vaka insan onayını bekliyor" },
);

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
