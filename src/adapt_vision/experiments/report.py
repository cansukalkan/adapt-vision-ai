"""Kampanya pilotu raporu (Markdown). Girdi: ``campaigns_repo.campaign_view(..., detailed=True)``.

Rapor yalnız ``dev_search`` sonuçlarını özetler. Tek seed ile seçiciler arasında istatistiksel
üstünlük iddia edilmez; bu bir pilottur (needs §12.4: karşılaştırma çoklu seed ister).
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

POLICY_ORDER = ("fixed", "random", "rule")
CONDITION_ORDER = ("clean", "illumination_s1", "blur_s1")


def _f(value: float | None, digits: int = 3) -> str:
    return "—" if value is None else f"{value:.{digits}f}"


def _signed(value: float | None) -> str:
    return "—" if value is None else f"{value:+.3f}"


def _gain(c: dict[str, Any]) -> float | None:
    if c["baseline_auroc"] is None:
        return None
    return (c["incumbent_auroc"] if c["incumbent_auroc"] is not None else c["baseline_auroc"]) \
        - c["baseline_auroc"]


def pilot_table(campaigns: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Her (seçici, koşul, seed) için en son tamamlanan kampanya."""
    latest: dict[tuple, dict[str, Any]] = {}
    for c in sorted(campaigns, key=lambda c: c["created_at"]):
        if c["status"] == "completed":
            latest[(c["policy"], c["condition"], c["seed"])] = c
    def order(c: dict[str, Any]) -> tuple[int, int, int]:
        policy = POLICY_ORDER.index(c["policy"]) if c["policy"] in POLICY_ORDER else 9
        condition = (CONDITION_ORDER.index(c["condition"]) if c["condition"] in CONDITION_ORDER
                     else 9)
        return policy, condition, c["seed"]

    return sorted(latest.values(), key=order)


def render_markdown(campaigns: list[dict[str, Any]], category: str) -> str:
    rows = [c for c in pilot_table(campaigns) if c["category"] == category]
    lines = [
        f"# Sprint 3 kampanya pilotu: {category}",
        "",
        "Bölüm: yalnız `dev_search` (final test kapalı). Katalog: `catalog_v1` (DEC-004). "
        "Kabul kapısı: kazanım ≥ +0,005 ve temiz koşulda düşüş ≤ 0,01. Bütçe: en fazla 4 aday, "
        "900 sn, sabır 3.",
        "",
        "> **Uyarı:** Her hücre tek seed'dir (seed 0). Bu bir pilottur; seçiciler arasında "
        "istatistiksel üstünlük iddia edilmez. Karşılaştırma için çoklu seed ve güven aralığı "
        "gerekir (Sprint 4/5).",
        "",
        "## Sonuç tablosu",
        "",
        "| Seçici | Koşul | Başlangıç AUROC | En iyi AUROC | Kazanım | Temiz AUROC (en iyi) "
        "| Kabul / aday | Süre (sn) | Durma nedeni |",
        "|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for c in rows:
        lines.append(
            f"| {c['policy_label']} | {c['condition']} | {_f(c['baseline_auroc'])} | "
            f"{_f(c['incumbent_auroc'] or c['baseline_auroc'])} | {_signed(_gain(c))} | "
            f"{_f(c['incumbent_clean_auroc'] or c['baseline_clean_auroc'])} | "
            f"{c['accepted']}/{c['candidate_count']} | {_f(c['spent'].get('wall_seconds'), 0)} | "
            f"{c['stop_reason'] or '—'} |")
    by_policy: dict[str, list[float]] = defaultdict(list)
    for c in rows:
        gain = _gain(c)
        if gain is not None:
            by_policy[c["policy_label"]].append(gain)
    lines += ["", "## Seçici başına ortalama kazanım (betimsel)", "",
              "| Seçici | Kampanya | Ortalama kazanım | Ortalama süre (sn) |",
              "|---|---:|---:|---:|"]
    for label, gains in by_policy.items():
        spent = [c["spent"].get("wall_seconds", 0) for c in rows if c["policy_label"] == label]
        lines.append(f"| {label} | {len(gains)} | {sum(gains) / len(gains):+.3f} | "
                     f"{sum(spent) / len(spent):.0f} |")
    lines += ["", "## Kampanya ayrıntıları", ""]
    for c in rows:
        lines += [f"### {c['policy_label']} · {c['condition']} (`{c['id']}`)", "",
                  "| # | Eylem | AUROC | Kazanım | Temiz AUROC | Süre (sn) | Karar | Gerekçe |",
                  "|---:|---|---:|---:|---:|---:|---|---|"]
        for k in c.get("candidates", []):
            lines.append(f"| {k['step_index'] + 1} | {k['label']} | {_f(k['auroc'])} | "
                         f"{_signed(k['delta'])} | {_f(k['clean_auroc'])} | "
                         f"{_f(k['wall_seconds'], 1)} | {k['decision']} | {k['reason']} |")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
