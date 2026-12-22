// Muayene sayfası: görüntü seç → vaka aç → ajanlar çalışır → sonuç (skor, ısı haritası) gelir.
//
// Sayfa canlı olay akışını dinler: seçili vakayla ilgili bir olay geldiğinde ayrıntı kendiliğinden
// yenilenir. Böylece kullanıcı ajanların işi bitirdiğini sayfayı yenilemeden görür.

import "../shared/shell.css";
import "./style.css";
import "@fontsource/poppins/400.css";
import "@fontsource/poppins/500.css";
import "@fontsource/poppins/600.css";
import "../shared/theme.css";

import { ApiError, api } from "../shared/api";
import { byId, describeAsset, el, formatTime } from "../shared/dom";
import { categoryName } from "../shared/labels";
import { decorateHeadings } from "../shared/icons";
import { confusionCard } from "../shared/confusion";
import { setConnectionBadge, watchOfficeState } from "../shared/shell";
import { LiveFeed } from "../shared/stream";
import type { Asset, Case, Certification, Layout, MetricsExtended, OfficeEvent } from "../shared/types";

const FLAG_TEXT: Record<string, string> = {
  blur_warning: "bulanıklık uyarısı",
  underexposed: "çok karanlık",
  overexposed: "çok parlak",
  low_contrast: "düşük kontrast",
};
const STEP_TEXT: Record<string, string> = {
  claim: "İşin sahiplenilmesi",
  intake: "Vaka kabulü",
  route: "İlk rota",
  integrity: "Dosya bütünlüğü",
  split: "Split kontrolü",
  quality: "Kalite ölçümü",
  duplicates: "Yakın tekrar kontrolü",
  data: "Kalite bulgusunun yorumu",
  bank: "Normal referans bankası",
  features: "Özellik çıkarımı",
  match: "Patch eşleştirme (skor)",
  heatmap: "Isı haritası",
  lineage: "Dosya kaynağı ve özeti",
  vision: "Görsel bulgu",
  route_review: "Ek uzman kararı",
  schema: "Mesaj şeması kapısı",
  permission: "Eylem izni kapısı",
  budget: "Ek uzman bütçesi",
  reanalysis_features: "Yeniden analiz: özellikler",
  reanalysis_match: "Yeniden analiz: skor",
  reanalysis: "İki analizin karşılaştırılması",
  second_opinion: "Klasik modelle ikinci görüş",
  triage: "Yönlendirme: insana mı, otomatik mi",
  bank_update: "Geri besleme: bankaya ekleme",
  consistency_check: "Ek kanıt",
  validate: "Denetim ve son karar",
  evidence: "Kanıt araması",
  claim_check: "İddia–kaynak denetimi",
  maintenance: "İnceleme önceliği önerisi",
  report: "Vaka raporu",
  judge: "Hakem: tamamlanma kriterleri (DoD)",
  consistency: "Ek kanıt: dönüşüm altında tutarlılık",
  finalize: "İnsan Onay Masası'na gönderim",
};
const RERUNNABLE = new Set(["created", "failed", "awaiting_review", "analyzed", "approved", "rejected", "needs_evidence", "auto_decided"]);
const REVIEWABLE = new Set(["awaiting_review", "needs_evidence", "auto_decided"]);
const ROUTE_TEXT: Record<string, string> = {
  standart: "Standart: temiz ve açık vaka, ek uzman çağrılmadı",
  kalite: "Kalite: görüntü kalitesi sorunu, Veri Uzmanı yeniden analiz istedi",
  belirsiz: "Belirsiz: skor sınıra yakın, Hata Analisti ikinci görüş aldı",
};

let layout: Layout | null = null;
let assets: Asset[] = [];
let cases: Case[] = [];
let selectedAsset: string | null = null;
let selectedCase: string | null = null;
let pendingKey: string | null = null;
let refreshTimer = 0;
// Genişletilmiş metrikler bir kez alınır (dosya değişmez; sunucu yeniden okumaz).
let metricsPromise: Promise<MetricsExtended | null> | null = null;
function loadMetrics(): Promise<MetricsExtended | null> {
  metricsPromise ??= api.projectMetrics().catch(() => null);
  return metricsPromise;
}

/** Vakanın ürünü için karışıklık matrisi kartı: final varsa final (kayıtlı skorlardan),
 * yoksa dev_confirm; piksel metrikleri dev_confirm'den. */
function confusionFor(category: string, metrics: MetricsExtended | null): HTMLElement | null {
  if (!metrics?.available) return null;
  const name = categoryName(category);
  const fin = metrics.final_image?.find((r) => r.category === category);
  const dev = metrics.dev_confirm?.find((r) => r.category === category);
  if (fin) {
    return confusionCard({ title: `Karışıklık matrisi · ${name}`, source: `Final test (bir kez açıldı) · ${fin.n} görüntü · kayıtlı skorlardan`,
      at: fin.at_frozen_threshold, aupr: fin.aupr, f1Max: fin.f1_max, pixel: dev?.pixel ?? null });
  }
  if (dev) {
    return confusionCard({ title: `Karışıklık matrisi · ${name}`, source: `dev_confirm (geliştirme ölçümü; bu ürünün finali v1 ile açıldı) · ${dev.n} görüntü`,
      at: dev.image.at_frozen_threshold, aupr: dev.image.aupr, f1Max: dev.image.f1_max, pixel: dev.pixel });
  }
  return null;
}

