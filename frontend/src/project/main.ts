// Proje sayfası: bütün çalışmayı tek bakışta gösterir. Her sayı sunucudaki kayıtlı dosyalardan gelir
// (/api/project/summary): kilitli split, galeri, 28 ajan, model kaydı, final sonuçları, kararlar.

import "../shared/shell.css";
import "./style.css";
import "@fontsource/poppins/400.css";
import "@fontsource/poppins/500.css";
import "@fontsource/poppins/600.css";
import "../shared/theme.css";

import { ApiError, api } from "../shared/api";
import { byId, el } from "../shared/dom";
import { categoryName, defectName } from "../shared/labels";
import { type IconName, decorateHeading, icon } from "../shared/icons";
import { confusionCard } from "../shared/confusion";
import { setConnectionBadge, watchOfficeState } from "../shared/shell";
import type { Architecture, AurocCell, BankCandidate, DbadeV2, HitlSummary, MetricsExtended, ProjectSummary, V3Cell } from "../shared/types";

const fmt = (value: number | null | undefined, digits = 3): string =>
  value === null || value === undefined ? "—" : value.toLocaleString("tr-TR", { minimumFractionDigits: digits, maximumFractionDigits: digits });
const signed = (value: number): string => `${value >= 0 ? "+" : "−"}${fmt(Math.abs(value))}`;

function card(title: string, wide: boolean, ...children: (Node | string)[]): HTMLElement {
  return el("section", { className: `card${wide ? " wide" : ""}` }, el("h2", { text: title }), ...children);
}

function withIcon(section: HTMLElement, name: IconName, tone = ""): HTMLElement {
  decorateHeading(section.querySelector("h2"), name, tone);
  return section;
}

function kpi(name: IconName, tone: string, value: string, label: string): HTMLElement {
  const chip = icon(name, `icon-chip${tone ? ` tone-${tone}` : ""}`);
  return el("div", { className: "kpi" }, chip, el("strong", { text: value }), el("span", { className: "kpi-label", text: label }));
}

/** Üst banttaki ana sonuçlar: hepsi /api/project/summary ve /api/architecture'dan. */
function renderKpis(s: ProjectSummary, arch: Architecture | null): void {
  const sm = s.final_v3?.summary;
  const tiles: HTMLElement[] = [];
  if (sm) {
    tiles.push(kpi("target", "ok", fmt(sm.auroc), `${sm.categories} ürün · final ortalama AUROC`));
    tiles.push(kpi("scale", "ok", pc(sm.balanced_accuracy), "ortalama dengeli doğruluk"));
  }
  if (s.agents.available) tiles.push(kpi("users", "violet", String(s.agents.total ?? "—"), "ajan · 5 departman"));
  if (arch) {
    const applicable = arch.components.filter((c) => c.ok !== null);
    tiles.push(kpi("layers", "teal", `${applicable.filter((c) => c.ok).length}/${applicable.length}`, "mimari bileşen canlı doğrulandı"));
  }
  if (s.split.available) tiles.push(kpi("database", "", (s.split.total_images ?? 0).toLocaleString("tr-TR"), `görüntü · ${s.split.categories ?? "—"} ürün (MVTec AD)`));
  tiles.push(kpi("file", "amber", String(s.decisions.length), "ön kayıtlı karar kaydı"));
  byId("project-kpis").replaceChildren(...tiles);
}

/** Ürün başına dengeli doğruluk çubukları (%90 hedef çizgisiyle). */
function v3Bars(final: NonNullable<ProjectSummary["final_v3"]>): HTMLElement {
  const rows = (final.rows ?? []).filter((r) => r.pc256).sort((a, b) => b.pc256!.balanced_accuracy - a.pc256!.balanced_accuracy);
  return el("div", {},
    el("div", { className: "hbars", attrs: { role: "img", "aria-label": "Ürün başına dengeli doğruluk" } }, ...rows.map((r) => {
      const v = r.pc256!.balanced_accuracy;
      const fill = el("span", { className: `hbar-fill ${v >= 0.9 ? "good" : v >= 0.75 ? "mid" : "low"}` });
      fill.style.width = `${(v * 100).toFixed(1)}%`;
      const goal = el("span", { className: "hbar-goal", attrs: { title: "%90" } });
      goal.style.left = "90%";
      return el("div", { className: "hbar", attrs: { title: `${categoryName(r.category)}: AUROC ${fmt(r.pc256!.auroc)}` } },
        el("span", { className: "hbar-name", text: categoryName(r.category) }),
        el("span", { className: "hbar-track" }, fill, goal),
        el("span", { className: "hbar-value", text: pc(v) }));
    })),
    el("div", { className: "hbar-legend" },
      el("span", {}, el("i", { className: "leg-good" }), "%90 ve üstü"),
      el("span", {}, el("i", { className: "leg-mid" }), "%75–90"),
      el("span", {}, el("i", { className: "leg-low" }), "%75 altı"),
      el("span", {}, "dikey çizgi = %90")));
}

function missing(text: string): HTMLElement {
  return el("p", { className: "muted", text });
}

function stat(value: string, label: string): HTMLElement {
  return el("div", { className: "stat" }, el("strong", { text: value }), el("span", { text: label }));
}

function dataCard(s: ProjectSummary): HTMLElement {
  if (!s.split.available) return card("Veri", false, missing("Kilitli split dosyası bulunamadı."));
  const total = s.split.total_images ?? 0;
  const bar = el("div", { className: "split-bar", attrs: { role: "img", "aria-label": "Veri bölümleri" } },
    ...(s.split.partitions ?? []).map((p) => {
      const part = el("span", { className: `part part-${p.id}`, attrs: { title: `${p.label}: ${p.count}` } });
      part.style.flexGrow = String(p.count);
      return part;
    }));
  return card("Veri: MVTec AD", false,
    el("div", { className: "stats" },
      stat(total.toLocaleString("tr-TR"), "görüntü"),
      stat(String(s.split.categories ?? "—"), "ürün kategorisi"),
      stat((s.split.thesis_categories ?? []).map(categoryName).join(", "), "tezdeki ana kategoriler")),
    bar,
    el("ul", { className: "legend" }, ...(s.split.partitions ?? []).map((p) =>
      el("li", {}, el("i", { className: `part-${p.id}` }), `${p.label}: ${p.count.toLocaleString("tr-TR")}`))),
    el("p", { className: "muted small", text: `Split kilitli (özet ${s.split.locked_sha256}…). Final test görüntülerine yalnız bir kez, en sonda, ayrı bir alandan bakıldı.` }));
}

