"""Final değerlendirme raporu (Markdown).

``analyze_final`` çıktısından üretilir; elle düzenlenmez.
"""

from __future__ import annotations

from typing import Any

from adapt_vision.experiments.analysis import LABELS


def _f(value: float | None, digits: int = 3, signed: bool = False) -> str:
    if value is None or value != value:
        return "—"
    return f"{value:+.{digits}f}" if signed else f"{value:.{digits}f}"


def render_final(analysis: dict[str, Any], package: dict[str, Any],
                 protocol: dict[str, Any]) -> str:
    lines = [
        "# Final Değerlendirme Sonuçları (`final_v1`)",
        "",
        f"- **Paket:** `final_v1`, dondurulma {package['frozen']['frozen_at']}, özet "
        f"`{package['frozen']['content_sha256'][:16]}…` · [DEC-008]"
        "(../decisions/DEC-008-final-evaluation-protocol.md)",
        f"- **Protokol:** `{protocol['protocol_id']}` (özet "
        f"`{protocol['frozen']['content_sha256'][:16]}…`) · split özeti "
        f"`{package['split_sha256'][:16]}…`",
        "- Final test **bir kez** açıldı; bu dosya `adapt final report` ile veri tabanındaki "
        "tekil kayıttan üretilir.",
        "",
        "## 1. Muayene modeli (temiz, final test)",
        "",
        "| Kategori | Model | AUROC | %95 GA | Görüntü (kusurlu) | pixel-AUROC |",
        "|---|---|---:|---|---|---:|",
    ]
    for row in sorted(analysis["inspection"], key=lambda r: (r["category"], r["model"])):
        ci = row["auroc_ci95"]
        model = "MobileNetV3 + patch-NN" if row["model"] == "mobilenet" else "Klasik referans"
        lines.append(f"| {row['category']} | {model} "
                     f"| {_f(row['auroc'])} | [{_f(ci.get('low'))}, {_f(ci.get('high'))}] | "
                     f"{row['n']} ({row['n_anomalous']}) | "
                     f"{_f(row.get('pixel', {}).get('pixel_auroc'))} |")
    lines += ["", "## 2. Ön kayıtlı karşılaştırmalar (final kazancı, Holm düzeltmeli)", "",
              "Final kazancı = AUROC_final(son incumbent) − AUROC_final(E0, aynı koşul ve seed).",
              "",
              "| Karşılaştırma | Rol | Hücre | Ortalama fark | %95 GA | Kazanan / eşit / kaybeden "
              "| p (Holm) |", "|---|---|---:|---:|---|---|---:|"]
    for r in analysis["confirmatory"]:
        lines.append(f"| {LABELS.get(r['a'], r['a'])} − {LABELS.get(r['b'], r['b'])} | {r['role']} "
                     f"| {r['n_cells']} | {_f(r['mean_difference'], 4, True)} | "
                     f"[{_f(r['ci95'][0], 4, True)}, {_f(r['ci95'][1], 4, True)}] | "
                     f"{r['wins']} / {r['ties']} / {r['losses']} | {_f(r['p_holm'])} |")
    lines += ["", f"Pratik anlamlı fark eşiği: {analysis['practical_difference']}.", "",
              "## 3. Seçici özeti (final; keşifsel)", "",
              "| Seçici | Kampanya | Final AUROC (ort.) | Final kazancı (ort.) | "
              "Geliştirme kazancının işareti finalde korunan |", "|---|---:|---:|---:|---|"]
    for row in sorted(analysis["summary"], key=lambda r: protocol["policies"].index(r["policy"])):
        lines.append(f"| {LABELS.get(row['policy'], row['policy'])} | {row['n']} | "
                     f"{_f(row['final_auroc_mean'])} | {_f(row['final_gain_mean'], 3, True)} | "
                     f"{row['dev_sign_kept']} |")
    lines += ["", "## 4. Hücre tablosu", "",
              "| Koşul | Seed | Seçici | Final E0 | Final incumbent | Final kazancı | "
              "Geliştirme kazancı |",
              "|---|---:|---|---:|---:|---:|---:|"]
    order = {p: i for i, p in enumerate(protocol["policies"])}
    for c in sorted(analysis["cells"], key=lambda c: (c["condition"], c["seed"],
                                                      order.get(c["policy"], 99))):
        lines.append(f"| {c['condition']} | {c['seed']} | {LABELS.get(c['policy'], c['policy'])} "
                     f"| {_f(c['final_baseline'])} | {_f(c['final_auroc'])} | "
                     f"{_f(c['final_gain'], 3, True)} | {_f(c['dev_gain'], 3, True)} |")
    lines += ["", "## Sınırlar (DEC-008 Karar 6)", "",
              "- Tek ana kategori (capsule) ve 9 (koşul, seed) hücresi; güçlü genelleme yok.",
              "- Deterministik seçicilerde seed yalnız banka/sinyal örneklemesini değiştirir.",
              "- D-BADE parametreleri Sprint 3 pilotundan sonra seçildi.",
              "- B2 (TPE), B3 (tek LLM), B4 (statik çok LLM ajan) çalıştırılmadı.",
              "- Final bootstrap'ı görüntü düzeyindedir; MVTec AD'de parça/ekipman grubu bilgisi "
              "yoktur."]
    return "\n".join(lines) + "\n"
