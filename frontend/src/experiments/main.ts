// Deneyler sekmesi: çalışma oturumu, kampanya başlatma, veri sağlığı ve kampanya sonuçları.
//
// Sayfa birkaç saniyede bir sunucuyu yoklar (oturum süresi, kampanya ilerlemesi). Kampanyayı
// çalıştıran tarayıcı değil ajan sürecidir (worker); sayfa yalnız sıraya alır ve izler.

import "../shared/shell.css";
import "./style.css";
import "@fontsource/poppins/400.css";
import "@fontsource/poppins/500.css";
import "@fontsource/poppins/600.css";
import "../shared/theme.css";

import { ApiError, api } from "../shared/api";
import { byId, el, formatTime } from "../shared/dom";
import { decorateHeadings, icon } from "../shared/icons";
import type { IconName } from "../shared/icons";
import { setConnectionBadge, watchOfficeState } from "../shared/shell";
import type {
  Campaign, CampaignCandidate, ExperimentCatalog, HealthReport, MatrixResponse, WorkSession,
} from "../shared/types";
import { decisionPanel, renderMatrix } from "./console";
import { bestSoFar, yDomain } from "./curve";

const POLL_MS = 3000;
const HEALTH_POLL_MS = 30000;

const STATUS_TR: Record<string, string> = {
  active: "Açık", paused: "Duraklatıldı", closed: "Kapalı", queued: "Sırada", running: "Çalışıyor",
  completed: "Tamamlandı", failed: "Hata",
};
const DECISION: Record<string, { text: string; icon: string; color: string }> = {
  accepted: { text: "Kabul", icon: "✓", color: "#2b8a3e" },
  rejected: { text: "Ret", icon: "✕", color: "#e8590c" },
  failed: { text: "Hata", icon: "!", color: "#c92a2a" },
  skipped: { text: "Atlandı", icon: "–", color: "#868e96" },
};
const ISSUE_TR: Record<string, string> = {
  decode_error: "Açılamayan dosya", unexpected_size: "Beklenmeyen boyut",
  too_dark: "Çok karanlık", too_bright: "Çok parlak", blurry: "Bulanık", low_contrast: "Düşük kontrast",
  near_duplicate: "Yakın tekrar", split_conflict: "Bölümler arası çakışma",
};
const STEP_TR: Record<string, string> = {
  c_intake: "Kampanya Yöneticisi kampanyayı kabul etti",
  c_quality: "Koşul Tasarımcısı kalite sinyalini ölçtürdü",
  c_lineage: "Lineage Kayıtçısı veri sürümünü kaydetti",
  c_failure: "Hata Analisti başlangıç modelini ölçtü",
  c_plan: "Seçici Uzmanı aday havuzunu / sırasını hazırladı",
  c_finalize: "Raporlayıcı sonucu topladı",
};

let catalog: ExperimentCatalog | null = null;
let session: WorkSession | null = null;
let campaigns: Campaign[] = [];
let selectedId: string | null = new URLSearchParams(location.search).get("kampanya");
let detail: Campaign | null = null;

const fmt = (v: number | null | undefined, digits = 3) => (v === null || v === undefined ? "—" : v.toFixed(digits));
const signed = (v: number | null | undefined) => (v === null || v === undefined ? "—" : `${v >= 0 ? "+" : ""}${v.toFixed(3)}`);
const minutes = (s: number) => `${Math.floor(s / 60)} dk ${String(Math.floor(s % 60)).padStart(2, "0")} sn`;
const conditionLabel = (id: string) => catalog?.conditions.find((c) => c.id === id)?.label_tr ?? id;

function message(id: string, text: string, kind: "ok" | "error" | "" = ""): void {
  const node = byId(id);
  node.textContent = text;
  node.className = `form-message ${kind}`;
}

function errorText(error: unknown): string {
  return error instanceof ApiError ? error.message : "Beklenmeyen hata.";
}

// ── Oturum ─────────────────────────────────────────────────────────────────────────