function galleryCard(s: ProjectSummary): HTMLElement {
  if (!s.gallery.available) return card("Vaka galerisi", false, missing("Galeri dosyası yok."));
  return card("Vaka galerisi (Muayene sekmesi)", false,
    el("div", { className: "stats" },
      stat(String(s.gallery.total), "görüntü"),
      stat(String(s.gallery.anomalous), "kusurlu"),
      stat(String(s.gallery.total - s.gallery.anomalous), "sağlam")),
    el("table", { className: "table" },
      el("thead", {}, el("tr", {}, el("th", { text: "Ürün" }), el("th", { text: "Görüntü" }), el("th", { text: "Kusur türleri" }))),
      el("tbody", {}, ...s.gallery.categories.map((c) => el("tr", {},
        el("td", { text: categoryName(c.category) }), el("td", { text: String(c.images) }),
        el("td", { className: "small", text: c.defects.join(", ") }))))),
    el("p", { className: "muted small", text: "Galeri yalnız geliştirme bölümündeki test görüntülerinden seçildi: normal referans bankasında ve final testte yoklar." }));
}

function agentsCard(s: ProjectSummary): HTMLElement {
  if (!s.agents.available) return card("Ajanlar", true, missing("Ofis yerleşimi okunamadı."));
  return card(`${s.agents.total} ajan, 5 departman`, true,
    el("p", { className: "muted", text: `${s.agents.routing}. Her ajan gerçek bir iş adımı yapar; ofiste canlı izlenebilir.` }),
    el("div", { className: "departments" }, ...(s.agents.departments ?? []).map((d) => {
      const box = el("div", { className: "department" },
        el("h3", { text: d.name }), el("p", { className: "small muted", text: d.description }),
        el("ul", {}, ...d.agents.map((a) => el("li", { text: a }))));
      box.style.borderTopColor = d.accent;
      return box;
    })),
    el("p", { className: "small" }, el("a", { text: "Ajanlar sekmesinde 3D ofisi aç →", attrs: { href: "/ajanlar/" } })));
}

function aurocText(cell: AurocCell | undefined): string {
  if (!cell || cell.auroc === null) return "—";
  return `${fmt(cell.auroc)}  [${fmt(cell.low, 2)}–${fmt(cell.high, 2)}]`;
}

function inspectionCard(s: ProjectSummary): HTMLElement {
  if (!s.final.available) return card("Final sonuçları", false, missing("Final değerlendirme henüz yapılmadı."));
  return card("Muayene başarısı v1: kapsül, fayans, fermuar (final, AUROC)", false,
    el("p", { className: "muted small", text: "AUROC 1'e ne kadar yakınsa model kusurluyu sağlamdan o kadar iyi ayırır; 0,5 yazı-tura demektir. Köşeli parantez %95 güven aralığı." }),
    el("table", { className: "table" },
      el("thead", {}, el("tr", {}, el("th", { text: "Ürün" }), el("th", { text: "Bizim model" }), el("th", { text: "Klasik referans" }))),
      el("tbody", {}, ...(s.final.inspection ?? []).map((row) => {
        const ours = row.mobilenet?.auroc ?? 0;
        const classic = row.classic?.auroc ?? 0;
        return el("tr", {},
          el("td", { text: categoryName(row.category) }),
          el("td", { className: ours >= classic ? "win" : "", text: aurocText(row.mobilenet) }),
          el("td", { className: classic > ours ? "win" : "", text: aurocText(row.classic) }));
      }))),
    el("p", { className: "muted small", text: "Yeşil olan, o üründe daha iyi olandır. Fayansta klasik yöntem bizim modelden iyi çıktı; bunu saklamadık." }));
}

const pc = (v: number | undefined) => (v === undefined ? "—" : `%${(v * 100).toFixed(1).replace(".", ",")}`);

function v3Row(name: string, cell: V3Cell | undefined, best: boolean): HTMLElement {
  return el("tr", {},
    el("td", { text: name }),
    el("td", { className: best ? "win" : "", text: cell ? fmt(cell.auroc) : "—" }),
    el("td", { className: best ? "win" : "", text: pc(cell?.balanced_accuracy) }),
    el("td", { text: pc(cell?.accuracy) }), el("td", { text: pc(cell?.recall) }),
    el("td", { text: pc(cell?.specificity) }), el("td", { text: cell ? fmt(cell.f1) : "—" }),
    el("td", { className: "muted", text: pc(cell?.always_defect) }));
}