// DEC-019 §4 ile birleştirilen iki rolün eski kayıtları: kayıt değiştirilmez, yalnız adı okunur gösterilir.
const LEGACY_ROLES: Record<string, string> = {
  queue_manager: "Koordinatör (eski kayıt: Kuyruk Sorumlusu)",
  maintenance_advisor: "Raporlayıcı (eski kayıt: Bakım Danışmanı)",
};

function roleName(roleId: string): string {
  return layout?.agents.find((a) => a.role_id === roleId)?.display_name ?? LEGACY_ROLES[roleId] ?? roleId;
}

// ---- görüntü seçimi ve vaka oluşturma ------------------------------------------------------

type StateFilter = "all" | "good" | "defect";
let categoryFilter = "all";
let stateFilter: StateFilter = "all";

function chip(label: string, active: boolean, onClick: () => void): HTMLButtonElement {
  const button = el("button", { className: "chip", text: label, attrs: { type: "button", "aria-pressed": String(active) } });
  button.addEventListener("click", onClick);
  return button;
}

function renderFilters(): void {
  const counts = new Map<string, number>();
  for (const asset of assets) counts.set(asset.category ?? "?", (counts.get(asset.category ?? "?") ?? 0) + 1);
  const categories = [...counts.keys()].sort();
  const setCategory = (value: string) => () => { categoryFilter = value; renderAssets(); };
  const setState = (value: StateFilter) => () => { stateFilter = value; renderAssets(); };
  byId("asset-filters").replaceChildren(
    el("div", { className: "chip-row", attrs: { role: "group", "aria-label": "Ürün" } },
      chip(`Tümü (${assets.length})`, categoryFilter === "all", setCategory("all")),
      ...categories.map((c) => chip(`${categoryName(c)} (${counts.get(c)})`, categoryFilter === c, setCategory(c)))),
    el("div", { className: "chip-row", attrs: { role: "group", "aria-label": "Durum" } },
      chip("Hepsi", stateFilter === "all", setState("all")),
      chip("Sağlam", stateFilter === "good", setState("good")),
      chip("Kusurlu", stateFilter === "defect", setState("defect"))));
}

function visibleAssets(): Asset[] {
  return assets.filter((a) => (categoryFilter === "all" || a.category === categoryFilter)
    && (stateFilter === "all" || (stateFilter === "good" ? a.is_anomaly === false : a.is_anomaly === true)));
}

function renderAssets(): void {
  const grid = byId("asset-grid");
  const button = byId<HTMLButtonElement>("create-case");
  if (assets.length === 0) {
    byId("asset-filters").replaceChildren();
    byId("asset-summary").textContent = "";
    grid.replaceChildren(el("p", { className: "empty", text: "Görüntü listesi yok. Sunucu kapalı olabilir ya da demo görüntüleri kaydedilmemiş ('uv run adapt db seed')." }));
    button.disabled = true;
    return;
  }
  renderFilters();
  const shown = visibleAssets();
  const defects = new Set(shown.filter((a) => a.is_anomaly).map((a) => `${a.category}/${a.defect_type}`));
  byId("asset-summary").textContent = `${shown.length} görüntü gösteriliyor · ${shown.filter((a) => a.is_anomaly).length} kusurlu (${defects.size} farklı kusur türü) · ${shown.filter((a) => a.is_anomaly === false).length} sağlam`;
  if (shown.length === 0) {
    grid.replaceChildren(el("p", { className: "empty", text: "Bu filtreye uyan görüntü yok." }));
  } else grid.replaceChildren(...shown.map((asset) => {
    const label = describeAsset(asset);
    const option = el("button", { className: "asset-option", attrs: { type: "button", role: "radio", "aria-checked": String(asset.id === selectedAsset), "aria-label": label } },
      el("img", { attrs: { src: asset.image_url, alt: "", loading: "lazy" } }),
      el("span", { text: label }));
    option.addEventListener("click", () => {
      selectedAsset = asset.id;
      pendingKey = null;
      renderAssets();
    });
    return option;
  }));
  button.disabled = selectedAsset === null;
}

function setMessage(text: string, kind: "ok" | "error" | "" = ""): void {
  const message = byId("form-message");
  message.textContent = text;
  message.className = `form-message ${kind}`;
}

byId<HTMLFormElement>("new-case-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!selectedAsset) return;
  const title = byId<HTMLInputElement>("case-title");
  pendingKey ??= crypto.randomUUID();
  setMessage("Kaydediliyor…");
  try {
    const created = await api.createCase({ asset_id: selectedAsset, title: title.value.trim() || undefined, idempotency_key: pendingKey });
    pendingKey = null;
    title.value = "";
    setMessage(`Vaka açıldı ve ajanlara gönderildi: ${created.title}`, "ok");
    selectedCase = created.id;
    await refreshCases();
    await showCase(created.id);
  } catch (error) {
    // Anahtar korunur: kullanıcı tekrar denerse aynı vaka iki kez açılmaz.
    setMessage(error instanceof ApiError ? error.message : "Beklenmeyen hata", "error");
  }
});

// ---- vaka listesi ---------------------------------------------------------------------------

