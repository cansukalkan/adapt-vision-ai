"""Anomali tespiti metrikleri (needs §13).

- **AUROC:** Rastgele seçilen bir kusurlu görüntünün skoru, rastgele seçilen bir normal
  görüntünün skorundan hangi olasılıkla büyük? 1,0 = kusursuz sıralama, 0,5 = yazı tura.
  Eşik gerektirmez.
- **AUPRC (ortalama hassasiyet):** Kusurlu örnekleri ne kadar "üstte" topladığımızı ölçer.
  Kusur oranına (prevalans) bağlıdır; bu yüzden prevalans her zaman birlikte raporlanır.
- **Pixel-AUROC:** Aynı soru piksel düzeyinde: kusur maskesindeki pikseller ısı haritasında
  normal piksellerden daha mı sıcak?
- **Eşikteki ölçüler:** Dondurulmuş eşikte karışıklık matrisi (TP/FP/TN/FN), kesinlik,
  duyarlılık, özgüllük, F1. Eşik ölçülen veride seçilmez.
- **F1-max:** Eşikten bağımsız üst sınır (literatürdeki I-F1max / P-F1max).
- **AUPRO:** Kusur bölgesi başına örtüşme eğrisinin FPR ≤ 0,3 aralığındaki normalize alanı.

Tek sınıflı veride (hepsi normal ya da hepsi kusurlu) bu metrikler **tanımsızdır**; sayı
uydurulmaz, ``None`` ve neden döner (needs §21 "tek sınıfta tanımsız değer açık").
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np
from sklearn.metrics import average_precision_score, precision_recall_curve, roc_auc_score


def image_metrics(labels: Sequence[int], scores: Sequence[float]) -> dict[str, Any]:
    y = np.asarray(labels, dtype=int)
    s = np.asarray(scores, dtype=float)
    if y.shape != s.shape:
        raise ValueError("Etiket ve skor sayısı aynı olmalı.")
    n_anomalous = int(y.sum())
    result: dict[str, Any] = {
        "n": int(len(y)), "n_anomalous": n_anomalous, "n_normal": int(len(y) - n_anomalous),
        "prevalence": round(n_anomalous / len(y), 4) if len(y) else None,
        "auroc": None, "auprc": None, "undefined_reason": None,
    }
    if n_anomalous == 0 or n_anomalous == len(y):
        result["undefined_reason"] = "tek sınıf var; AUROC/AUPRC tanımsız"
        return result
    result["auroc"] = float(roc_auc_score(y, s))
    result["auprc"] = float(average_precision_score(y, s))
    return result


def bootstrap_auroc_ci(labels: Sequence[int], scores: Sequence[float], resamples: int = 2000,
                       seed: int = 20261116, level: float = 0.95) -> dict[str, Any]:
    """AUROC için yüzde 95 bootstrap güven aralığı.

    Her yeniden örneklemede normal ve kusurlu görüntüler **ayrı ayrı** yerine koyarak çekilir
    (katmanlı bootstrap); böylece her örneklemde iki sınıf da bulunur. Birim görüntüdür:
    split'te birebir aynı görüntü grubu bulunmadığı için grup = görüntü (needs §13).
    """
    y = np.asarray(labels, dtype=int)
    s = np.asarray(scores, dtype=float)
    positives, negatives = s[y == 1], s[y == 0]
    if len(positives) == 0 or len(negatives) == 0:
        return {"low": None, "high": None, "resamples": 0, "undefined_reason": "tek sınıf"}
    rng = np.random.default_rng(seed)
    values = np.empty(resamples)
    for i in range(resamples):
        pos = rng.choice(positives, len(positives), replace=True)
        neg = rng.choice(negatives, len(negatives), replace=True)
        greater = (pos[:, None] > neg[None, :]).mean()
        ties = (pos[:, None] == neg[None, :]).mean()
        values[i] = greater + 0.5 * ties
    alpha = (1 - level) / 2
    return {"low": float(np.quantile(values, alpha)), "high": float(np.quantile(values, 1 - alpha)),
            "resamples": resamples, "level": level, "undefined_reason": None}


def threshold_metrics(labels: Sequence[int], scores: Sequence[float],
                      threshold: float) -> dict[str, Any]:
    """Sabit bir eşikte (skor ≥ eşik → kusurlu) karışıklık matrisi ve ondan türeyen ölçüler.

    Eşik dışarıdan verilir (geliştirmede seçilip dondurulmuş); burada seçilmez.
    """
    y = np.asarray(labels, dtype=int)
    pred = (np.asarray(scores, dtype=float) >= threshold).astype(int)
    tp = int(((pred == 1) & (y == 1)).sum())
    fp = int(((pred == 1) & (y == 0)).sum())
    tn = int(((pred == 0) & (y == 0)).sum())
    fn = int(((pred == 0) & (y == 1)).sum())

    def ratio(a: int, b: int) -> float | None:
        return a / b if b else None

    precision, recall, specificity = ratio(tp, tp + fp), ratio(tp, tp + fn), ratio(tn, tn + fp)
    f1 = (2 * precision * recall / (precision + recall)
          if precision is not None and recall is not None and precision + recall > 0 else None)
    balanced = ((recall + specificity) / 2
                if recall is not None and specificity is not None else None)
    return {"threshold": float(threshold), "n": int(len(y)),
            "confusion": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
            "precision": precision, "recall": recall, "specificity": specificity, "f1": f1,
            "accuracy": ratio(tp + tn, len(y)), "balanced_accuracy": balanced}


def f1_max(labels: Sequence[int], scores: Sequence[float]) -> dict[str, Any]:
    """Eşikten bağımsız F1-max: bütün eşikler arasında ulaşılabilen en yüksek F1.

    Eşik ölçülen verinin kendisinde seçildiği için bu bir **üst sınırdır**, karar eşiği değildir
    (literatürde I-F1max / P-F1max olarak raporlanır).
    """
    y = np.asarray(labels, dtype=int)
    s = np.asarray(scores, dtype=float)
    if y.sum() == 0 or y.sum() == len(y):
        return {"f1_max": None, "threshold": None,
                "undefined_reason": "tek sınıf var; F1-max tanımsız"}
    precision, recall, thresholds = precision_recall_curve(y, s)
    p, r = precision[:-1], recall[:-1]
    f1 = np.where(p + r > 0, 2 * p * r / np.maximum(p + r, 1e-12), 0.0)
    best = int(np.argmax(f1))
    return {"f1_max": float(f1[best]), "threshold": float(thresholds[best]),
            "undefined_reason": None}


def aupro(masks: Sequence[np.ndarray], maps: Sequence[np.ndarray], fpr_limit: float = 0.3,
          steps: int = 301) -> float | None:
    """AUPRO (Bergmann vd., MVTec AD): bölge başına örtüşme (PRO) eğrisinin, piksel yanlış
    pozitif oranı 0 – ``fpr_limit`` aralığındaki alanı, aralık genişliğine bölünmüş hâli (0–1).

    Her bağlı kusur bölgesi (8-komşuluk) eşit ağırlıklıdır: büyük kusur küçük kusuru bastırmaz.
    Eşikler normal piksellerin dağılımından seçilir; böylece FPR ekseni tam ``fpr_limit``'e kadar
    düzgün örneklenir.
    """
    from scipy.ndimage import label as connected_components

    normal_scores, regions = [], []
    structure = np.ones((3, 3), dtype=int)
    for mask, heat in zip(masks, maps, strict=True):
        m = np.asarray(mask) > 0
        h = np.asarray(heat, dtype=float)
        normal_scores.append(h[~m])
        labelled, count = connected_components(m, structure=structure)
        for k in range(1, count + 1):
            regions.append(np.sort(h[labelled == k]))
    normal = np.concatenate(normal_scores) if normal_scores else np.array([])
    if not regions or normal.size == 0:
        return None
    fprs = np.linspace(0.0, fpr_limit, steps)
    thresholds = np.quantile(normal, 1.0 - fprs)  # FPR(t) ≈ fpr: normal piksellerin bu kadarı ≥ t
    pro = np.zeros_like(fprs)
    for region in regions:
        above = region.size - np.searchsorted(region, thresholds, side="left")
        pro += above / region.size
    pro /= len(regions)
    return float(np.trapezoid(pro, fprs) / fpr_limit)


def pixel_metrics(masks: Sequence[np.ndarray], maps: Sequence[np.ndarray]) -> dict[str, Any]:
    """Piksel düzeyi: P-AUROC, P-AP (AUPR), P-F1max ve AUPRO (FPR ≤ 0,3)."""
    base = pixel_auroc(masks, maps)
    result = {**base, "pixel_ap": None, "pixel_f1_max": None, "aupro_0_3": None}
    if base["pixel_auroc"] is None:
        return result
    y = np.concatenate([(np.asarray(m) > 0).ravel() for m in masks]).astype(int)
    s = np.concatenate([np.asarray(h, dtype=float).ravel() for h in maps])
    result["pixel_ap"] = float(average_precision_score(y, s))
    result["pixel_f1_max"] = f1_max(y, s)["f1_max"]
    result["aupro_0_3"] = aupro(masks, maps)
    return result


def pixel_auroc(masks: Sequence[np.ndarray], maps: Sequence[np.ndarray]) -> dict[str, Any]:
    """Maskeler ve ısı haritaları aynı boyutta olmalıdır. Maskesiz kusurlu görüntü verilmez
    (needs §5.2: eksik maske normal maske değildir)."""
    flat_masks, flat_maps = [], []
    for mask, heat in zip(masks, maps, strict=True):
        if mask.shape != heat.shape:
            raise ValueError(f"Maske {mask.shape} ve harita {heat.shape} boyutu farklı.")
        flat_masks.append((np.asarray(mask) > 0).ravel())
        flat_maps.append(np.asarray(heat, dtype=float).ravel())
    y = np.concatenate(flat_masks) if flat_masks else np.array([], dtype=bool)
    s = np.concatenate(flat_maps) if flat_maps else np.array([])
    positive = int(y.sum())
    result: dict[str, Any] = {"pixels": int(len(y)), "anomalous_pixels": positive,
                              "pixel_auroc": None, "undefined_reason": None}
    if positive == 0 or positive == len(y):
        result["undefined_reason"] = "tek sınıf piksel var; pixel-AUROC tanımsız"
        return result
    result["pixel_auroc"] = float(roc_auc_score(y, s))
    return result