function v3Card(s: ProjectSummary): HTMLElement {
  const final = s.final_v3;
  if (!final?.available) return card("Muayene modeli v3", true, missing("v3 final sonucu yok."));
  const header = el("tr", {}, ...["Ürün · model", "AUROC", "Dengeli doğruluk", "Doğruluk", "Duyarlılık", "Özgüllük", "F1", "\"Hep kusurlu\""].map((t) => el("th", { text: t })));
  const body = (final.rows ?? []).flatMap((row) => {
    const v3 = row.pc256, v1 = row.v1;
    const mark = row.second_evaluation ? " ²" : "";
    if (!v1) return [v3Row(`${categoryName(row.category)}${mark} · v3`, v3, false)];
    const v3Best = (v3?.balanced_accuracy ?? 0) >= (v1?.balanced_accuracy ?? 0);
    return [v3Row(`${categoryName(row.category)} · v3`, v3, v3Best),
      v3Row(`${categoryName(row.category)} · v1 (karşılaştırma)`, v1, !v3Best)];
  });
  const sm = final.summary;
  return card(`Muayene modeli v3: ${sm?.categories ?? ""} ürünün final testi (her biri v3 ile bir kez · DEC-010, DEC-013, DEC-014²)`, true,
    ...(sm ? [el("div", { className: "stats" },
      el("div", { className: "stat" }, el("strong", { text: fmt(sm.auroc) }), el("span", { text: "ortalama AUROC" })),
      el("div", { className: "stat" }, el("strong", { text: pc(sm.balanced_accuracy) }), el("span", { text: "ortalama dengeli doğruluk" })),
      el("div", { className: "stat" }, el("strong", { text: pc(sm.accuracy) }), el("span", { text: "ortalama doğruluk" })))] : []),
    el("p", { className: "muted small", text: `Eşikler final açılmadan geliştirme verisinde seçildi; final bir kez ölçüldü (${final.run_id}). Dengeli doğruluk = (duyarlılık + özgüllük) / 2. "Hep kusurlu" sütunu her şeye kusurlu diyen bir modelin düz doğruluğudur; düz doğruluk ancak bunun üstündeyse anlamlıdır.` }),
    el("h3", { className: "sub", text: "Ürün başına dengeli doğruluk (final)" }),
    v3Bars(final),
    el("details", { className: "table-details" }, el("summary", { text: "Bütün metrikler (AUROC, doğruluk, duyarlılık, özgüllük, F1) ve v1 karşılaştırması" }),
      el("table", { className: "table" }, el("thead", {}, header), el("tbody", {}, ...body))),
    el("p", { className: "muted small", text: `${(final.rows ?? []).filter((r) => (r.pc256?.balanced_accuracy ?? 0) >= 0.9).length} / ${(final.rows ?? []).filter((r) => r.pc256).length} üründe dengeli doğruluk %90 ve üstü. Diş fırçası zayıf (%60,8: eşik çok küçük bir geliştirme setinde seçildi); ön kayıt gereği çıkarılmadı. Ahşapta v1 finalde kusursuz çıktı; bunu da saklamadık. ² Kapsül, fayans, fermuar (DEC-014): final görüntüleri DEC-008'de v1 ile bir kez görülmüştü; v3 için ilk ve tek ölçüm, ayar yok. Final görüntüleri ilk kez açılan 12 ürünün ortalaması: AUROC ${fmt(final.summary_first_opening?.auroc)}, dengeli doğruluk ${pc(final.summary_first_opening?.balanced_accuracy)}.` }));
}

const n3 = (v: number | null | undefined) => (v === null || v === undefined ? "—" : fmt(v));

/** Genişletilmiş metrikler: 12 ürünün toplam karışıklık matrisi, ürün başına tablo, piksel düzeyi. */
function metricsCard(m: MetricsExtended | undefined): HTMLElement {
  if (!m?.available) return card("Genişletilmiş metrikler", true, missing("Genişletilmiş metrik dosyası yok (scripts/extended_metrics.py)."));
  const total = m.final_image_total;
  const parts: (Node | string)[] = [
    el("p", { className: "muted small", text: "Final yeniden açılmadı: görüntü düzeyi sayılar, final çalışmalarının kayıtlı skorlarından ve geliştirmede dondurulmuş eşikle hesaplandı; karışıklık matrisleri final kayıtlarıyla birebir aynı (" + `${(m.final_image ?? []).length}/${(m.final_image ?? []).length}` + "). Piksel metrikleri, final ısı haritaları saklanmadığı için dev_confirm bölmesinde ölçüldü." }),
  ];
  if (total) {
    const devMean = (f: (r: NonNullable<MetricsExtended["dev_confirm"]>[number]) => number | null) => {
      const rows = m.dev_confirm ?? [];
      const values = rows.map(f).filter((v): v is number => v !== null);
      return values.length ? values.reduce((a, b) => a + b, 0) / values.length : null;
    };
    parts.push(confusionCard({
      title: `Karışıklık matrisi · ${total.products} ürün toplamı`,
      source: `Final test (her ürün bir kez) · ${total.n} görüntü · AUROC/AUPR/F1-max ürün ortalaması`,
      at: { ...total.at_frozen_threshold, threshold: NaN },
      aupr: total.macro.aupr, f1Max: { f1_max: total.macro.f1_max, threshold: null },
      pixel: { pixel_auroc: devMean((r) => r.pixel.pixel_auroc), aupro_0_3: devMean((r) => r.pixel.aupro_0_3),
        pixel_ap: devMean((r) => r.pixel.pixel_ap), pixel_f1_max: devMean((r) => r.pixel.pixel_f1_max), resolution: 256 },
    }));
  }
  const finalRows = m.final_image ?? [];
  parts.push(el("details", { className: "table-details" },
    el("summary", { text: "Ürün başına: TP / FP / TN / FN, kesinlik, duyarlılık, özgüllük, F1, AUPR, F1-max (final)" }),
    el("table", { className: "table" },
      el("thead", {}, el("tr", {}, ...["Ürün", "TP", "FP", "TN", "FN", "Kesinlik", "Duyarlılık", "Özgüllük", "F1", "AUPR", "F1-max"].map((t) => el("th", { text: t })))),
      el("tbody", {}, ...finalRows.map((r) => {
        const a = r.at_frozen_threshold, c = a.confusion;
        return el("tr", {}, el("td", { text: categoryName(r.category) }),
          ...[c.tp, c.fp, c.tn, c.fn].map((v) => el("td", { text: String(v) })),
          el("td", { text: pc(a.precision ?? undefined) }), el("td", { text: pc(a.recall ?? undefined) }),
          el("td", { text: pc(a.specificity ?? undefined) }), el("td", { text: n3(a.f1) }),
          el("td", { text: n3(r.aupr) }), el("td", { text: n3(r.f1_max.f1_max) }));
      })))));
  const devRows = m.dev_confirm ?? [];
  parts.push(el("details", { className: "table-details" },
    el("summary", { text: `Piksel düzeyi (dev_confirm, ${devRows.length} ürün): P-AUROC, P-AP, P-F1max, AUPRO` }),
    el("table", { className: "table" },
      el("thead", {}, el("tr", {}, ...["Ürün", "Görüntü", "P-AUROC", "P-AP", "P-F1max", "AUPRO (0,3)", "I-AUROC", "I-F1max"].map((t) => el("th", { text: t })))),
      el("tbody", {}, ...devRows.map((r) => el("tr", {}, el("td", { text: categoryName(r.category) }), el("td", { text: String(r.n) }),
        el("td", { text: n3(r.pixel.pixel_auroc) }), el("td", { text: n3(r.pixel.pixel_ap) }), el("td", { text: n3(r.pixel.pixel_f1_max) }),
        el("td", { text: n3(r.pixel.aupro_0_3) }), el("td", { text: n3(r.image.auroc) }), el("td", { text: n3(r.image.f1_max.f1_max) })))))),
    el("p", { className: "muted small", text: "AUPRO: her kusur bölgesine eşit ağırlık veren örtüşme eğrisinin FPR ≤ 0,3 aralığındaki normalize alanı. P-AP piksel düzeyinde kusur oranı çok düşük olduğu için doğal olarak AUROC'tan çok daha küçüktür." }));
  return card("Genişletilmiş metrikler: karışıklık matrisi, F1, AUPR, piksel düzeyi", true, ...parts);
}