async function refreshCases(): Promise<void> {
  cases = await api.cases();
  void refreshCertification();
  const list = byId("case-list");
  if (cases.length === 0) {
    list.replaceChildren(el("li", { className: "empty", text: "Henüz vaka yok." }));
    return;
  }
  list.replaceChildren(...cases.map((item) => {
    const button = el("button", { attrs: { type: "button", "aria-current": String(item.id === selectedCase) } },
      el("img", { attrs: { src: item.asset.image_url, alt: "", loading: "lazy" } }),
      el("div", {},
        el("div", { className: "title", text: item.title }),
        el("div", { className: "meta", text: `${describeAsset(item.asset)} · ${formatTime(item.created_at)}` }),
        el("span", { className: `pill pill-${item.status}`, text: item.status_label }),
        ...(item.triage?.audit ? [el("span", { className: "pill pill-audit", text: "Rastgele denetim", attrs: { title: "Bu otomatik karar rastgele denetime seçildi: inceleyip onayla ya da reddet." } })] : [])));
    button.addEventListener("click", () => {
      selectedCase = item.id;
      void refreshCases();
      void showCase(item.id);
    });
    return el("li", {}, button);
  }));
}

// ---- garanti kartı (DEC-021 §B) -------------------------------------------------------------

const certPct = (x: number) => `%${(100 * x).toLocaleString("tr-TR", { maximumFractionDigits: 1 })}`;

function certificationCard(c: Certification): HTMLElement[] {
  const target = `Hedef: otomatik kararların hata oranı ${certPct(c.target.alpha)} altında, güven ${certPct(1 - c.target.delta)}.`;
  const share = Math.min(1, Math.log(Math.max(c.evidence, 1)) / Math.log(c.threshold));
  const head = c.certified
    ? el("p", { className: "cert-state cert-ok", text: "✓ Garanti verildi" })
    : el("p", { className: "cert-state", text: c.needed_clean_audits === null
      ? "Garanti henüz yok"
      : `Garanti için ${c.needed_clean_audits.toLocaleString("tr-TR")} hatasız denetim daha gerekli` });
  const meter = el("div", { className: "cert-meter", attrs: { role: "img", "aria-label": `Kanıt ${c.evidence.toFixed(2)} / ${c.threshold}` } },
    el("div", { className: "cert-fill", attrs: { style: `width:${(100 * share).toFixed(1)}%` } }));
  const facts = el("ul", { className: "cert-facts" },
    el("li", { text: `Laboratuvar: ${c.lab.n} otomatik karar, ${c.lab.errors} hata.` }),
    el("li", { text: `Kullanımda: ${c.production.n} denetim tamamlandı, ${c.production.errors} hata; ${c.production.pending} denetim bekliyor.` }),
    el("li", { text: `Kanıt E = ${c.evidence.toFixed(2)} (garanti eşiği ${c.threshold}).` }));
  const how = el("p", { className: "muted", text: `${target} Otomatik kararların ${certPct(c.target.audit_rate)} kadarı rastgele denetime seçilir; "Onayla" doğru, "Reddet" hata sayılır. Kanıta her an bakmak geçerliliği bozmaz.` });
  const warn = c.production.pending > 0
    ? [el("p", { className: "notice", text: "Bekleyen denetimlerin hepsini incele: yalnız kolay vakaları incelemek kanıtı yanıltır." })]
    : [];
  return [head, meter, facts, ...warn, how];
}

async function refreshCertification(): Promise<void> {
  const box = byId("certification");
  try {
    box.replaceChildren(...certificationCard(await api.certification()));
  } catch {
    box.replaceChildren(el("p", { className: "muted", text: "Garanti durumu şu an okunamıyor." }));
  }
}

// ---- vaka ayrıntısı -------------------------------------------------------------------------

function scoreSection(item: Case): HTMLElement {
  const analysis = item.analysis;
  if (!analysis) {
    const waiting = item.status === "failed"
      ? "Analiz tamamlanamadı. Ajan izinde nedeni görülebilir."
      : "Ajanlar henüz sonuç üretmedi. Ajanlar sekmesinden çalışmalarını canlı izleyebilirsin.";
    return el("p", { className: "notice", text: waiting });
  }
  const calibrated = !!analysis.threshold_source && analysis.threshold_source !== "normal_reference_max";
  const boundary = analysis.decision_threshold ?? analysis.normal_reference_max ?? 0;
  const label = calibrated ? "karar eşiği" : "normal referans aralığı";
  const genitive = calibrated ? "karar eşiğinin" : "normal referans aralığının";
  const scaleMax = Math.max(boundary * 2.5, analysis.score * 1.1, 1e-6);
  const pct = (v: number) => `${Math.min(100, (v / scaleMax) * 100).toFixed(1)}%`;
  const bar = el("div", { className: "score-bar", attrs: { role: "img", "aria-label": `Skor ${analysis.score}, ${label} ${boundary}` } },
    el("div", { className: "score-ref", attrs: { style: `left:${pct(boundary)}`, title: calibrated ? "Karar eşiği (geliştirme verisinde kalibre edildi)" : "Normal referans aralığının üst sınırı" } }),
    el("div", { className: "score-marker", attrs: { style: `left:${pct(analysis.score)}` } }));
  const ratio = analysis.ratio_to_reference ?? 0;
  const verdict = analysis.reference_position === "above"
    ? `Skor, ${genitive} ${ratio.toFixed(2)} katı: görüntüde normal örneklerden belirgin biçimde farklı bir bölge var. İnceleme önerilir.`
    : `Skor ${genitive} altında (oran ${ratio.toFixed(2)}): normal örneklerden belirgin bir fark görülmedi. Küçük kusurlar kaçabilir.`;
  return el("div", { className: "score" },
    el("h3", { text: "Anomali skoru" }),
    ...(calibrated ? [decisionBadge(item, analysis.predicted_defect === true)] : []),
    bar,
    el("p", { className: "score-text" }, el("strong", { text: `${analysis.score.toFixed(3)}` }),
      ` · ${label} ${boundary.toFixed(3)} (kesikli çizgi). ${verdict}`),
    ...(calibrated && analysis.model_metrics ? [metricsBox(item, analysis.model_metrics)] : []),
    el("ul", { className: "notes" }, ...analysis.notes.map((note) => el("li", { text: note }))));
}

