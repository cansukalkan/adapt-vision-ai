"""Ön kayıtlı matrisin analizi (DEC-007 Karar 4, needs §13).

- ``auc_norm``: nominal maliyete karşı "o ana kadarki en iyi" AUROC basamak eğrisinin, 0 ile
  nominal bütçe arasındaki alanı; bütçeye bölünmüş. Bir adayın maliyeti harcandıktan **sonra**
  (kabul edilirse) eğri yükselir. Hiç aday denemeyen kampanyanın değeri başlangıç AUROC'udur.
- Karşılaştırmalar aynı (koşul, seed) hücresinde eşleştirilir.
- Güven aralığı: hücreler yeniden örneklenerek (bootstrap) hesaplanır.
- p-değeri: eşleştirilmiş işaret çevirme (sign-flip) permütasyon testi; 9 hücrede tam sayım.
- Ön kayıtlı üç karşılaştırmaya Holm düzeltmesi; diğer her şey keşifseldir.

Saf fonksiyonlar; girdi ``campaign_view(..., detailed=True)`` çıktılarıdır.
"""

from __future__ import annotations

import itertools
import random
from statistics import mean, stdev
from typing import Any


def auc_norm(baseline: float, candidates: list[dict[str, Any]], budget: float) -> float:
    spent, best, area = 0.0, baseline, 0.0
    for candidate in sorted(candidates, key=lambda c: c["step_index"]):
        cost = float(candidate.get("nominal_seconds") or 0.0)
        end = min(spent + cost, budget)
        area += best * max(end - spent, 0.0)
        spent += cost
        if candidate["decision"] == "accepted" and candidate["auroc"] is not None:
            best = candidate["auroc"]
        if spent >= budget:
            break
    area += best * max(budget - min(spent, budget), 0.0)
    return area / budget


def cell_metrics(campaign: dict[str, Any], budget: float) -> dict[str, Any]:
    baseline = campaign["baseline_auroc"]
    final = campaign["incumbent_auroc"] if campaign["incumbent_auroc"] is not None else baseline
    candidates = campaign.get("candidates", [])
    return {
        "campaign_id": campaign["id"], "policy": campaign["policy"],
        "condition": campaign["condition"], "seed": campaign["seed"],
        "baseline_auroc": baseline, "final_auroc": final, "gain": final - baseline,
        "auc_norm": auc_norm(baseline, candidates, budget),
        "nominal_spent": campaign["spent"].get("nominal_seconds", 0.0),
        "wall_spent": campaign["spent"].get("wall_seconds", 0.0),
        "candidates": len(candidates), "accepted": campaign["accepted"],
        "stop_reason": campaign["stop_reason"],
    }


def paired_differences(cells: list[dict[str, Any]], a: str, b: str,
                       metric: str) -> list[float]:
    """Aynı (koşul, seed) hücresinde ``a − b`` farkları."""
    by = {(c["policy"], c["condition"], c["seed"]): c[metric] for c in cells}
    keys = sorted({(c["condition"], c["seed"]) for c in cells})
    return [by[(a, *k)] - by[(b, *k)] for k in keys if (a, *k) in by and (b, *k) in by]


def bootstrap_ci(values: list[float], resamples: int = 10000, seed: int = 20261116,
                 level: float = 0.95) -> tuple[float, float]:
    if len(values) < 2:
        return (float("nan"), float("nan"))
    rng = random.Random(seed)
    means = sorted(mean(rng.choices(values, k=len(values))) for _ in range(resamples))
    low = means[int((1 - level) / 2 * resamples)]
    high = means[min(int((1 + level) / 2 * resamples), resamples - 1)]
    return (low, high)


def sign_flip_p(values: list[float]) -> float:
    """İki yönlü tam permütasyon p-değeri (ortalama farkın işareti rastgele olsaydı)."""
    if not values:
        return float("nan")
    observed = abs(mean(values))
    count = total = 0
    for signs in itertools.product((1, -1), repeat=len(values)):
        total += 1
        if abs(mean(s * v for s, v in zip(signs, values, strict=True))) >= observed - 1e-12:
            count += 1
    return count / total


def holm(p_values: dict[str, float]) -> dict[str, float]:
    ordered = sorted(p_values.items(), key=lambda kv: kv[1])
    adjusted, running = {}, 0.0
    for index, (name, p) in enumerate(ordered):
        running = max(running, min(1.0, (len(ordered) - index) * p))
        adjusted[name] = running
    return adjusted


def compare(cells: list[dict[str, Any]], a: str, b: str, metric: str) -> dict[str, Any]:
    diffs = paired_differences(cells, a, b, metric)
    low, high = bootstrap_ci(diffs)
    return {"a": a, "b": b, "metric": metric, "n_cells": len(diffs),
            "mean_difference": mean(diffs) if diffs else float("nan"),
            "sd": stdev(diffs) if len(diffs) > 1 else float("nan"),
            "ci95": [low, high], "p_sign_flip": sign_flip_p(diffs),
            "wins": sum(d > 1e-9 for d in diffs), "ties": sum(abs(d) <= 1e-9 for d in diffs),
            "losses": sum(d < -1e-9 for d in diffs)}