function renderSession(): void {
  const body = byId("session-body");
  const pill = byId("session-pill");
  body.replaceChildren();
  const open = session && session.status !== "closed";
  (byId<HTMLButtonElement>("session-start")).disabled = Boolean(open);
  (byId<HTMLButtonElement>("session-pause")).disabled = session?.status !== "active";
  (byId<HTMLButtonElement>("session-resume")).disabled = session?.status !== "paused";
  (byId<HTMLButtonElement>("session-close")).disabled = !open;
  if (!session) {
    pill.className = "pill";
    pill.textContent = "Yok";
    body.append(el("p", { className: "notice", text: "Açık oturum yok. Deney başlatmak için önce oturum açın." }));
    return;
  }
  pill.className = `pill pill-s-${session.status}`;
  pill.textContent = STATUS_TR[session.status] ?? session.status;
  const limit = session.limit_seconds;
  const used = Math.min(100, (session.elapsed_seconds / limit) * 100);
  const cutoff = (session.new_work_cutoff_seconds / limit) * 100;
  const bar = el("div", { className: "session-bar", attrs: { role: "img",
    "aria-label": `Geçen süre ${minutes(session.elapsed_seconds)} / 60 dakika` } },
  el("div", { className: "session-used", attrs: { style: `width:${used}%` } }),
  el("div", { className: "session-cutoff", attrs: { style: `left:${cutoff}%`, title: "55. dakika: yeni iş başlamaz" } }));
  const scale = el("div", { className: "session-scale" }, el("span", { text: "0" }),
    el("span", { text: "55 dk · yeni iş durur", attrs: { style: `left:${cutoff}%` } }), el("span", { text: "60 dk" }));
  const kv = el("dl", { className: "kv" },
    el("dt", { text: "Oturum" }), el("dd", { text: session.session_id }),
    el("dt", { text: "Başlangıç" }), el("dd", { text: formatTime(session.started_at) }),
    el("dt", { text: "Geçen (duraklama hariç)" }), el("dd", { text: minutes(session.elapsed_seconds) }),
    el("dt", { text: "Kalan" }), el("dd", { text: minutes(session.remaining_seconds) }),
    el("dt", { text: "Yeni deney" }), el("dd", { text: session.can_start_new_work ? "Başlatılabilir"
      : session.status === "active" ? "Başlatılamaz (55. dakika geçti)" : "Başlatılamaz (oturum açık değil)" }));
  if (session.note) kv.append(el("dt", { text: "Not" }), el("dd", { text: session.note }));
  body.append(bar, scale, kv);
}

async function sessionAction(run: () => Promise<{ session: WorkSession }>, done: string): Promise<void> {
  try {
    session = (await run()).session;
    message("session-message", done, "ok");
  } catch (error) {
    message("session-message", errorText(error), "error");
  }
  renderSession();
  renderForm();
}

// ── Kampanya formu ─────────────────────────────────────────────────────────────────

function fillSelect(id: string, options: { value: string; label: string }[], selected?: string): void {
  const select = byId<HTMLSelectElement>(id);
  select.replaceChildren(...options.map((o) => el("option", { text: o.label, attrs: { value: o.value } })));
  if (selected) select.value = selected;
}

function renderForm(): void {
  const button = byId<HTMLButtonElement>("campaign-submit");
  button.disabled = !catalog || !session?.can_start_new_work;
  button.title = session?.can_start_new_work ? "" : "Önce oturum açın (55. dakikadan önce).";
}

async function submitCampaign(event: Event): Promise<void> {
  event.preventDefault();
  const body = {
    policy: byId<HTMLSelectElement>("f-policy").value,
    condition: byId<HTMLSelectElement>("f-condition").value,
    category: byId<HTMLSelectElement>("f-category").value,
    seed: Number(byId<HTMLInputElement>("f-seed").value || 0),
  };
  try {
    const { campaign } = await api.createCampaign(body);
    message("campaign-message", `Sıraya alındı: ${campaign.id}. Ajanları "Ajanlar" sekmesinde canlı izleyebilirsiniz.`, "ok");
    selectedId = campaign.id;
    await refresh();
  } catch (error) {
    message("campaign-message", errorText(error), "error");
  }
}