function decisionBadge(item: Case, defect: boolean): HTMLElement {
  const truth = item.asset.is_anomaly;
  const correct = truth === null ? null : truth === defect;
  return el("div", { className: `decision ${defect ? "decision-defect" : "decision-ok"}` },
    el("strong", { text: `Model kararı: ${defect ? "KUSURLU" : "SAĞLAM"}` }),
    el("span", { text: truth === null ? "" : `Veri seti etiketi: ${truth ? "kusurlu" : "sağlam"} → ${correct ? "doğru karar ✓" : "yanlış karar ✕"}` }));
}

const pctText = (v: unknown) => (typeof v === "number" ? `%${(v * 100).toFixed(1).replace(".", ",")}` : "—");
const numText = (v: unknown) => (typeof v === "number" ? v.toFixed(3).replace(".", ",") : "—");

function metricsBox(item: Case, metrics: Record<string, any>): HTMLElement {
  const rows: [string, Record<string, any> | undefined][] = [
    ["Geliştirme doğrulaması (dev_confirm)", metrics.dev_confirm],
    ["Final test (bir kez)", metrics.final],
  ];
  const header = el("tr", {}, ...["Ölçüm", "AUROC", "Dengeli doğruluk", "Doğruluk", "Duyarlılık", "Özgüllük", "F1", "Görüntü"].map((t) => el("th", { text: t })));
  const body = rows.filter(([, m]) => m).map(([name, m]) => el("tr", {},
    el("td", { text: name }), el("td", { text: numText(m!.auroc) }), el("td", { text: pctText(m!.balanced_accuracy) }),
    el("td", { text: pctText(m!.accuracy) }), el("td", { text: pctText(m!.recall) }), el("td", { text: pctText(m!.specificity) }),
    el("td", { text: numText(m!.f1) }), el("td", { text: String(m!.n ?? "—") })));
  const notes: string[] = [];
  if (metrics.final_note) notes.push(metrics.final_note);
  if (!metrics.preregistered && !String(metrics.final_note ?? "").includes("ön kayıt")) notes.push("Bu ürünün eşiği ön kayıt dışıdır (işletim eşiği).");
  return el("div", { className: "metrics-box" },
    el("h4", { text: `Bu modelin ${categoryName(item.asset.category)} için ölçülmüş başarısı (aynı eşikle)` }),
    el("table", { className: "metrics" }, el("thead", {}, header), el("tbody", {}, ...body)),
    ...notes.map((n) => el("p", { className: "muted small", text: n })),
    el("p", { className: "muted small", text: "Dengeli doğruluk = (duyarlılık + özgüllük) / 2. Görüntülerin çoğu kusurlu olduğu için düz doğruluk tek başına yanıltıcıdır." }));
}

function qualitySection(item: Case): HTMLElement {
  const box = el("div", {}, el("h3", { text: "Veri Uzmanı: dosya ve kalite" }));
  if (!item.quality) {
    box.append(el("p", { className: "muted", text: "Henüz kontrol edilmedi." }));
    return box;
  }
  const flags = item.quality.flags.length
    ? item.quality.flags.map((f) => el("span", { className: "flag", text: FLAG_TEXT[f] ?? f }))
    : [el("span", { className: "flag ok", text: "uyarı yok" })];
  box.append(el("p", { className: "muted", text: item.quality.summary ?? "" }), el("div", { className: "flags" }, ...flags));
  const m = item.quality.measurements;
  if (m) {
    box.append(el("dl", { className: "kv" },
      el("dt", { text: "Keskinlik (Laplace varyansı)" }), el("dd", { text: String(m.laplacian_variance) }),
      el("dt", { text: "Ortalama parlaklık (0–255)" }), el("dd", { text: String(m.mean_brightness) }),
      el("dt", { text: "Kontrast (std)" }), el("dd", { text: String(m.contrast_std) }),
      el("dt", { text: "Kural sürümü" }), el("dd", { text: item.quality.rules_version ?? "-" })));
    const blur = item.quality.blur_check;
    if (blur) {
      box.append(el("p", { className: "muted small", text: blur.checked
        ? `Bulanıklık (ürün başına kalibre, PB-48): normalize keskinlik ${blur.normalized_sharpness} · eşik ${blur.threshold} → ${blur.normalized_sharpness < (blur.threshold ?? 0) ? "bulanık" : "keskin"}`
        : `Bulanıklık: ${blur.reason ?? "denetlenmedi"}` }));
    }
  }
  return box;
}

