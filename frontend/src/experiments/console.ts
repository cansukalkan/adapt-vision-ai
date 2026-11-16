// D-BADE araştırma konsolu (Sprint 5, PB-33): ön kayıtlı matrisin özeti, ön kayıtlı
// karşılaştırmaların güven aralığı grafiği ve bir kampanyanın karar gerekçesi paneli.
// Bütün sayılar sunucunun ürettiği analizden gelir; arayüz hiçbir istatistik hesaplamaz.

import { el } from "../shared/dom";
import type { Campaign, Comparison, DecisionTrace, MatrixResponse } from "../shared/types";

const SVG = "http://www.w3.org/2000/svg";
function svg<K extends keyof SVGElementTagNameMap>(tag: K, attrs: Record<string, string | number>, text?: string) {
  const node = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
  if (text !== undefined) node.textContent = text;
  return node;
}

const f = (v: number | null | undefined, d = 3) => (v === null || v === undefined || Number.isNaN(v) ? "—" : v.toFixed(d));
const s = (v: number | null | undefined, d = 4) => (v === null || v === undefined || Number.isNaN(v) ? "—" : `${v >= 0 ? "+" : ""}${v.toFixed(d)}`);

/** Ön kayıtlı karşılaştırmaların ortalama farkı ve %95 GA'sı; sıfır ve pratik eşik çizgileriyle. */
export function forestPlot(rows: Comparison[], labels: Record<string, string>, practical: number): Element {
  const W = 640, rowH = 46, L = 250, R = 30, T = 26;
  const H = T + rows.length * rowH + 30;
  const values = rows.flatMap((r) => [r.ci95[0], r.ci95[1], r.mean_difference]).filter((v) => !Number.isNaN(v));
  const span = Math.max(0.03, ...values.map((v) => Math.abs(v))) * 1.15;
  const x = (v: number) => L + ((v + span) / (2 * span)) * (W - L - R);
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, class: "forest", role: "img",
    "aria-label": "Ön kayıtlı karşılaştırmalar: ortalama fark ve yüzde 95 güven aralığı" });
  root.append(svg("line", { x1: x(0), x2: x(0), y1: T - 10, y2: H - 26, class: "zero" }),
    svg("text", { x: x(0), y: T - 14, class: "tick", "text-anchor": "middle" }, "0 (fark yok)"));
  for (const sign of [-1, 1]) {
    root.append(svg("line", { x1: x(sign * practical), x2: x(sign * practical), y1: T - 4, y2: H - 26, class: "practical" }));
  }
  root.append(svg("text", { x: x(practical) + 4, y: H - 10, class: "tick" }, `pratik eşik ±${practical}`));
  rows.forEach((r, i) => {
    const cy = T + i * rowH + rowH / 2;
    const name = `${labels[r.a] ?? r.a} − ${labels[r.b] ?? r.b}`;
    root.append(svg("text", { x: 8, y: cy - 4, class: "row-label" }, name),
      svg("text", { x: 8, y: cy + 12, class: "tick" }, `${r.role} · Holm p = ${f(r.p_holm)} · ${r.wins}/${r.ties}/${r.losses}`));
    const g = svg("g", {});
    g.append(svg("title", {}, `${name}\nOrtalama fark ${s(r.mean_difference)}\n%95 GA [${s(r.ci95[0])}, ${s(r.ci95[1])}]\nKazanan/eşit/kaybeden: ${r.wins}/${r.ties}/${r.losses}`));
    g.append(svg("line", { x1: x(r.ci95[0]), x2: x(r.ci95[1]), y1: cy, y2: cy, class: "ci" }),
      svg("line", { x1: x(r.ci95[0]), x2: x(r.ci95[0]), y1: cy - 6, y2: cy + 6, class: "ci" }),
      svg("line", { x1: x(r.ci95[1]), x2: x(r.ci95[1]), y1: cy - 6, y2: cy + 6, class: "ci" }),
      svg("circle", { cx: x(r.mean_difference), cy, r: 6, class: "mean" }));
    root.append(g);
  });
  return root;
}