// ── Veri sağlığı ───────────────────────────────────────────────────────────────────

function renderHealth(reports: HealthReport[]): void {
  const list = byId("health-list");
  list.replaceChildren(...reports.map((r) => {
    if (!r.run_id || !r.summary) {
      return el("article", { className: "health-item" }, el("h3", { text: r.category }),
        el("p", { className: "notice", text: "Tarama yok. Komut: uv run adapt data health" }));
    }
    const s = r.summary;
    const allowed = s.experiments_allowed !== false;
    const head = el("h3", {}, r.category, el("span", {
      className: `flag ${allowed ? "ok" : "bad"}`,
      text: allowed ? "✓ Deney açılabilir" : "✕ Engelleyici sorun var" }));
    const counts = Object.entries(r.issue_counts ?? {});
    const flags = el("div", { className: "flags" }, ...(counts.length
      ? counts.map(([t, n]) => el("span", { className: "flag", text: `${ISSUE_TR[t] ?? t}: ${n}` }))
      : [el("span", { className: "flag ok", text: "Sorun bulunmadı" })]));
    const part = s.per_partition ?? {};
    const kv = el("dl", { className: "kv" },
      el("dt", { text: "Taranan görüntü" }), el("dd", { text: `${s.images_checked ?? "—"} (eğitim ${part.train ?? 0}, dev ${part.dev_search ?? 0}+${part.dev_confirm ?? 0})` }),
      el("dt", { text: "Karantina" }), el("dd", { text: String(r.quarantined ?? 0) }),
      el("dt", { text: "Bölümler arası çakışma" }), el("dd", { text: String(r.issue_counts?.split_conflict ?? 0) }),
      el("dt", { text: "Taranma zamanı" }), el("dd", { text: r.created_at ? formatTime(r.created_at) : "—" }));
    const item = el("article", { className: "health-item" }, head, flags, kv);
    const near = s.near_duplicate;
    if (near && near.reliable === false) {
      const ratio = Math.round((near.images_with_partner_ratio ?? 0) * 100);
      item.append(el("p", { className: "notice", text:
        `Yakın tekrar ölçüsü bu kategoride güvenilir değil: görüntülerin %${ratio}'i birbirine çok benziyor ` +
        "(ürünler neredeyse aynı çekilmiş). Bu yüzden yakın tekrar kaydı yazılmadı; deneyi engellemez." }));
    }
    const serious = (r.issues ?? []).filter((i) => i.severity !== "info").slice(0, 6);
    if (serious.length) {
      item.append(el("ul", { className: "issue-list" }, ...serious.map((i) => el("li", {},
        el("span", { className: `sev sev-${i.severity}`, text: i.severity === "blocking" ? "engelleyici" : "uyarı" }),
        `${ISSUE_TR[i.issue_type] ?? i.issue_type} · ${i.image_path}`))));
    }
    return item;
  }));
}

// ── Kampanya listesi ───────────────────────────────────────────────────────────────

let campaignFilter = "all";

