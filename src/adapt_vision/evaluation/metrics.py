"""Anomali tespiti metrikleri (needs §13).

- **AUROC:** Rastgele seçilen bir kusurlu görüntünün skoru, rastgele seçilen bir normal
  görüntünün skorundan hangi olasılıkla büyük? 1,0 = kusursuz sıralama, 0,5 = yazı tura.
  Eşik gerektirmez.
- **AUPRC (ortalama hassasiyet):** Kusurlu örnekleri ne kadar "üstte" topladığımızı ölçer.
  Kusur oranına (prevalans) bağlıdır; bu yüzden prevalans her zaman birlikte raporlanır.
- **Pixel-AUROC:** Aynı soru piksel düzeyinde: kusur maskesindeki pikseller ısı haritasında
  normal piksellerden daha mı sıcak?

Tek sınıflı veride (hepsi normal ya da hepsi kusurlu) bu metrikler **tanımsızdır**; sayı
uydurulmaz, ``None`` ve neden döner (needs §21 "tek sınıfta tanımsız değer açık").
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score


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