def analyze(campaigns: list[dict[str, Any]], protocol: dict[str, Any]) -> dict[str, Any]:
    budget = float(protocol["budget"]["nominal_budget_seconds"])
    done = [c for c in campaigns if c.get("protocol_id") == protocol["protocol_id"]
            and c["status"] == "completed"]
    cells = [cell_metrics(c, budget) for c in done]
    policies = [p for p in protocol["policies"] if any(c["policy"] == p for c in cells)]
    summary = []
    for policy in policies:
        rows = [c for c in cells if c["policy"] == policy]
        summary.append({
            "policy": policy, "n": len(rows),
            "auc_norm_mean": mean(r["auc_norm"] for r in rows),
            "auc_norm_sd": stdev(r["auc_norm"] for r in rows) if len(rows) > 1 else 0.0,
            "gain_mean": mean(r["gain"] for r in rows),
            "final_mean": mean(r["final_auroc"] for r in rows),
            "nominal_spent_mean": mean(r["nominal_spent"] for r in rows),
            "candidates_mean": mean(r["candidates"] for r in rows),
            "accepted_mean": mean(r["accepted"] for r in rows)})
    metrics = protocol["metrics"]
    primary = metrics["primary"]
    planned = [metrics["primary_comparison"], *metrics["secondary_comparisons"]]
    confirmatory = [compare(cells, a, b, primary) for a, b in planned]
    adjusted = holm({f"{c['a']}-{c['b']}": c["p_sign_flip"] for c in confirmatory})
    for row in confirmatory:
        row["p_holm"] = adjusted[f"{row['a']}-{row['b']}"]
        row["role"] = "ana" if [row["a"], row["b"]] == metrics["primary_comparison"] \
            else "ikincil"
    exploratory = []
    for a, b in (("dbade", "dbade_noq"), ("dbade", "dbade_nocost"), ("dbade", "fixed_data"),
                 ("dbade", "fixed_model"), ("fixed", "random"), ("rule", "fixed")):
        if a in policies and b in policies:
            exploratory.append({**compare(cells, a, b, primary), "role": "keşifsel"})
    gains = [{**compare(cells, a, b, "gain"), "role": "keşifsel (son kazanç)"}
             for a, b in planned]
    expected = len(protocol["policies"]) * len(protocol["conditions"]) * len(protocol["seeds"])
    return {"protocol_id": protocol["protocol_id"], "nominal_budget_seconds": budget,
            "expected_campaigns": expected, "completed_campaigns": len(done),
            "complete": len(done) == expected, "cells": cells, "summary": summary,
            "confirmatory": confirmatory, "exploratory": exploratory, "gain_comparisons": gains,
            "practical_difference": metrics["practical_difference"]}


LABELS = {"fixed": "B0 / E3 sabit sıra", "random": "B1 rastgele", "rule": "B6 kural",
          "fixed_data": "E1 yalnız veri", "fixed_model": "E2 yalnız model",
          "dbade": "B5 / E4 D-BADE", "dbade_noq": "D-BADE (kalite sinyalsiz)",
          "dbade_nocost": "D-BADE (maliyet terimsiz)"}


def _f(value: float | None, digits: int = 3, signed: bool = False) -> str:
    if value is None or value != value:  # None veya NaN
        return "—"
    return f"{value:+.{digits}f}" if signed else f"{value:.{digits}f}"


def _comparison_rows(rows: list[dict[str, Any]], with_holm: bool) -> list[str]:
    head = ("| Karşılaştırma | Rol | Hücre | Ortalama fark | %95 GA | Kazanan / eşit / kaybeden "
            "| p (işaret çevirme) |" + (" p (Holm) |" if with_holm else ""))
    lines = [head, "|---|---|---:|---:|---|---|---:|" + ("---:|" if with_holm else "")]
    for r in rows:
        line = (f"| {LABELS.get(r['a'], r['a'])} − {LABELS.get(r['b'], r['b'])} | {r['role']} | "
                f"{r['n_cells']} | {_f(r['mean_difference'], 4, True)} | "
                f"[{_f(r['ci95'][0], 4, True)}, {_f(r['ci95'][1], 4, True)}] | "
                f"{r['wins']} / {r['ties']} / {r['losses']} | {_f(r['p_sign_flip'])} |")
        lines.append(line + (f" {_f(r['p_holm'])} |" if with_holm else ""))
    return lines