function renderCampaigns(): void {
  const table = byId<HTMLTableElement>("campaign-table");
  const shown = campaigns.filter((c) => campaignFilter === "all"
    || (campaignFilter === "matrix" ? Boolean(c.protocol_id) : !c.protocol_id));
  if (!campaigns.length) {
    table.replaceChildren(el("caption", { className: "muted", text: "Henüz kampanya yok." }));
    return;
  }
  const head = el("thead", {}, el("tr", {}, ...["Kampanya", "Seçici", "Koşul", "Seed", "Durum", "Başlangıç", "En iyi", "Kabul"]
    .map((h, i) => el("th", { text: h, className: i >= 5 || i === 3 ? "num" : "", attrs: { scope: "col" } }))));
  const rows = shown.map((c) => {
    const row = el("tr", { attrs: { tabindex: "0", "aria-selected": String(c.id === selectedId) } },
      el("td", { text: c.id }), el("td", { text: c.policy_label }),
      el("td", { text: conditionLabel(c.condition) }),
      el("td", { className: "num", text: String(c.seed) }),
      el("td", {}, el("span", { className: `pill pill-c-${c.status}`, text: STATUS_TR[c.status] ?? c.status })),
      el("td", { className: "num", text: fmt(c.baseline_auroc) }),
      el("td", { className: "num", text: fmt(c.incumbent_auroc ?? c.baseline_auroc) }),
      el("td", { className: "num", text: `${c.accepted}/${c.candidate_count}` }));
    const choose = () => { selectedId = c.id; history.replaceState(null, "", `?kampanya=${c.id}`); void refresh(); };
    row.addEventListener("click", choose);
    row.addEventListener("keydown", (e) => { if (e.key === "Enter") choose(); });
    return row;
  });
  table.replaceChildren(head, el("tbody", {}, ...rows));
}

// ── Kampanya ayrıntısı ─────────────────────────────────────────────────────────────

const SVG = "http://www.w3.org/2000/svg";
function svg<K extends keyof SVGElementTagNameMap>(tag: K, attrs: Record<string, string | number>, text?: string) {
  const node = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
  if (text !== undefined) node.textContent = text;
  return node;
}

function curveChart(c: Campaign): Element {
  const candidates = c.candidates ?? [];
  if (c.baseline_auroc === null || !candidates.length) {
    return el("p", { className: "muted", text: "Eğri, ilk aday değerlendirilince çizilir." });
  }
  const nominal = candidates.every((k) => typeof k.nominal_seconds === "number");
  const points = bestSoFar(c.baseline_auroc, candidates, nominal);
  const [lo, hi] = yDomain(points);
  const W = 640, H = 260, L = 52, R = 16, T = 14, B = 40;
  const maxX = Math.max(...points.map((p) => p.x), 1) * 1.05;
  const x = (v: number) => L + (v / maxX) * (W - L - R);
  const y = (v: number) => T + (1 - (v - lo) / (hi - lo)) * (H - T - B);
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, class: "curve", role: "img",
    "aria-label": `En iyi AUROC ${fmt(c.baseline_auroc)} başlangıçtan ${fmt(points.at(-1)?.best)} değerine` });
  const steps = (hi - lo) / 0.02 > 8 ? 0.05 : 0.02;
  for (let v = Math.ceil(lo / steps) * steps; v <= hi + 1e-9; v += steps) {
    root.append(svg("line", { x1: L, x2: W - R, y1: y(v), y2: y(v), class: "grid" }),
      svg("text", { x: L - 8, y: y(v) + 4, class: "tick", "text-anchor": "end" }, v.toFixed(2)));
  }
  const xStep = maxX > 120 ? 30 : maxX > 40 ? 10 : 5;
  for (let v = 0; v <= maxX; v += xStep) {
    root.append(svg("text", { x: x(v), y: H - B + 16, class: "tick", "text-anchor": "middle" }, `${v}`));
  }
  root.append(svg("text", { x: (L + W - R) / 2, y: H - 6, class: "axis-title", "text-anchor": "middle" },
    nominal ? "Harcanan nominal maliyet (saniye, birikimli; önbellekten bağımsız)" : "Harcanan deney süresi (saniye, birikimli)"));
  root.append(svg("text", { x: 14, y: T + (H - T - B) / 2, class: "axis-title", "text-anchor": "middle",
    transform: `rotate(-90 14 ${T + (H - T - B) / 2})` }, "AUROC"));
  root.append(svg("line", { x1: L, x2: W - R, y1: y(c.baseline_auroc), y2: y(c.baseline_auroc), class: "baseline" }),
    svg("text", { x: W - R, y: y(c.baseline_auroc) - 5, class: "tick", "text-anchor": "end" },
      `başlangıç ${fmt(c.baseline_auroc)}`));
  let d = `M${x(0)},${y(points[0].best)}`;
  for (const p of points.slice(1)) d += ` H${x(p.x)} V${y(p.best)}`;
  root.append(svg("path", { d, class: "best-line" }));
  for (const p of points.slice(1)) {
    const cand = p.candidate as CampaignCandidate;
    if (cand.auroc === null) continue;
    const look = DECISION[cand.decision] ?? DECISION.skipped;
    const g = svg("g", { class: "pt" });
    g.append(svg("title", {}, `Aday ${cand.step_index + 1}: ${cand.label}\nAUROC ${fmt(cand.auroc)} (${signed(cand.delta)}) · ${look.text}\n${cand.wall_seconds?.toFixed(1)} sn`));
    g.append(svg("circle", { cx: x(p.x), cy: y(cand.auroc), r: 14, fill: "transparent" }),
      svg("circle", { cx: x(p.x), cy: y(cand.auroc), r: 6, fill: look.color, class: "mark" }),
      svg("text", { x: x(p.x), y: y(cand.auroc) - 11, class: "pt-label", "text-anchor": "middle" }, `${cand.step_index + 1}`));
    root.append(g);
  }
  const legend = el("div", { className: "chart-legend" },
    el("span", {}, el("i", { className: "swatch line" }), "En iyi (kabul edilen) model"),
    el("span", {}, el("i", { className: "swatch dash" }), "Başlangıç"),
    ...["accepted", "rejected", "failed"].map((k) => el("span", {},
      el("i", { className: "swatch dot", attrs: { style: `background:${DECISION[k].color}` } }), `${DECISION[k].icon} ${DECISION[k].text}`)));
  const wrap = el("figure", { className: "chart" });
  wrap.append(root, legend, el("figcaption", { className: "muted",
    text: "Noktalar adayların puanı (numara = deneme sırası); basamaklı çizgi yalnız kabul kapısından geçen adaylarla yükselir." }));
  return wrap;
}