export function renderMatrix(box: HTMLElement, data: MatrixResponse | null): void {
  if (!data || !data.protocol) {
    box.replaceChildren(el("p", { className: "muted", text: "Ön kayıtlı protokol bulunamadı." }));
    return;
  }
  const p = data.protocol;
  const done = data.progress.completed ?? 0;
  const total = p.policies.length * p.conditions.length * p.seeds.length;
  const integrity = p.integrity.length === 0;
  const head = el("div", { className: "matrix-head" },
    el("span", { className: `flag ${integrity ? "ok" : "bad"}`, text: integrity ? `✓ ${p.protocol_id} dondurulmuş, bütünlük sağlam` : `✕ ${p.integrity.join(" ")}` }),
    el("span", { className: "muted", text: `Özet ${p.content_sha256?.slice(0, 12) ?? "—"}… · ${p.frozen_at ?? ""} · nominal bütçe ${p.nominal_budget_seconds} sn` }));
  const bar = el("div", { className: "session-bar", attrs: { role: "img", "aria-label": `${done}/${total} kampanya tamamlandı` } },
    el("div", { className: "session-used", attrs: { style: `width:${(done / total) * 100}%` } }));
  const progress = el("p", { className: "muted", text: `${done}/${total} kampanya tamamlandı · ${p.conditions.length} koşul × ${p.seeds.length} seed × ${p.policies.length} seçici · seed'ler ${p.seeds.join(", ")}` });
  const nodes: Node[] = [head, bar, progress];
  const r = data.report;
  if (r) {
    const best = Math.max(...r.summary.map((row) => row.auc_norm_mean));
    nodes.push(el("h3", { className: "section-title", text: "Seçici özeti" }),
      el("div", { className: "table-wrap" }, el("table", { className: "data-table" },
        el("thead", {}, el("tr", {}, ...["Seçici", "AUC_norm", "Son AUROC", "Kazanç", "Nominal harcama", "Aday", "Kabul"]
          .map((h, i) => el("th", { text: h, className: i ? "num" : "", attrs: { scope: "col" } })))),
        el("tbody", {}, ...r.summary.map((row) => el("tr", { className: row.auc_norm_mean === best ? "best" : "" },
          el("td", { text: p.labels[row.policy] ?? row.policy }),
          el("td", { className: "num", text: `${f(row.auc_norm_mean, 4)} ± ${f(row.auc_norm_sd, 3)}` }),
          el("td", { className: "num", text: f(row.final_mean) }),
          el("td", { className: "num", text: s(row.gain_mean, 3) }),
          el("td", { className: "num", text: `${f(row.nominal_spent_mean, 1)} sn` }),
          el("td", { className: "num", text: f(row.candidates_mean, 1) }),
          el("td", { className: "num", text: f(row.accepted_mean, 1) })))))),
      el("h3", { className: "section-title", text: "Ön kayıtlı karşılaştırmalar (AUC_norm, eşleştirilmiş, %95 GA)" }),
      forestPlot(r.confirmatory, p.labels, r.practical_difference),
      el("p", { className: "notice", text: verdictText(r.confirmatory, r.practical_difference) }));
    if (data.confirmation) {
      const pairs = r.cells.filter((c) => c.gain > 1e-9).map((c) => data.confirmation?.campaigns[c.campaign_id]?.confirm_gain)
        .filter((g): g is number => g !== null && g !== undefined);
      const same = pairs.filter((g) => g > 0).length;
      nodes.push(el("p", { className: "muted", text: `dev_confirm (tek seferlik): dev_search'te kazanç gösteren ${pairs.length} kampanyanın ${same} tanesinde kazanç doğrulamada da pozitif.` }));
    }
    const notRun = Object.entries(p.not_run).map(([k, v]) => `${k}: ${v}`).join(" · ");
    if (notRun) nodes.push(el("p", { className: "muted", text: `Çalıştırılmayanlar — ${notRun}` }));
  }
  box.replaceChildren(...nodes);
}