function routeSection(item: Case): HTMLElement {
  const box = el("div", { className: "route-box" }, el("h3", { text: "Yönlendirici: hangi uzmanlar neden çağrıldı?" }));
  if (!item.route) {
    box.append(el("p", { className: "muted", text: "Rota görsel bulgudan sonra belirlenir." }));
    return box;
  }
  const label = item.route.route.split("+").map((r) => ROUTE_TEXT[r] ?? r).join(" · ");
  box.append(el("p", {}, el("strong", { text: "Rota: " }), label));
  for (const reason of item.route.reasons) box.append(el("p", { className: "muted", text: reason }));
  if (item.route.not_called.length) {
    box.append(el("details", {}, el("summary", { text: `Çağrılmayan ${item.route.not_called.length} rol ve gerekçesi` }),
      el("ul", { className: "notes" }, ...item.route.not_called.map((n) =>
        el("li", {}, el("strong", { text: `${roleName(n.role_id)}: ` }), n.reason)))));
  }
  return box;
}

function judgeSection(item: Case): HTMLElement {
  const box = el("div", { className: "judge-box" }, el("h3", { text: "Hakem: bu vaka tamamlanma kriterlerini karşılıyor mu?" }));
  const judge = item.judge;
  if (!judge) {
    box.append(el("p", { className: "muted", text: "Hakem, rapor yazıldıktan sonra vakayı kaynak kayıtlardan bağımsız denetler." }));
    return box;
  }
  const ok = judge.checks.filter((c) => c.ok).length;
  box.append(el("p", { className: judge.passed ? "judge-pass" : "judge-fail" },
    el("strong", { text: judge.passed ? `DoD karşılandı (${ok}/${judge.checks.length})` : `DoD KARŞILANMADI (${ok}/${judge.checks.length})` }),
    judge.passed ? " · vaka insan onayına hazır" : " · vaka ek kanıt gerekli durumuna alındı"));
  box.append(el("ul", { className: "judge-checks" }, ...judge.checks.map((c) =>
    el("li", { className: c.ok ? "ok" : c.critical ? "bad" : "warn" },
      el("span", { className: "mark", text: c.ok ? "✓" : c.critical ? "✕" : "!" }),
      el("div", {}, el("div", { text: c.title }), el("div", { className: "muted small", text: c.detail }))))));
  box.append(el("p", { className: "muted small", text: "Hakem başka ajanların özetine güvenmez: mesaj imzalarını yeniden doğrular, dosya özetlerini yeniden hesaplar, olay akışındaki görev geçişlerini denetler (LLM yok, kurallar kodda)." }));
  return box;
}

function evidenceSection(item: Case): HTMLElement {
  const box = el("div", { className: "evidence-box" }, el("h3", { text: "Kanıt ve öneri: her iddianın dayanağı" }));
  if (!item.evidence) {
    box.append(el("p", { className: "muted", text: "Kanıt denetimi ajanlar işi bitirince burada görünür." }));
    return box;
  }
  box.append(el("p", { className: "muted", text: `${item.evidence.supported}/${item.evidence.total} iddia dayanaklı. Kaynaklar yalnız lisansı doğrulanmış açık yayın özetleridir (arXiv üst verisi, CC0). Dayanağı bulunamayan iddia "kanıt yok" diye gösterilir; kaynak uydurulmaz.` }));
  box.append(el("ul", { className: "claims" }, ...item.evidence.claims.map((claim) => {
    const li = el("li", { className: claim.supported ? "ok" : "missing" },
      el("span", { className: "mark", text: claim.supported ? "✓" : "✕" }),
      el("div", {}, el("div", { text: claim.text_tr }),
        el("div", { className: "muted", text: claim.kind === "measured" ? "Dayanak: bu vakada ölçülen araç sonucu" : claim.supported ? "Dayanak: kaynaklı pasaj" : "Kanıt yok: onaylı koleksiyonda bu iddiayı destekleyen pasaj bulunamadı" })));
    const first = claim.evidence?.[0];
    if (first) {
      li.append(el("blockquote", {}, `“${first.text}”`,
        el("cite", {}, el("a", { text: first.title, attrs: { href: first.url, target: "_blank", rel: "noopener" } }),
          ` · ${first.location} · ${first.license}`)));
    }
    return li;
  })));
  if (item.advice) {
    box.append(el("div", { className: `advice advice-${item.advice.priority}` },
      el("strong", { text: `Raporlayıcı: inceleme önceliği önerisi — öncelik: ${item.advice.priority}` }),
      el("p", { text: item.advice.advice }), el("p", { className: "muted", text: item.advice.limits })));
  }
  return box;
}

function triageBanner(item: Case): HTMLElement | null {
  const t = item.triage;
  if (!t) return null;
  const word = t.decision === "defect" ? "kusurlu" : "sağlam";
  if (t.route === "auto") {
    return el("div", { className: "triage triage-auto" },
      el("strong", { text: `✓ Otomatik karar: ${word}` }),
      el("p", { text: `${t.reasons.join(" ")} Bu yüzden vaka insan kuyruğuna girmedi. Kararı yanlış buluyorsan aşağıdan düzeltebilirsin.` }),
      ...(t.audit ? [el("p", { className: "cert-audit", text: "Bu karar rastgele denetime seçildi. İnceleyip \"Onayla\" ya da \"Reddet\" dersen sistemin hata garantisine kanıt olarak eklenir." })] : []));
  }
  return el("div", { className: "triage triage-human" },
    el("strong", { text: "İnsana yönlendirildi: kararı sen ver" }),
    el("ul", {}, ...t.reasons.map((r) => el("li", { text: r }))));
}