function candidateTable(c: Campaign): Element {
  const rows = (c.candidates ?? []).map((k) => {
    const look = DECISION[k.decision] ?? DECISION.skipped;
    return el("tr", {},
      el("td", { className: "num", text: String(k.step_index + 1) }),
      el("td", { text: k.label }),
      el("td", { text: k.family === "data" ? "veri" : "model" }),
      el("td", { className: "num", text: fmt(k.auroc) }),
      el("td", { className: "num", text: signed(k.delta) }),
      el("td", { className: "num", text: fmt(k.clean_auroc) }),
      el("td", { className: "num", text: k.wall_seconds === null ? "—" : `${k.wall_seconds.toFixed(1)} sn` }),
      el("td", {}, el("span", { className: `decision d-${k.decision}`, text: `${look.icon} ${look.text}` })),
      el("td", { className: "reason", text: k.reason }));
  });
  const table = el("table", { className: "data-table" },
    el("thead", {}, el("tr", {}, ...["#", "Eylem", "Tür", "AUROC", "Kazanım", "Temiz AUROC", "Süre", "Karar", "Gerekçe"]
      .map((h, i) => el("th", { text: h, className: [0, 3, 4, 5, 6].includes(i) ? "num" : "", attrs: { scope: "col" } })))),
    el("tbody", {}, ...rows));
  return el("div", { className: "table-wrap" }, rows.length ? table : el("p", { className: "muted", text: "Henüz aday yok." }));
}