def render_markdown(report: dict[str, Any], confirmation: dict[str, Any] | None,
                    protocol: dict[str, Any]) -> str:
    budget = report["nominal_budget_seconds"]
    lines = [
        "# Sprint 5: Ön Kayıtlı Deney Matrisi Sonuçları",
        "",
        f"- **Protokol:** `{report['protocol_id']}` (dondurulmuş, özet "
        f"`{protocol['frozen']['content_sha256'][:16]}…`) · [DEC-007]"
        "(../decisions/DEC-007-dbade-protocol-preregistration.md)",
        f"- **Kapsam:** {protocol['category']} · {len(protocol['conditions'])} koşul × "
        f"{len(protocol['seeds'])} seed × {len(protocol['policies'])} seçici · "
        f"tamamlanan {report['completed_campaigns']}/{report['expected_campaigns']} kampanya",
        f"- **Bölüm:** arama yalnız `dev_search`; final test kapalı. Nominal bütçe {budget} sn.",
        "- Bu dosya `adapt experiment analyze` ile veri tabanından üretilir; elle düzenlenmez.",
        "",
        "> **Okuma kılavuzu.** `AUC_norm`: nominal maliyete karşı \"o ana kadarki en iyi\" "
        "AUROC eğrisinin alanı (bütçeye bölünmüş); erken ve ucuz kazanç bu değeri yükseltir. "
        f"Pratik anlamlı fark eşiği {report['practical_difference']}. 9 hücre ve 3 seed ile "
        "güçlü genelleme iddiası kurulmaz. Deterministik seçicilerde seed yalnız banka "
        "örneklemesini değiştirir; bağımsız veri tekrarı değildir.",
        "",
        "## 1. Seçici özeti",
        "",
        "| Seçici | Kampanya | AUC_norm (ort. ± ss) | Son AUROC (ort.) | Kazanç (ort.) | "
        "Nominal harcama (sn) | Aday (ort.) | Kabul (ort.) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in report["summary"]:
        lines.append(
            f"| {LABELS.get(row['policy'], row['policy'])} | {row['n']} | "
            f"{_f(row['auc_norm_mean'], 4)} ± {_f(row['auc_norm_sd'], 4)} | "
            f"{_f(row['final_mean'])} | {_f(row['gain_mean'], 3, True)} | "
            f"{_f(row['nominal_spent_mean'], 1)} | {_f(row['candidates_mean'], 1)} | "
            f"{_f(row['accepted_mean'], 1)} |")
    lines += ["", "## 2. Ön kayıtlı karşılaştırmalar (AUC_norm, Holm düzeltmeli)", ""]
    lines += _comparison_rows(report["confirmatory"], True)
    lines += ["", "## 3. Keşifsel karşılaştırmalar (düzeltme yok; hipotez üretir, kanıt değil)",
              "", "### AUC_norm", ""]
    lines += _comparison_rows(report["exploratory"], False)
    lines += ["", "### Son incumbent kazancı (dev_search)", ""]
    lines += _comparison_rows(report["gain_comparisons"], False)
    lines += ["", "## 4. Hücre tablosu", "",
              "| Koşul | Seed | Seçici | Başlangıç | Son | Kazanç | AUC_norm | Nominal (sn) | "
              "Aday / kabul | dev_confirm kazancı | Durma nedeni |",
              "|---|---:|---|---:|---:|---:|---:|---:|---|---:|---|"]
    confirm = (confirmation or {}).get("campaigns", {})
    order = {p: i for i, p in enumerate(protocol["policies"])}
    for cell in sorted(report["cells"], key=lambda c: (c["condition"], c["seed"],
                                                       order.get(c["policy"], 99))):
        gain = confirm.get(cell["campaign_id"], {}).get("confirm_gain")
        lines.append(
            f"| {cell['condition']} | {cell['seed']} | "
            f"{LABELS.get(cell['policy'], cell['policy'])} | {_f(cell['baseline_auroc'])} | "
            f"{_f(cell['final_auroc'])} | {_f(cell['gain'], 3, True)} | "
            f"{_f(cell['auc_norm'], 4)} | {_f(cell['nominal_spent'], 1)} | "
            f"{cell['candidates']} / {cell['accepted']} | {_f(gain, 3, True)} | "
            f"{cell['stop_reason'] or '—'} |")
    if confirmation and confirm:
        pairs = [(c["gain"], confirm[c["campaign_id"]]["confirm_gain"]) for c in report["cells"]
                 if c["campaign_id"] in confirm and c["gain"] > 1e-9
                 and confirm[c["campaign_id"]]["confirm_gain"] is not None]
        same = sum(1 for _, g in pairs if g > 0)
        n = next(iter(confirm.values()))["n"]
        lines += ["", "## 5. dev_confirm doğrulaması (tek seferlik)", "",
                  f"- `dev_confirm` küçüktür ({n} görüntü); yalnız yön kontrolü için kullanılır.",
                  f"- dev_search'te kazanç gösteren {len(pairs)} kampanyanın {same} tanesinde "
                  "dev_confirm kazancı da pozitif; "
                  f"{len(pairs) - same} tanesinde sıfır veya negatif.",
                  f"- Ortalama dev_search kazancı {_f(mean(a for a, _ in pairs), 3, True)}; "
                  f"aynı kampanyalarda ortalama dev_confirm kazancı "
                  f"{_f(mean(b for _, b in pairs), 3, True)}." if pairs else
                  "- Kazanç gösteren kampanya yok."]
    lines += ["", "## Çalıştırılmayanlar", "",
              "| Kod | Neden |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in protocol.get("not_run", {}).items()]
    return "\n".join(lines) + "\n"