/** Açıklama ajanı (DEC-019 §3): kararı anlatır, değiştirmez. LLM yalnız açıkça açılırsa. */
function explanationBox(item: Case): HTMLElement | null {
  const ex = item.explanation;
  if (!ex) return null;
  const text = el("p", { text: ex.text.replaceAll("**", "") });
  const source = el("p", { className: "muted small", text: "Kaynak: şablon (LLM yok). Bu metin kararı değiştirmez." });
  const box = el("div", { className: "explanation", attrs: { "aria-live": "polite" } },
    el("strong", { text: "Açıklama" }), text, source);
  if (ex.llm_available) {
    const button = el("button", { className: "chip", text: "LLM ile açıkla", attrs: { type: "button" } });
    button.addEventListener("click", async () => {
      button.setAttribute("disabled", "true");
      try {
        const out = await api.explain(item.id);
        text.textContent = out.text.replaceAll("**", "");
        source.textContent = out.source === "llm"
          ? `Kaynak: LLM (${out.model ?? "?"}), yalnız sayılar gönderildi. Bu metin kararı değiştirmez.`
          : `Kaynak: şablon. ${out.note ?? ""}`;
      } finally {
        button.removeAttribute("disabled");
      }
    });
    box.append(button);
  }
  return box;
}

function verdictBanner(item: Case): HTMLElement | null {
  if (!item.verdict || item.verdict.status !== "insufficient_evidence") return null;
  return el("div", { className: "insufficient", attrs: { role: "alert" } },
    el("strong", { text: "⚠ Yetersiz kanıt: kesin karar üretilmedi." }),
    el("ul", {}, ...item.verdict.uncertainties.map((u) => el("li", { text: u }))),
    el("p", { text: item.verdict.request ?? "" }));
}

function reviewSection(item: Case): HTMLElement {
  const auto = item.status === "auto_decided";
  const box = el("div", { className: "review-box" }, el("h3", { text: auto ? "Otomatik karar verildi: istersen düzelt" : "İnsan Onay Masası: kararı sen ver" }));
  if (REVIEWABLE.has(item.status)) {
    const note = el("input", { attrs: { maxlength: "1000", placeholder: "Not (isteğe bağlı), ör. yakın çekim fotoğraf gerekli", "aria-label": "Karar notu" } });
    const message = el("p", { className: "form-message", attrs: { role: "status", "aria-live": "polite" } });
    const choices: ["approve" | "reject" | "needs_evidence", string, string][] = [
      ["approve", "✓ Onayla: model kararı doğru", "primary"],
      ["needs_evidence", "? Ek kanıt iste: emin değilim", "secondary"],
      ["reject", "✕ Reddet: model kararı yanlış", "secondary danger"]];
    const buttons = choices.map(([decision, text, cls]) => {
      const button = el("button", { className: cls, text, attrs: { type: "button" } });
      button.addEventListener("click", async () => {
        buttons.forEach((b) => { b.disabled = true; });
        message.textContent = "Kaydediliyor…"; // sunucu onayı gelmeden "kaydedildi" denmez
        try {
          await api.review(item.id, decision, (note as HTMLInputElement).value);
          await refreshCases();
          await showCase(item.id);
        } catch (error) {
          message.textContent = error instanceof ApiError ? error.message : "Kaydedilemedi.";
          buttons.forEach((b) => { b.disabled = false; });
        }
      });
      return button;
    });
    const flagged = item.analysis?.reference_position === "above";
    box.append(el("p", { className: "muted", text: "Görüntüdeki kusur durumunu değil, MODELİN KARARINI değerlendir: model \"sağlam\" dediyse ve görüntü gerçekten sağlamsa Onayla. Sistem senin kararın olmadan \"onaylandı\" demez; kararın notuyla ve zamanıyla kaydedilir." }),
      ...(flagged ? [el("p", { className: "muted small", text: "Model \"kusurlu\" dedi. Reddedersen (\"bu aslında sağlam\") görüntü Proje ekranındaki aday kuyruğuna girer; orada ayrıca onaylarsan modelin sağlam örneklerine eklenir ve eşik yeniden ayarlanır." })] : []),
      note, el("div", { className: "review-buttons" }, ...buttons), message);
  } else if (!item.reviews.length) {
    box.append(el("p", { className: "muted", text: "Ajanlar işini bitirince karar burada verilir." }));
  }
  if (item.reviews.length) {
    box.append(el("ol", { className: "trail" }, ...item.reviews.map((r) => el("li", {},
      el("span", { className: r.decision === "approve" ? "icon-completed" : r.decision === "reject" ? "icon-failed" : "icon-waiting" }),
      el("div", {}, el("div", { className: "who", text: `${r.decision_label} · ${r.reviewer}` }),
        el("div", { className: "muted", text: r.note ?? "Not yok" })),
      el("span", { className: "ms", text: formatTime(r.created_at) })))));
  }
  return box;
}