function renderDetail(): void {
  const box = byId("campaign-detail");
  if (!detail) {
    box.replaceChildren(el("p", { className: "muted", text: "Listeden bir kampanya seçin." }));
    return;
  }
  const c = detail;
  const gain = c.incumbent_auroc !== null && c.baseline_auroc !== null ? c.incumbent_auroc - c.baseline_auroc : null;
  const summary = el("div", { className: "stat-row" },
    el("div", { className: "stat" }, el("span", { text: "Başlangıç AUROC" }), el("strong", { text: fmt(c.baseline_auroc) })),
    el("div", { className: "stat" }, el("span", { text: "En iyi AUROC" }), el("strong", { text: fmt(c.incumbent_auroc ?? c.baseline_auroc) })),
    el("div", { className: "stat" }, el("span", { text: "Kazanım" }), el("strong", { text: signed(gain) })),
    el("div", { className: "stat" }, el("span", { text: c.spent.nominal_seconds !== undefined ? "Nominal maliyet" : "Harcanan süre" }),
      el("strong", { text: c.spent.nominal_seconds !== undefined ? `${c.spent.nominal_seconds.toFixed(1)} sn` : `${(c.spent.wall_seconds ?? 0).toFixed(0)} sn` })));
  const meta = el("p", { className: "muted", text:
    `${c.policy_label} · ${conditionLabel(c.condition)} · ${c.category} · seed ${c.seed} · ${STATUS_TR[c.status] ?? c.status}` +
    (c.stop_reason ? ` · Durma nedeni: ${c.stop_reason}` : "") });
  const chain = el("ol", { className: "trail" }, ...(c.steps ?? []).map((s) => el("li", {},
    el("span", { className: `icon-${s.status}` }),
    el("div", {}, el("div", { className: "who", text: STEP_TR[s.step] ?? s.step }),
      el("div", { text: String((s.output as { summary?: string }).summary ?? "") })),
    el("span", { className: "ms", text: s.duration_ms ? `${(s.duration_ms / 1000).toFixed(1)} sn` : "" }))));
  const adaptive = c.policy.startsWith("dbade");
  const plan = el("p", { className: "muted", text: c.plan?.length
    ? (adaptive ? `Aday havuzu (sıra her adımda skorla belirlenir): ${c.plan.map((p) => p.label).join(" · ")}`
      : `Seçicinin aday sırası: ${c.plan.map((p, i) => `${i + 1}. ${p.label}`).join(" · ")}`)
    : "Aday sırası henüz hazır değil." });
  box.replaceChildren(
    el("div", { className: "detail-head" }, el("h3", { text: c.id }),
      el("a", { className: "secondary", text: "Ajanları izle →", attrs: { href: "/ajanlar/" } })),
    ...(c.protocol_id ? [el("p", { className: "flag ok", text: `Ön kayıtlı matrisin parçası: ${c.protocol_id}` })] : []),
    meta, summary,
    el("h3", { className: "section-title", text: "Kalite–maliyet eğrisi" }), curveChart(c),
    el("h3", { className: "section-title", text: "Karar gerekçesi: neden bu aday, neden diğerleri değil?" }), decisionPanel(c),
    el("h3", { className: "section-title", text: "Denenen adaylar" }), plan, candidateTable(c),
    el("h3", { className: "section-title", text: "Ajan zinciri" }), chain);
}

// ── Yoklama ────────────────────────────────────────────────────────────────────────

async function refresh(): Promise<void> {
  try {
    const [s, list] = await Promise.all([api.currentSession(), api.campaigns()]);
    session = s.session;
    campaigns = list.campaigns;
    if (!selectedId && campaigns.length) selectedId = campaigns[0].id;
    detail = selectedId ? (await api.campaign(selectedId)).campaign : null;
    setConnectionBadge(true);
  } catch (error) {
    setConnectionBadge(false);
    if (error instanceof ApiError && error.status === 404) { selectedId = null; detail = null; }
  }
  renderSession();
  renderForm();
  renderCampaigns();
  renderDetail();
}

const tr1 = (v: number) => v.toFixed(1).replace(".", ",");

function kpi(name: IconName, tone: string, value: string, label: string): HTMLElement {
  return el("div", { className: "kpi" }, icon(name, `icon-chip${tone ? ` tone-${tone}` : ""}`),
    el("strong", { text: value }), el("span", { className: "kpi-label", text: label }));
}