function verdictText(rows: Comparison[], practical: number): string {
  const main = rows.find((r) => r.role === "ana");
  if (!main) return "";
  const [lo, hi] = main.ci95;
  if (lo > 0 && main.p_holm !== undefined && main.p_holm < 0.05) {
    return `Ana karşılaştırma: D-BADE sabit sıradan iyi (fark ${s(main.mean_difference)}, GA sıfırın üstünde).`;
  }
  if (hi < 0) return `Ana karşılaştırma: D-BADE sabit sıradan kötü (fark ${s(main.mean_difference)}).`;
  return `Ana karşılaştırma belirsiz: ortalama fark ${s(main.mean_difference)} (pratik eşik ${practical}), ama %95 GA [${s(lo)}, ${s(hi)}] sıfırı içeriyor ve Holm p = ${f(main.p_holm)}. 9 hücreyle D-BADE'nin üstünlüğü gösterilemedi.`;
}

/** Bir adımın karar tablosu: bütün adaylar, beklenen fayda, maliyet, skor ve karar. */
function decisionTable(trace: DecisionTrace, title: string): HTMLElement {
  const adaptive = trace.selector.startsWith("dbade");
  const head = adaptive
    ? ["Aday", "Aile", "Önsel μ₀", "Aile düzeltmesi", "μ", "σ", "Nominal", "Skor", "Karar"]
    : ["Aday", "Aile", "Nominal", "Karar"];
  const rows = trace.table.map((row) => el("tr", { className: row.verdict?.startsWith("seçildi") ? "chosen" : "" },
    el("td", { text: row.label ?? row.action_id }), el("td", { text: row.family === "data" ? "veri" : "model" }),
    ...(adaptive ? [
      el("td", { className: "num", text: s(row.mu0) }), el("td", { className: "num", text: s(row.family_shift) }),
      el("td", { className: "num", text: s(row.mu) }), el("td", { className: "num", text: f(row.sigma, 4) })] : []),
    el("td", { className: "num", text: `${f(row.nominal_seconds, 1)} sn` }),
    ...(adaptive ? [el("td", { className: "num", text: f(row.score, 4) })] : []),
    el("td", { className: "reason", text: row.verdict ?? "" })));
  const details = el("details", { className: "decision" },
    el("summary", {}, el("strong", { text: title }), ` — ${trace.reason}`),
    el("div", { className: "table-wrap" }, el("table", { className: "data-table" },
      el("thead", {}, el("tr", {}, ...head.map((h, i) => el("th", { text: h, className: i >= 2 && i < head.length - 1 ? "num" : "", attrs: { scope: "col" } })))),
      el("tbody", {}, ...rows))));
  if (trace.bucket) details.append(el("p", { className: "muted", text: `Kalite kovası: ${trace.bucket}${trace.selector === "dbade_noq" ? " (ablation: sinyal maskelendi)" : ""}` }));
  return details;
}

export function decisionPanel(c: Campaign): HTMLElement {
  const box = el("div", { className: "decision-panel" });
  const traces = (c.candidates ?? []).filter((k) => k.decision_trace);
  if (!traces.length && !c.final_decision) {
    box.append(el("p", { className: "muted", text: "Bu kampanyada karar izi yok (Sprint 5 öncesi)." }));
    return box;
  }
  box.append(el("p", { className: "muted", text: c.policy.startsWith("dbade")
    ? "D-BADE her adımda bütün adayları skorlar: skor = (μ + β·σ) / (ε + maliyet payı). Tablo, seçilen adayı ve diğerlerinin neden seçilmediğini gösterir."
    : "Sabit sıralı seçici: sıradaki uygun aday alınır; bütçeye sığmayan atlanır." }));
  traces.forEach((k, i) => {
    const table = decisionTable(k.decision_trace as DecisionTrace, `Adım ${i + 1}: ${k.label}`);
    if (i === 0) table.setAttribute("open", ""); // ilk karar açık gelir; diğerleri tıklanınca açılır
    box.append(table);
  });
  if (c.final_decision) box.append(decisionTable(c.final_decision, "Son karar: dur"));
  return box;
}