function trailSection(item: Case): HTMLElement {
  const box = el("div", {}, el("h3", { text: "Ajan izi (kim, ne yaptı, ne kadar sürdü)" }));
  if (item.trail.length === 0) {
    box.append(el("p", { className: "muted", text: "Henüz adım yok." }));
    return box;
  }
  box.append(el("ol", { className: "trail" }, ...item.trail.map((step) => el("li", {},
    el("span", { className: `icon-${step.status}`, attrs: { "aria-label": step.status } }),
    el("div", {}, el("div", { className: "who", text: `${roleName(step.role_id)} · ${STEP_TEXT[step.step] ?? step.step}` }),
      el("div", { className: "muted", text: step.summary })),
    el("span", { className: "ms", text: step.duration_ms === null ? "" : `${step.duration_ms} ms` })))));
  return box;
}

const num = (v: number | null | undefined) => (v === null || v === undefined ? "—" : v.toFixed(3).replace(".", ","));

async function qualitySummary(category: string | null): Promise<HTMLElement> {
  const box = el("div", { className: "model-quality" }, el("h3", { text: "Bu modelin ölçülmüş başarısı" }));
  if (!category) return box;
  try {
    const quality = await api.modelQuality(category);
    const mob = quality.models.mobilenet;
    const cla = quality.models.classic;
    if (!mob) throw new Error("yok");
    box.append(
      el("p", {}, `${category} kategorisinde, modelin hiç görmediği ${mob.image.n} geliştirme görüntüsünde (${mob.image.n_anomalous} kusurlu, ${mob.image.n_normal} normal): `,
        el("strong", { text: `AUROC ${num(mob.image.auroc)}` }),
        ` (%95 güven aralığı ${num(mob.image.auroc_ci95.low)}–${num(mob.image.auroc_ci95.high)}), piksel düzeyinde ${num(mob.pixel.pixel_auroc)}.`),
      el("p", { className: "muted", text: cla
        ? `Karşılaştırma: derin öğrenme kullanmayan klasik model aynı görüntülerde AUROC ${num(cla.image.auroc)}.`
        : "" }),
      el("p", { className: "muted", text: "AUROC: rastgele bir kusurlu görüntünün skorunun rastgele bir normal görüntününkinden yüksek olma olasılığı (1 = kusursuz, 0,5 = yazı tura). Bu bir geliştirme ölçümüdür; tezin final sonucu değildir." }));
  } catch {
    box.append(el("p", { className: "muted", text: "Bu kategori için henüz ölçüm yok." }));
  }
  return box;
}

function consistencySection(item: Case): HTMLElement | null {
  const result = item.consistency;
  if (!result && item.status !== "needs_evidence") return null;
  const box = el("div", { className: "consistency-box panel panel-wide" },
    el("h3", { text: "Ek kanıt: dönüşüm altında tutarlılık" }),
    el("p", { className: "muted", text: "Dürüst not: MVTec AD'de her ürünün tek bir fotoğrafı var; aynı nesnenin başka açıdan çekilmiş hâli yok. Aşağıdaki kopyalar başka açı DEĞİL, aynı fotoğrafın döndürülmüş, aynalanmış ve hafifçe yakınlaştırılmış hâlleri. Soru şu: model kararı bu küçük değişikliklerde de aynı kalıyor mu?" }));
  if (!result) {
    box.append(el("p", { className: "muted", text: "Ek kanıt hazırlanıyor: Isı Haritası Uzmanı görüntünün kopyalarını skorluyor (birkaç saniye)." }));
    return box;
  }
  if (result.status !== "completed") {
    box.append(el("p", { className: "judge-fail", text: result.summary }));
    return box;
  }
  const consistent = !!result.consistent;
  const mean = result.mean ?? 0;
  const threshold = result.threshold ?? 0;
  box.append(
    el("p", { className: consistent ? "judge-pass" : "judge-fail" }, el("strong", { text: result.verdict_text ?? result.summary })),
    el("p", {}, `${result.n_views} kopya · ortalama skor ${num(mean)} (karar eşiği ${num(threshold)}) · yayılım (standart sapma) ${num(result.std)} · `,
      el("strong", { text: `${result.defect_votes}/${result.n_views} kopya "kusurlu" diyor` })),
    el("p", { className: "muted small", text: result.orientation_note ?? "" }),
    el("div", { className: "consistency-grid" }, ...result.views.map((view) => el("figure", { className: view.defect ? "is-defect" : "is-normal" },
      el("img", { attrs: { src: view.image_url, alt: `${view.label}: ısı haritası`, loading: "lazy" } }),
      el("figcaption", {}, el("strong", { text: view.label }),
        ` · skor ${num(view.score)} (eşiğin ${num(view.ratio)} katı) · ${view.defect ? "kusurlu" : "sağlam"}`)))),
    el("p", { className: "muted small", text: "Tutarlı olmak kararın doğru olduğunu kanıtlamaz; yalnız küçük dönüşümlere dayanıklı olduğunu gösterir. Tutarsızsa skor eşiğe yakındır: gerçek yeni bir fotoğraf ya da senin kararın gerekir. Son karar yine sende." }));
  return box;
}