/** Üst bant: matrisin ilerlemesi, ana sonucu ve harcama karşılaştırması (sunucunun analizinden). */
function renderExpKpis(data: MatrixResponse | null): void {
  const box = byId("exp-kpis");
  const p = data?.protocol;
  if (!data || !p) {
    box.replaceChildren();
    return;
  }
  const total = p.policies.length * p.conditions.length * p.seeds.length;
  const done = data.progress.completed ?? 0;
  const row = (id: string) => data.report?.summary.find((r) => r.policy === id);
  const dbade = row("dbade"), fixed = row("fixed");
  const main = data.report?.confirmatory.find((c) => c.role === "ana");
  const tiles = [
    kpi("check", "ok", `${done}/${total}`, "kampanya tamamlandı"),
    kpi("grid", "", `${p.policies.length} × ${p.conditions.length} × ${p.seeds.length}`, "seçici × koşul × seed"),
  ];
  if (dbade && fixed) {
    tiles.push(kpi("zap", "teal", `${tr1(dbade.nominal_spent_mean)} sn`, `D-BADE ortalama harcama (sabit sıra ${tr1(fixed.nominal_spent_mean)} sn)`));
  }
  if (main) {
    const zeroInside = main.ci95[0] <= 0 && main.ci95[1] >= 0;
    tiles.push(kpi("scale", "amber", zeroInside ? "Belirsiz" : main.mean_difference > 0 ? "D-BADE önde" : "Sabit sıra önde",
      `ana karşılaştırma · fark ${main.mean_difference >= 0 ? "+" : ""}${main.mean_difference.toFixed(4).replace(".", ",")}, Holm p = ${(main.p_holm ?? 0).toFixed(2).replace(".", ",")}`));
  }
  box.replaceChildren(...tiles);
}

async function refreshMatrix(): Promise<void> {
  try {
    const data = await api.matrix();
    renderExpKpis(data);
    renderMatrix(byId("matrix-body"), data);
  } catch {
    /* bağlantı rozeti durumu zaten gösterir */
  }
}

async function refreshHealth(): Promise<void> {
  try {
    renderHealth((await api.dataHealth()).reports);
  } catch {
    /* bağlantı rozeti durumu zaten gösterir */
  }
}

async function start(): Promise<void> {
  decorateHeadings({
    "session-title": ["clock", "teal"], "new-campaign-title": "plus", "health-title": ["heart", "ok"],
    "matrix-title": ["grid", "violet"], "campaigns-title": "list", "detail-title": "chart",
  });
  setConnectionBadge(null);
  try {
    catalog = await api.experimentCatalog();
    fillSelect("f-policy", catalog.policies.map((p) => ({ value: p.id, label: p.label })), "rule");
    fillSelect("f-condition", catalog.conditions.map((c) => ({ value: c.id, label: c.label_tr })), "blur_s1");
    fillSelect("f-category", catalog.categories.map((c) => ({ value: c, label: c })), "capsule");
  } catch (error) {
    message("campaign-message", errorText(error), "error");
  }
  byId("campaign-form").addEventListener("submit", (e) => void submitCampaign(e));
  byId("session-start").addEventListener("click", () => void sessionAction(() => api.startSession(), "Oturum başladı."));
  byId("session-pause").addEventListener("click", () => void sessionAction(() => api.sessionAction("pause"), "Duraklatıldı."));
  byId("session-resume").addEventListener("click", () => void sessionAction(() => api.sessionAction("resume"), "Sürdürülüyor."));
  byId("session-close").addEventListener("click", () => void sessionAction(() => api.sessionAction("close"), "Oturum kapatıldı."));
  watchOfficeState(() => undefined);
  byId<HTMLSelectElement>("campaign-filter").addEventListener("change", (e) => {
    campaignFilter = (e.target as HTMLSelectElement).value;
    renderCampaigns();
  });
  await Promise.all([refresh(), refreshHealth(), refreshMatrix()]);
  window.setInterval(() => void refreshMatrix(), HEALTH_POLL_MS);
  window.setInterval(() => void refresh(), POLL_MS);
  window.setInterval(() => void refreshHealth(), HEALTH_POLL_MS);
}

void start();