/** Görsel analiz: 15 ürünlük ızgara, kusur türü kırılımı, en iyi / en kötü 3 vaka. */
function visualCard(m: MetricsExtended | undefined): HTMLElement {
  const figure = (src: string, alt: string, note: string) => el("figure", { className: "va-figure" },
    el("a", { attrs: { href: src, target: "_blank", rel: "noopener" } }, el("img", { attrs: { src, alt, loading: "lazy" } })),
    el("figcaption", { className: "muted small", text: note }));
  const rows = (m?.final_image ?? []).flatMap((r) => Object.entries(r.by_defect ?? {}).map(([d, v]) => ({ r, d, v })))
    .sort((a, b) => a.v.recall - b.v.recall);
  const weak = rows.filter((x) => x.v.recall < 0.8);
  const defectTable = el("table", { className: "table" },
    el("thead", {}, el("tr", {}, ...["Ürün", "Kusur türü", "Yakalanan / toplam", "Duyarlılık"].map((t) => el("th", { text: t })))),
    el("tbody", {}, ...rows.map(({ r, d, v }) => el("tr", { className: v.recall < 0.8 ? "va-weak" : "" },
      el("td", { text: categoryName(r.category) + (r.second_evaluation ? " ²" : "") }), el("td", { text: defectName(d) }),
      el("td", { text: `${v.caught} / ${v.n}` }), el("td", { text: pc(v.recall) })))));
  return card("Görsel analiz: 15 ürün, kusur türleri, başarı ve başarısızlık örnekleri", true,
    el("p", { className: "muted small", text: "Isı haritaları arayüzdekiyle aynıdır (renk ölçeği üst sınırı = karar eşiği × 2). Izgara ve örnekler geliştirme verisinden; final görüntülerine yeniden bakılmadı. Görsele tıklayınca tam boyut açılır." }),
    el("h3", { className: "sub", text: "15 ürün: sağlam örnek, kusurlu örnek, gerçek maske, ısı haritası" }),
    figure("/figures/category_grid.jpg", "15 ürünlük görsel ızgara", "30 görüntünün 29'unda karar doğru; tek hata hapta ince çatlak (kırmızı ile işaretli). Görüntüler galeriden (dev_search)."),
    el("h3", { className: "sub", text: "Kusur türüne göre yakalama oranı (final, dondurulmuş eşik)" }),
    el("p", { className: "small", text: weak.length
      ? `%80'in altında kalan ${weak.length} kusur türü: ${weak.map((x) => `${categoryName(x.r.category)} · ${defectName(x.d)} (${x.v.caught}/${x.v.n})`).join("; ")}. Ortak özellik: küçük, ince ya da düşük kontrastlı kusurlar.`
      : "Bütün kusur türlerinde duyarlılık %80 ve üstü." }),
    el("details", { className: "table-details" }, el("summary", { text: `Bütün kusur türleri (${rows.length})` }), defectTable,
      el("p", { className: "muted small", text: "² Kapsül, fayans, fermuar: DEC-014 ikinci değerlendirme. Kusur türü başına örnek sayısı küçüktür (çoğunda 3–10)." })),
    el("h3", { className: "sub", text: "En kötü 3 ve en iyi 3 vaka (dev_confirm)" }),
    figure("/figures/failure_cases.jpg", "Başarı ve başarısızlık örnekleri", "Final kayıtlarında görüntü yolu olmadığı ve final görüntülerine yeniden bakılmadığı için örnekler dev_confirm'den (342 görüntü; 4 yanlış pozitif, 10 yanlış negatif)."),
    el("ul", { className: "va-notes" },
      el("li", {}, el("strong", { text: "Yanlış alarmlar sınırda: " }), "üçü de eşiğin yalnız 1,06–1,13 katı (hapın doğal kırmızı benekleri, kapsülde toz noktası, vidanın değişken duruşu). Bu skorlar insan incelemesine gider."),
      el("li", {}, el("strong", { text: "Kaçan kusurlar küçük, ince ya da kenarda: " }), "diş fırçası kılları arasında küçük kusur, ızgaranın kenarında yapışkan, hapta ince çatlak. Girdi 256 piksel, patch adımı 8 piksel: dar kusurlar tek patch içinde eriyor."),
      el("li", {}, el("strong", { text: "En net tespitler büyük ve kontrastlı: " }), "fermuarda yırtık, şişede yabancı cisim, deride yapışkan damlası; skor eşiğin 2,4 katı, harita maskeyle örtüşüyor.")),
    el("p", { className: "small" }, el("a", { text: "Ayrıntılı yorum: docs/results/visual_analysis.md", attrs: { href: "https://github.com/cansukalkan/adapt-vision-ai/blob/main/docs/results/visual_analysis.md", target: "_blank", rel: "noopener" } })));
}