async function showCase(caseId: string): Promise<void> {
  const [item, metrics] = await Promise.all([api.caseDetail(caseId), loadMetrics()]);
  // v3'te (kalibre eşik) ölçülmüş başarı skor bölümünde gösterilir; eski v1 kutusu gizlenir.
  const calibrated = !!item.analysis?.model_metrics;
  const quality = calibrated ? el("span") : await qualitySummary(item.asset.category);
  const box = byId("case-detail");
  const original = el("figure", {}, el("img", { attrs: { src: item.asset.image_url, alt: `Orijinal görüntü: ${describeAsset(item.asset)}` } }),
    el("figcaption", { text: `Orijinal · ${item.asset.width}×${item.asset.height} · ${describeAsset(item.asset)} (veri seti etiketi, demo bilgisi)` }));
  const heat = item.analysis?.overlay_url
    ? el("figure", {}, el("img", { attrs: { src: item.analysis.overlay_url, alt: "Isı haritası: kırmızı bölgeler normalden en farklı yerler" } }),
      el("figcaption", { text: "Isı haritası: mavi = normale benzer, kırmızı = normalden en farklı bölge" }))
    : el("div", { className: "placeholder", text: "Isı haritası ajanlar işi bitirince burada görünecek." });
  const actions = el("div", { className: "detail-actions" },
    el("a", { className: "secondary", text: "Ajanlar'da bu vakanın kaydını izle", attrs: { href: `/ajanlar/#kayit=${encodeURIComponent(item.id)}` } }));
  if (RERUNNABLE.has(item.status)) {
    const rerun = el("button", { className: "primary", text: "Analizi yeniden çalıştır", attrs: { type: "button" } });
    rerun.addEventListener("click", async () => {
      await api.analyze(item.id);
      await refreshCases();
      await showCase(item.id);
    });
    actions.append(rerun);
  }
  // Pano düzeni: üstte görüntüler + karar paneli (skor, insan kararı), altta ölçüm tablosu ve
  // iki sütunlu kanıt / hakem / rota / kalite kartları, en altta ajan izi.
  const score = scoreSection(item);
  const wide = [...score.querySelectorAll<HTMLElement>(".metrics-box, .notes")];
  wide.forEach((node) => node.remove());
  const cm = item.analysis && item.asset.category ? confusionFor(item.asset.category, metrics) : null;
  if (cm) wide.push(cm);
  const quality2 = qualitySection(item);
  quality2.classList.add("panel");
  const trail = trailSection(item);
  trail.classList.add("panel", "panel-wide");
  box.replaceChildren(
    el("div", { className: "detail-head" },
      el("div", {}, el("h2", { text: item.title, attrs: { id: "detail-title" } }),
        el("p", { className: "muted", text: `Vaka ${item.id} · ${formatTime(item.created_at)} · ` }, el("span", { className: `pill pill-${item.status}`, text: item.status_label }))),
      actions),
    el("div", { className: "case-hero" },
      el("div", { className: "images" }, original, heat),
      el("div", { className: "case-side" },
        ...[triageBanner(item), verdictBanner(item), explanationBox(item)].filter((x): x is HTMLElement => x !== null),
        score,
        reviewSection(item))),
    ...[consistencySection(item)].filter((x): x is HTMLElement => x !== null),
    ...wide,
    el("div", { className: "case-grid" },
      evidenceSection(item),
      judgeSection(item),
      routeSection(item),
      quality2,
      quality,
      trail),
    el("p", { className: "muted small model-line", text: item.analysis ? `Model: ${item.analysis.model_version}` : "" }));
}

// ---- canlı güncelleme -----------------------------------------------------------------------

function onEvents(events: OfficeEvent[]): void {
  const touchesSelected = events.some((e) => e.trace_id === selectedCase);
  window.clearTimeout(refreshTimer);
  refreshTimer = window.setTimeout(() => {
    void refreshCases();
    if (touchesSelected && selectedCase) void showCase(selectedCase);
  }, 300);
}

async function start(): Promise<void> {
  setConnectionBadge(null);
  decorateHeadings({ "new-case-title": "plus", "cases-title": "list" });
  try {
    [layout, assets] = await Promise.all([api.layout(), api.assets()]);
    await refreshCases();
    setConnectionBadge(true);
  } catch {
    setConnectionBadge(false);
  }
  // Bağlantıdan filtre: #urun=zipper&durum=kusurlu (sunumda doğrudan açmak için).
  const params = new URLSearchParams(window.location.hash.slice(1));
  const product = params.get("urun");
  if (product && assets.some((a) => a.category === product)) categoryFilter = product;
  const condition = params.get("durum");
  if (condition === "saglam") stateFilter = "good";
  else if (condition === "kusurlu") stateFilter = "defect";
  renderAssets();
  const wanted = params.get("vaka") ?? cases[0]?.id ?? null;
  if (wanted) {
    selectedCase = wanted;
    await refreshCases().catch(() => undefined);
    await showCase(wanted).catch(() => undefined);
  }
  const state = await api.officeState().catch(() => null);
  new LiveFeed(state?.last_seq ?? 0, {
    onEvents,
    onConnection: (connected, transport) => setConnectionBadge(connected, connected ? (transport === "ws" ? "anlık akış · WebSocket" : transport === "sse" ? "anlık akış · SSE" : "yoklama") : ""),
  }).start();
  watchOfficeState(() => undefined);
}

void start();
