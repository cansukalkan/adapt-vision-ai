// Karışıklık matrisi kartı: dondurulmuş eşikte TP / FP / TN / FN ve türeyen ölçüler.
// Veri /api/project/metrics'ten gelir (scripts/extended_metrics.py); arayüz hesap yapmaz,
// yalnız yüzde ve sayı biçimler.

import type { AtThreshold, DevConfirmMetrics, F1Max } from "./types";
import { el } from "./dom";

const pct = (v: number | null | undefined) => (v === null || v === undefined ? "—" : `%${(v * 100).toFixed(1).replace(".", ",")}`);
const num = (v: number | null | undefined) => (v === null || v === undefined ? "—" : v.toFixed(3).replace(".", ","));

export interface ConfusionInput {
  title: string;
  source: string; // ör. "Final test (bir kez) · kayıtlı skorlardan"
  at: AtThreshold;
  aupr: number | null;
  f1Max: F1Max;
  pixel?: DevConfirmMetrics["pixel"] | null; // piksel metrikleri (dev_confirm)
}

function cell(kind: "ok" | "err", count: number, label: string, hint: string, rowTotal: number): HTMLElement {
  const share = rowTotal ? `%${Math.round((count / rowTotal) * 100)}` : "—";
  return el("div", { className: `cm-cell cm-${kind}`, attrs: { title: hint } },
    el("strong", { text: String(count) }),
    el("span", { className: "cm-label", text: label }),
    el("span", { className: "cm-share", text: `satırın ${share}` }));
}

function chip(label: string, value: string, note = ""): HTMLElement {
  return el("div", { className: "cm-metric", attrs: note ? { title: note } : {} },
    el("span", { text: label }), el("strong", { text: value }));
}

/** 2 × 2 karışıklık matrisi + kesinlik / duyarlılık / özgüllük / F1 / AUPR / F1-max (+ piksel). */
export function confusionCard(input: ConfusionInput): HTMLElement {
  const { tp, fp, tn, fn } = input.at.confusion;
  const grid = el("div", { className: "cm-grid", attrs: { role: "table", "aria-label": "Karışıklık matrisi" } },
    el("div", { className: "cm-corner" }),
    el("div", { className: "cm-head", text: "Tahmin: kusurlu" }),
    el("div", { className: "cm-head", text: "Tahmin: sağlam" }),
    el("div", { className: "cm-side", text: "Gerçek: kusurlu" }),
    cell("ok", tp, "Doğru kusurlu (TP)", "Kusurlu ve model kusurlu dedi", tp + fn),
    cell("err", fn, "Kaçan kusur (FN)", "Kusurlu ama model sağlam dedi", tp + fn),
    el("div", { className: "cm-side", text: "Gerçek: sağlam" }),
    cell("err", fp, "Yanlış alarm (FP)", "Sağlam ama model kusurlu dedi", fp + tn),
    cell("ok", tn, "Doğru sağlam (TN)", "Sağlam ve model sağlam dedi", fp + tn));
  const metrics = el("div", { className: "cm-metrics" },
    chip("Kesinlik", pct(input.at.precision), "Kusurlu denenlerin gerçekten kusurlu olanı"),
    chip("Duyarlılık", pct(input.at.recall), "Kusurluların yakalanan oranı"),
    chip("Özgüllük", pct(input.at.specificity), "Sağlamlara sağlam deme oranı"),
    chip("F1", num(input.at.f1), "Kesinlik ve duyarlılığın uyumlu ortalaması"),
    chip("AUPR", num(input.aupr), "Eşiksiz kesinlik–duyarlılık alanı"),
    chip("F1-max", num(input.f1Max.f1_max), "Bütün eşikler içinde en iyi F1: üst sınır, karar eşiği değil"));
  const box = el("div", { className: "cm-card" },
    el("div", { className: "cm-title" }, el("h4", { text: input.title }), el("span", { className: "cm-source", text: input.source })),
    el("div", { className: "cm-body" }, grid, metrics));
  if (input.pixel && input.pixel.pixel_auroc !== null) {
    box.append(el("div", { className: "cm-pixel" },
      el("span", { className: "cm-pixel-title", text: "Piksel düzeyi · dev_confirm" }),
      chip("P-AUROC", num(input.pixel.pixel_auroc), "Kusur maskesindeki pikseller ısı haritasında daha mı sıcak?"),
      chip("AUPRO", num(input.pixel.aupro_0_3), "Kusur bölgesi başına örtüşme, FPR ≤ 0,3"),
      chip("P-AP", num(input.pixel.pixel_ap), "Piksel düzeyi kesinlik–duyarlılık alanı"),
      chip("P-F1max", num(input.pixel.pixel_f1_max), "Piksel düzeyi en iyi F1 (üst sınır)")));
  }
  box.append(el("p", { className: "muted small cm-note", text:
    (Number.isFinite(input.at.threshold)
      ? `Karar eşiği ${input.at.threshold.toFixed(3).replace(".", ",")}: geliştirme verisinde (dev_search) seçildi, ölçülen veride değiştirilmedi. `
      : "Her ürün kendi karar eşiğiyle ölçüldü; eşikler geliştirme verisinde (dev_search) seçildi, ölçülen veride değiştirilmedi. ") +
    "F1-max eşiği ölçülen veride seçer; bu yüzden yalnız üst sınırdır. Piksel metrikleri, final ısı haritaları saklanmadığı için ayarlamada hiç kullanılmamış dev_confirm bölmesinde ölçüldü." }));
  return box;
}