/** Ön işleme: veri hazır mı geldi, önce/sonra görseli, boyut ablasyonu (docs/results/preprocessing.md). */
function preprocessingCard(): HTMLElement {
  const rows: [string, string, string][] = [
    ["Train / test ayrımı, kusur maskeleri", "Hazır (MVTec)", "Veri setinin resmî parçaları"],
    ["Train / dev_search / dev_confirm / final_test bölmesi", "Bu proje", "Eşik, rapor ve final ayrı olsun; sızıntı olmasın"],
    ["Veri sağlığı (bozuk dosya, tekrar, çakışma)", "Bu proje", "Bozuk ya da yinelenen görüntü deneye girmesin"],
    ["RGB'ye çevirme", "Bu proje", "Gri görüntüler 3 kanala; omurga 3 kanal ister"],
    ["Yeniden boyutlandırma (256 × 256)", "Bu proje", "Sabit girdi; çözünürlük–hız dengesi"],
    ["ImageNet normalizasyonu", "Bu proje", "Omurga ImageNet istatistikleriyle eğitildi"],
    ["Kenar doldurma, merkez kırpma", "Bu proje (kapalı)", "MVTec kare; kırpma kenardaki kusuru keser"],
    ["Bellek bankası artırması", "Bu proje (ablasyon)", "Yalnız yönsüz ürünler; etkin modelde yok"],
  ];
  const sizes: [string, string, string, string][] = [
    ["224", "0,970", "0,966", "194"], ["256 (etkin)", "0,975", "0,970", "250"],
    ["320", "0,992", "0,967", "336"], ["448", "0,986", "0,963", "653"],
  ];
  return card("Ön işleme: veri hazır mı geldi?", true,
    el("p", { className: "muted small", text: "MVTec AD ham PNG görüntüler olarak gelir; hazır bir ön işleme hattı yoktur. Hazır gelen yalnız train/test ayrımı ve kusur maskeleridir. Geri kalan her adım bu projede eklendi; tek modülde (vision/preprocessing.py) toplu ve her biri yapılandırmadan aç / kapa." }),
    el("table", { className: "table" },
      el("thead", {}, el("tr", {}, ...["Adım", "Kim", "Neden"].map((t) => el("th", { text: t })))),
      el("tbody", {}, ...rows.map(([a, b, c]) => el("tr", {}, el("td", { text: a }), el("td", { className: b.startsWith("Hazır") ? "win" : "", text: b }), el("td", { className: "small", text: c }))))),
    el("figure", { className: "va-figure" },
      el("a", { attrs: { href: "/figures/preprocessing_steps.jpg", target: "_blank", rel: "noopener" } },
        el("img", { attrs: { src: "/figures/preprocessing_steps.jpg", alt: "Ön işleme: önce ve sonra", loading: "lazy" } })),
      el("figcaption", { className: "muted small", text: "Ham görüntü → etkin ön işleme → kapalı seçenekler → normalizasyon; altta bellek bankası artırması örneği." })),
    el("h3", { className: "sub", text: "Girdi boyutu ablasyonu (dev_confirm, 6 ürün)" }),
    el("table", { className: "table" },
      el("thead", {}, el("tr", {}, ...["Boyut", "Ort. AUROC", "Ort. F1", "ms / görüntü"].map((t) => el("th", { text: t })))),
      el("tbody", {}, ...sizes.map(([a, b, c, d]) => el("tr", {}, el("td", { text: a }), el("td", { text: b }), el("td", { text: c }), el("td", { text: d }))))),
    el("p", { className: "muted small", text: "En yüksek AUROC 320'de; 448 daha iyi değil ve 2,6 kat yavaş. Etkin model DEC-010'un ön kayıtlı kuralıyla 256'da kalıyor. Bellek bankası artırması ahşap ve halıda yardım etti, ızgarada geriletti; etkin modele eklenmedi. Ayrıntı: docs/results/preprocessing.md." }));
}

const POLICY_TR: Record<string, string> = {
  fixed: "Sabit sıra", random: "Rastgele", rule: "Kural", fixed_data: "Yalnız veri",
  fixed_model: "Yalnız model", dbade: "D-BADE", dbade_noq: "D-BADE (kalite sinyalsiz)",
  dbade_nocost: "D-BADE (maliyet terimsiz)" };
const pText = (p: number | null | undefined): string =>
  p == null ? "—" : p < 0.001 ? "< 0,001" : fmt(p, 3);

/** DEC-015: 4 ürün × 16 koşul × 5 seed × 8 seçici (docs/results/dbade_v2.md). */
function dbadeV2Card(d: DbadeV2 | undefined): HTMLElement {
  const title = "D-BADE genişletilmiş deney (DEC-015, 2.560 kampanya)";
  if (!d?.available) return card(title, true, missing("Genişletilmiş matris sonucu henüz yok."));
  const main = d.confirmatory?.find((c) => c.role === "ana");
  const significant = !!main && (main.p_holm ?? 1) < 0.05;
  const practical = !!main && main.mean_difference >= 0.005;
  const verdict = !main ? "Ana karşılaştırma bulunamadı."
    : significant && practical
      ? `Cevap: Evet, bu kapsamda. D-BADE, sabit sıradan ortalama ${signed(main.mean_difference)} AUC_norm daha iyi (güven aralığı ${main.ci95 ? `${signed(main.ci95[0])} … ${signed(main.ci95[1])}` : "—"}, düzeltilmiş p ${pText(main.p_holm)}); 64 ürün–koşul kümesinin ${main.wins}'ünde önde, ${main.losses}'ında geride.`
      : `Cevap: Anlamlı fark bulunamadı (fark ${signed(main.mean_difference)}, düzeltilmiş p ${pText(main.p_holm)}). Sonuç olduğu gibi raporlandı.`;
  const endGain = d.gain_comparisons?.find((c) => c.b === "fixed");
  const summary = d.summary ?? [];
  const max = Math.max(...summary.map((p) => p.nominal_spent_mean), 1);
  const conf = d.confirmation;
  return card(title, true,
    el("div", { className: "verdict" },
      el("strong", { text: "Soru: D-BADE, sınırlı bütçede bozulmuş görüntüleri sabit sıradan daha hızlı ve ucuza düzeltir mi?" }),
      el("p", { text: verdict }),
      el("p", { className: "small muted", text: `Kazancın kaynağı hız ve maliyet: aynı düzeyde iyileşmeye yaklaşık yarı bütçeyle ulaşıyor. Bütçe sonundaki AUROC'ta ise fark ${endGain ? `${signed(endGain.mean_difference)} (p ${pText(endGain.p_sign_flip)})` : "—"}: daha iyi son sonuç bulduğu gösterilemedi. İlk deneyden (v1) farklı olarak 4 ürün, 16 koşul ve 5 seed; çıkarım birimi ürün–koşul kümesi.` })),
    el("table", { className: "table" },
      el("thead", {}, el("tr", {}, ...["Karşılaştırma (AUC_norm)", "Fark", "%95 GA", "Önde / eşit / geride", "p (Holm)"].map((t) => el("th", { text: t })))),
      el("tbody", {}, ...(d.confirmatory ?? []).map((c) => el("tr", {},
        el("td", { text: `${POLICY_TR[c.a] ?? c.a} − ${POLICY_TR[c.b] ?? c.b}${c.role === "ana" ? " (ana)" : ""}` }),
        el("td", { className: c.mean_difference > 0 ? "win" : "", text: signed(c.mean_difference) }),
        el("td", { text: c.ci95 ? `${signed(c.ci95[0])} … ${signed(c.ci95[1])}` : "—" }),
        el("td", { text: `${c.wins} / ${c.ties} / ${c.losses}` }),
        el("td", { text: pText(c.p_holm) }))))),
    el("h3", { className: "sub", text: "Seçici başına ortalama nominal harcama (sn, bütçe 22,1)" }),
    el("div", { className: "bars" }, ...summary.map((p) => {
      const bar = el("span", { className: `bar ${p.policy.startsWith("dbade") ? "bar-dbade" : ""}` });
      bar.style.width = `${(p.nominal_spent_mean / max) * 100}%`;
      return el("div", { className: "bar-row" },
        el("span", { className: "bar-label", text: POLICY_TR[p.policy] ?? p.policy }),
        el("span", { className: "bar-track" }, bar),
        el("span", { className: "bar-value", text: p.nominal_spent_mean.toFixed(1).replace(".", ",") }));
    })),
    el("p", { className: "muted small", text: conf?.done
      ? `dev_confirm doğrulaması (bir kez): geliştirmede kazanç bulan ${conf.positive_gains} kampanyanın ${conf.kept} tanesinde kazanç ayrı veride de pozitif.`
      : "dev_confirm doğrulaması henüz yapılmadı." }),
    el("p", { className: "small" }, el("a", { text: "Ayrıntılı rapor: docs/results/dbade_v2.md", attrs: { href: "https://github.com/cansukalkan/adapt-vision-ai/blob/main/docs/results/dbade_v2.md", target: "_blank", rel: "noopener" } })));
}

/** Bozulma şiddeti eğrisi (docs/results/robustness.md): dondurulmuş v3, 15 ürün, dev_confirm. */
function robustnessCard(): HTMLElement {
  return card("Bozulma şiddeti arttıkça başarı", true,
    el("p", { className: "muted small", text: "Dondurulmuş v3 modeli, 15 ürünün dev_confirm görüntüleri; 5 bozulma türü × 3 şiddet. Gürültüde 5 seed ortalaması ± standart sapma. Mavi: AUROC; kırmızı: dengeli doğruluk (sabit eşik)." }),
    el("figure", { className: "va-figure" },
      el("a", { attrs: { href: "/figures/robustness_curve.jpg", target: "_blank", rel: "noopener" } },
        el("img", { attrs: { src: "/figures/robustness_curve.jpg", alt: "Bozulma şiddeti eğrisi", loading: "lazy" } }))),
    el("ul", { className: "small" },
      el("li", {}, el("strong", { text: "En zararlı bozulma aydınlatma: " }), "AUROC temizde 0,988, en ağır şiddette 0,652. JPEG 0,836, bulanıklık 0,890, kontrast 0,916, gürültü 0,927."),
      el("li", {}, el("strong", { text: "Sabit eşik çabuk bozulur: " }), "ağır aydınlatmada model her görüntüye \"kusurlu\" der (özgüllük 0, dengeli doğruluk 0,50). F1 bu durumda yanıltıcı biçimde 0,83 kalır; bu yüzden dengeli doğruluk gösteriliyor."),
      el("li", {}, el("strong", { text: "En hassas ürünler: " }), "hap, kapsül ve vida. Ahşap, deri ve fayans neredeyse etkilenmiyor.")),
    el("p", { className: "small" }, el("a", { text: "Ayrıntılı tablo: docs/results/robustness.md", attrs: { href: "https://github.com/cansukalkan/adapt-vision-ai/blob/main/docs/results/robustness.md", target: "_blank", rel: "noopener" } })));
}

const pct = (x: number | null | undefined): string => (x === null || x === undefined ? "—" : `%${(100 * x).toLocaleString("tr-TR", { maximumFractionDigits: 1 })}`);

function hitlCard(h: HitlSummary | null | undefined): HTMLElement {
  const box = card("İnsan döngüde: insan nerede karar veriyor", true);
  if (!h) {
    box.append(el("p", { className: "muted", text: "Ölçüm dosyası yok (reports/hitl/routing.json). 'uv run python scripts/hitl_routing.py' ile üretilir." }));
    return box;
  }
  const c = h.routing.dev_confirm?.R1;
  const rows: [string, string, string][] = [];
  for (const part of ["dev_confirm", "dev_search"]) {
    for (const [rule, label] of [["R1", "bant + model çelişkisi (ürünün kuralı)"], ["R0", "yalnız bant"]] as const) {
      const x = h.routing[part]?.[rule];
      if (x) rows.push([`${part} · ${label}`, `${pct(x.auto_share)} (${x.n_auto}/${x.n})`, `${pct(x.auto_accuracy)} · ${x.errors_routed_to_human}/${x.v3_errors} hata insana`]);
    }
  }
  box.append(
    el("p", { className: "muted small", text: "Net vakalar otomatik karar alır; skor/eşik oranı 0,85–1,15 bandındaysa ya da v3 ile klasik model çelişiyorsa vaka insana gider (DEC-018, ölçümden önce yazıldı). Geliştirme verisi; final test kullanılmadı." }),
    ...(c ? [el("p", {}, el("strong", { text: `İnsan iş yükü ${pct(c.auto_share)} azaldı, otomatik kararların doğruluğu ${pct(c.auto_accuracy)}. ` }),
      `v3'ün ${c.v3_errors} hatasından ${c.errors_routed_to_human}'i insana gitti (dev_confirm, ${c.n} vaka).`)] : []),
    el("table", { className: "small" }, el("thead", {}, el("tr", {}, ...["Bölüm · kural", "Otomatik geçen (iş yükü azalması)", "Otomatik doğruluk · yakalanan hata"].map((t) => el("th", { text: t })))),
      el("tbody", {}, ...rows.map((r) => el("tr", {}, ...r.map((t) => el("td", { text: t })))))));
  if (h.feedback) {
    const f = h.feedback;
    box.append(el("p", { className: "small" }, el("strong", { text: "Geri besleme simülasyonu: " }),
      `${f.n_candidates} "insan onaylı sağlam" görüntü ${f.n_categories_with_candidates} ürünün bankasına eklendi. dev_confirm dengeli doğruluk ortalaması ${fmt(f.B_balanced_accuracy)} → ${fmt(f.C_balanced_accuracy)} (${signed(f.c_minus_b_balanced)}); ${f.improved} üründe arttı, ${f.worsened} üründe düştü. Yanlış alarm ${f.B_fp} → ${f.C_fp}.`));
  }
  const r = h.raters;
  box.append(el("p", { className: "small" }, el("strong", { text: "Değerlendirici çalışması: " }),
    r && r.n_raters > 0 ? `${r.n_raters} değerlendirici, ${r.n_items} vaka. ` + r.pairs.map((p) => `${p.a}–${p.b} kappa ${fmt(p.kappa2)}`).join(" · ")
      : `${r?.n_items ?? 60} vakalık set hazır (demo/rater_study/index.html); değerlendirici kararları bekleniyor. Sonuç uydurulmaz.`));
  box.append(el("figure", { className: "va-figure" },
    el("a", { attrs: { href: "/figures/hitl_map.jpg", target: "_blank", rel: "noopener" } },
      el("img", { attrs: { src: "/figures/hitl_map.jpg", alt: "HITL haritası: insanın karar verdiği her nokta", loading: "lazy" } }))));
  return box;
}

function candidatesCard(): HTMLElement {
  const box = card("Aday kuyruğu: \"aslında sağlam\" görüntüler", false);
  const list = el("ul", { className: "candidate-list" });
  const message = el("p", { className: "form-message small", attrs: { role: "status", "aria-live": "polite" } });
  box.append(el("p", { className: "muted small", text: "Onay Masası'nda modelin \"kusurlu\" dediği bir vakayı reddedersen görüntü buraya gelir. Onaylarsan modelin sağlam örneklerine eklenir, eşik geliştirme verisinde yeniden ayarlanır; yeni sürüm yalnız güvenlik kapısını geçerse etkin olur. Final test görüntüsü hiçbir zaman eklenmez." }), list, message);
  const render = (items: BankCandidate[]): void => {
    if (!items.length) { list.replaceChildren(el("li", { className: "muted", text: "Kuyruk boş." })); return; }
    list.replaceChildren(...items.map((c) => {
      const li = el("li", {},
        el("img", { attrs: { src: c.image_url, alt: `${categoryName(c.category)} görüntüsü`, loading: "lazy", width: "64", height: "64" } }),
        el("div", {}, el("strong", { text: categoryName(c.category) }),
          el("div", { className: "muted small", text: `${c.status_label} · skor/eşik ${c.score && c.threshold ? fmt(c.score / c.threshold, 2) : "—"}${c.note ? ` · “${c.note}”` : ""}` }),
          ...(c.result?.summary ? [el("div", { className: "small", text: c.result.summary })] : [])));
      if (c.status === "pending") {
        const buttons = ([["approve", "Bankaya ekle", "primary"], ["decline", "Geri çevir", "secondary"]] as const).map(([d, text, cls]) => {
          const b = el("button", { className: cls, text, attrs: { type: "button" } });
          b.addEventListener("click", async () => {
            buttons.forEach((x) => { x.disabled = true; });
            message.textContent = "Kaydediliyor…";
            try { await api.decideCandidate(c.id, d); message.textContent = d === "approve" ? "Onaylandı: banka güncelleme işi kuyruğa alındı." : "Geri çevrildi."; await refresh(); }
            catch (error) { message.textContent = error instanceof ApiError ? error.message : "Kaydedilemedi."; buttons.forEach((x) => { x.disabled = false; }); }
          });
          return b;
        });
        li.append(el("div", { className: "candidate-actions" }, ...buttons));
      }
      return li;
    }));
  };
  const refresh = async (): Promise<void> => { render(await api.bankCandidates().catch(() => [])); };
  void refresh();
  return box;
}

function dbadeCard(s: ProjectSummary): HTMLElement {
  if (!s.final.available) return card("D-BADE", true, missing("Final değerlendirme henüz yapılmadı."));
  const main = (s.final.comparisons ?? []).find((c) => c.role === "ana");
  const policies = s.final.policies ?? [];
  const max = Math.max(...policies.map((p) => Math.abs(p.final_gain_mean)), 0.001);
  const kept = s.final.sign_kept;
  const answer = main
    ? `Cevap: Hayır. Final testte fark ${signed(main.mean_difference)} (güven aralığı ${main.ci95 ? `${signed(main.ci95[0])} … ${signed(main.ci95[1])}` : "—"}, düzeltilmiş p = ${fmt(main.p_holm, 2)}); ${main.wins} kazanç, ${main.ties} eşitlik, ${main.losses} kayıp. Anlamlı bir fark yok; sonuç olduğu gibi raporlandı.`
    : "Ana karşılaştırma bulunamadı.";
  return card("D-BADE ilk deney (v1: kapsül, 9 hücre, final test)", true,
    el("div", { className: "verdict" },
      el("strong", { text: "Soru: D-BADE, bozulmuş görüntülerde sabit sıradan daha iyi düzeltme bulur mu?" }),
      el("p", { text: answer }),
      el("p", { className: "small muted", text: `Kaybın kaynağı maliyet terimi: pahalı ama işe yarayan aydınlatma düzeltmesini erteledi. Geliştirmede bulunan ${kept?.total ?? 0} kazançtan ${kept?.kept ?? 0} tanesi finalde de aynı yönde çıktı.` })),
    el("h3", { className: "sub", text: "Politika başına ortalama final kazanç (AUROC artışı)" }),
    el("div", { className: "bars" }, ...policies.map((p) => {
      const bar = el("span", { className: `bar ${p.policy.startsWith("dbade") ? "bar-dbade" : ""}` });
      bar.style.width = `${(Math.abs(p.final_gain_mean) / max) * 100}%`;
      return el("div", { className: "bar-row" },
        el("span", { className: "bar-label", text: p.label }),
        el("span", { className: "bar-track" }, bar),
        el("span", { className: "bar-value", text: signed(p.final_gain_mean) }));
    })),
    el("p", { className: "small" }, el("a", { text: "Deneyler sekmesinde kampanyaları incele →", attrs: { href: "/deneyler/" } })));
}

function modelsCard(s: ProjectSummary): HTMLElement {
  if (!s.models.available) return card("Model sürümleri", false, missing("Model kaydı yok."));
  return card("Model sürümleri", false,
    el("p", { className: "muted small", text: s.models.encoder ?? "" }),
    el("ul", { className: "versions" }, ...(s.models.versions ?? []).map((v) =>
      el("li", {}, el("strong", { text: v.id }), v.active ? el("span", { className: "pill pill-approved", text: "etkin" }) : "",
        el("span", { className: "small", text: ` ${v.note} · ${v.type === "patchcore" ? "çekirdek küme bankası" : `${v.max_patches?.toLocaleString("tr-TR") ?? "—"} patch`} · ${v.categories.map(categoryName).join(", ")}` })))),
    el("p", { className: "muted small", text: "Sürüm geçişleri banka özeti doğrulamalıdır; v1 → v2 → v1 geri dönüşü denendi, skorlar birebir aynı çıktı. Etkin sürüm v3'tür; v1'e `adapt model rollback` ile dönülebilir." }));
}

function decisionsCard(s: ProjectSummary): HTMLElement {
  return card("Karar kayıtları", false,
    el("p", { className: "muted small", text: "Kurallar sonuçlardan önce yazıldı; böylece olumsuz sonuç da savunulabilir." }),
    el("ul", { className: "decisions" }, ...s.decisions.map((d) =>
      el("li", {}, el("code", { text: d.id }), ` ${d.title}`))));
}

function architectureCard(arch: Architecture, roleName: (id: string) => string): HTMLElement {
  const rows = arch.components.map((c) => el("li", { className: c.ok === null ? "na" : c.ok ? "ok" : "bad" },
    el("span", { className: "mark", text: c.ok === null ? "—" : c.ok ? "✓" : "✕" }),
    el("strong", { text: `${c.id}. ${c.name}` }), el("span", { className: "small", text: c.detail })));
  const flow = el("ol", { className: "tag-flow", attrs: { "aria-label": "Vaka zinciri görev dağıtım grafı" } },
    ...arch.case_graph.nodes.map((n) => el("li", { className: n.optional ? "optional" : "" },
      el("span", { className: "step", text: n.step }),
      el("span", { className: "role", text: roleName(n.role) }),
      el("span", { className: "tag", text: n.requires }))));
  return card("Mimari: 10 bileşen (LLM'siz, DEC-011)", true,
    el("p", { className: "muted small", text: "Her satır sunucunun şu an yaptığı gerçek bir ölçüm ya da denetimdir (ör. imzalar yeniden doğrulanır, sözleşmeler kodla karşılaştırılır)." }),
    el("ul", { className: "arch" }, ...rows),
    el("h3", { className: "sub", text: "Görev dağıtım grafı (TAG): her adım bir yetenek etiketi ister, o etiketi taşıyan tek rol adımı alır" }),
    flow,
    el("p", { className: "muted small", text: "Kesikli çerçeveli adımlar isteğe bağlıdır; Yönlendirici duruma göre çağırır." }));
}

async function load(): Promise<void> {
  const body = byId("project-body");
  try {
    const [summary, arch] = await Promise.all([api.projectSummary(), api.architecture().catch(() => null)]);
    setConnectionBadge(true);
    const names = new Map<string, string>();
    for (const d of summary.agents.departments ?? []) for (const a of d.agents) names.set(a, a);
    const cards = await api.agentCards().catch(() => null);
    const display = (id: string) => cards?.agents.find((c) => c.role_id === id)?.display_name ?? names.get(id) ?? id;
    renderKpis(summary, arch);
    // Önce ana sonuçlar (model başarısı, D-BADE), sonra mimari, veri ve kayıtlar.
    body.replaceChildren(
      withIcon(v3Card(summary), "target", "ok"),
      withIcon(metricsCard(summary.metrics_extended), "grid", "ok"),
      withIcon(visualCard(summary.metrics_extended), "image"),
      withIcon(preprocessingCard(), "layers"),
      withIcon(robustnessCard(), "chart"),
      withIcon(hitlCard(summary.hitl), "users", "amber"),
      withIcon(candidatesCard(), "database", "amber"),
      withIcon(dbadeV2Card(summary.dbade_v2), "flask", "violet"),
      withIcon(dbadeCard(summary), "flask", "violet"),
      ...(arch ? [withIcon(architectureCard(arch, display), "layers", "teal")] : []),
      withIcon(dataCard(summary), "database"),
      withIcon(galleryCard(summary), "image"),
      withIcon(agentsCard(summary), "users", "violet"),
      withIcon(inspectionCard(summary), "chart"),
      withIcon(modelsCard(summary), "cpu"),
      withIcon(decisionsCard(summary), "file", "amber"));
  } catch (error) {
    setConnectionBadge(false);
    body.replaceChildren(missing(error instanceof ApiError ? error.message : "Proje özeti yüklenemedi."));
  }
}

setConnectionBadge(null);
void load();
watchOfficeState(() => undefined);
