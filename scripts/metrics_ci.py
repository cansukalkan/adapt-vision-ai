# ruff: noqa: E501  (rapor tablolarının metin kalıpları uzun satırlardır)
"""Final sonuçlarına güven aralıkları, MCC ve kesinlik–duyarlılık eğrileri (final yeniden AÇILMADAN).

Model çalıştırılmaz, final görüntüsüne erişilmez. `scripts/extended_metrics.py` ile aynı kayıtlı
final skorları okunur (`docs/results/final_v3_raw.json`, `final_v4_raw.json`, `final_v5_raw.json`) ve
aynı denetim yapılır: dondurulmuş eşikle hesaplanan karışıklık matrisi final kaydıyla birebir
aynı olmalıdır. Eşik geliştirmede (dev_search) seçilmiştir; burada hiçbir şey seçilmez/ayarlanmaz.

Eklenenler:
- **MCC** (Matthews korelasyonu) ve dengeli doğruluk, dondurulmuş eşikte.
- **%95 bootstrap güven aralıkları** (2000 yeniden örnekleme, sabit tohum): ürün içinde sağlam ve
  kusurlu görüntüler ayrı ayrı yeniden örneklenir (tabakalı), böylece sınıf oranı korunur.
  Genel satır: her ürün kendi içinde yeniden örneklenir, sonra AUROC ürün ortalaması (makro),
  dengeli doğruluk/F1/MCC toplanmış karışıklık matrisinden (mikro) hesaplanır.
- **Kesinlik–duyarlılık eğrileri** (15 ürün, küçük çoklu şekil) ve dondurulmuş eşiğin eğri üstündeki yeri.

Sınır: Bootstrap aralığı yalnız görüntü örneklemesinin belirsizliğini gösterir; eşik seçimindeki
ve ürün seçimindeki belirsizliği içermez. Küçük ürünlerde (diş fırçası: 17 görüntü) aralık geniştir.

Çalıştırma:  uv run python scripts/metrics_ci.py
Çıktı:       docs/results/metrics_ci.json, docs/results/metrics_ci.md,
             docs/results/figures/pr_curves.png
"""

from __future__ import annotations

import math
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extended_metrics import FINAL_FILES, NAMES, ROOT, final_image_rows, thresholds  # noqa: E402

from adapt_vision.files import write_json_atomic  # noqa: E402

OUT_JSON = ROOT / "docs" / "results" / "metrics_ci.json"
OUT_MD = ROOT / "docs" / "results" / "metrics_ci.md"
OUT_FIG = ROOT / "docs" / "results" / "figures" / "pr_curves.png"
REPS = 2000
SEED = 20261222


# ---- ölçüler --------------------------------------------------------------------------------
def auroc(y: np.ndarray, s: np.ndarray) -> float:
    """Mann–Whitney (eşitlikler yarım sayılır)."""
    pos, neg = s[y == 1], s[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    diff = pos[:, None] - neg[None, :]
    return float(((diff > 0).sum() + 0.5 * (diff == 0).sum()) / diff.size)


def confusion(y: np.ndarray, s: np.ndarray, thr: float) -> dict[str, int]:
    pred = s >= thr
    return {"tp": int((pred & (y == 1)).sum()), "fp": int((pred & (y == 0)).sum()),
            "tn": int((~pred & (y == 0)).sum()), "fn": int((~pred & (y == 1)).sum())}


def from_confusion(c: dict[str, int]) -> dict[str, float]:
    tp, fp, tn, fn = c["tp"], c["fp"], c["tn"], c["fn"]
    rec = tp / (tp + fn) if tp + fn else float("nan")
    spec = tn / (tn + fp) if tn + fp else float("nan")
    prec = tp / (tp + fp) if tp + fp else float("nan")
    f1 = 2 * prec * rec / (prec + rec) if tp else 0.0
    den = math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    mcc = (tp * tn - fp * fn) / den if den else 0.0
    return {"balanced_accuracy": (rec + spec) / 2, "f1": f1, "mcc": mcc, "precision": prec,
            "recall": rec, "specificity": spec}


def ci(values: list[float]) -> list[float]:
    arr = np.asarray([v for v in values if not math.isnan(v)])
    return [float(np.percentile(arr, 2.5)), float(np.percentile(arr, 97.5))]


# ---- veri -----------------------------------------------------------------------------------
def load() -> list[dict]:
    """Kayıtlı final skorları (extended_metrics ile aynı doğrulamadan geçer)."""
    import json

    thr = thresholds()
    verified = {r["category"] for r in final_image_rows(thr)}  # matris denetimi burada yapılır
    out = []
    for file in FINAL_FILES:
        for item in json.loads(file.read_text(encoding="utf-8"))["items"]:
            if item["model"] != "pc256" or item["category"] not in verified:
                continue
            out.append({"category": item["category"], "threshold": thr[item["category"]],
                        "y": np.array([int(x["y"]) for x in item["scores"]]),
                        "s": np.array([float(x["s"]) for x in item["scores"]])})
    return sorted(out, key=lambda r: NAMES[r["category"]])


def resample(rng: np.random.Generator, y: np.ndarray) -> np.ndarray:
    idx = []
    for label in (0, 1):
        members = np.flatnonzero(y == label)
        idx.append(rng.choice(members, size=len(members), replace=True))
    return np.concatenate(idx)


def analyse(rows: list[dict]) -> dict:
    rng = np.random.default_rng(SEED)
    per = []
    boot_idx = [[resample(rng, r["y"]) for _ in range(REPS)] for r in rows]
    for r, idxs in zip(rows, boot_idx, strict=True):
        point_c = confusion(r["y"], r["s"], r["threshold"])
        point = from_confusion(point_c) | {"auroc": auroc(r["y"], r["s"])}
        reps = {"auroc": [], "balanced_accuracy": [], "f1": [], "mcc": []}
        for idx in idxs:
            y, s = r["y"][idx], r["s"][idx]
            m = from_confusion(confusion(y, s, r["threshold"]))
            reps["auroc"].append(auroc(y, s))
            for k in ("balanced_accuracy", "f1", "mcc"):
                reps[k].append(m[k])
        per.append({"category": r["category"], "n": int(len(r["y"])),
                    "n_anomalous": int(r["y"].sum()), "threshold": r["threshold"],
                    "confusion": point_c, "point": point,
                    "ci95": {k: ci(v) for k, v in reps.items()}})
    # genel: aynı yeniden örneklemelerden (ürün içinde) makro AUROC ve mikro matris
    totals = {"auroc_macro": [], "balanced_accuracy_macro": [], "balanced_accuracy": [], "f1": [],
              "mcc": []}
    for b in range(REPS):
        aucs, bas, tot = [], [], {"tp": 0, "fp": 0, "tn": 0, "fn": 0}
        for r, idxs in zip(rows, boot_idx, strict=True):
            y, s = r["y"][idxs[b]], r["s"][idxs[b]]
            aucs.append(auroc(y, s))
            cell = confusion(y, s, r["threshold"])
            bas.append(from_confusion(cell)["balanced_accuracy"])
            for k, v in cell.items():
                tot[k] += v
        m = from_confusion(tot)
        totals["auroc_macro"].append(float(np.mean(aucs)))
        totals["balanced_accuracy_macro"].append(float(np.mean(bas)))
        for k in ("balanced_accuracy", "f1", "mcc"):
            totals[k].append(m[k])
    point_tot = {"tp": 0, "fp": 0, "tn": 0, "fn": 0}
    for p in per:
        for k, v in p["confusion"].items():
            point_tot[k] += v
    overall = {"n": sum(p["n"] for p in per), "confusion": point_tot,
               "point": from_confusion(point_tot)
               | {"auroc_macro": float(np.mean([p["point"]["auroc"] for p in per])),
                  "balanced_accuracy_macro": float(np.mean([p["point"]["balanced_accuracy"]
                                                            for p in per]))},
               "ci95": {k: ci(v) for k, v in totals.items()}}
    return {"generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "source": [f.name for f in FINAL_FILES], "reps": REPS, "seed": SEED,
            "final_reopened": False, "per_category": per, "overall": overall}


# ---- PR eğrileri ----------------------------------------------------------------------------
def pr_points(y: np.ndarray, s: np.ndarray) -> tuple[list[tuple[float, float]], float]:
    order = np.argsort(-s)
    y_sorted = y[order]
    tp = np.cumsum(y_sorted)
    fp = np.cumsum(1 - y_sorted)
    recall = tp / max(1, y.sum())
    precision = tp / np.maximum(1, tp + fp)
    points = [(0.0, 1.0)] + list(zip(recall.tolist(), precision.tolist(), strict=True))
    return points, float(y.mean())


def _font(size: int):
    for name in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def draw(rows: list[dict], per: list[dict]) -> None:
    cols, cell_w, cell_h, pad = 5, 300, 250, 44
    n_rows = math.ceil(len(rows) / cols)
    width, height = cols * cell_w, n_rows * cell_h + 70
    img = Image.new("RGB", (width, height), "white")
    d = ImageDraw.Draw(img)
    title, small, tiny = _font(22), _font(15), _font(12)
    d.text((16, 14), "Kesinlik–duyarlılık eğrileri (final, kayıtlı skorlar; nokta = dondurulmuş eşik)",
           fill=(30, 30, 30), font=title)
    line, mark, base = (37, 99, 235), (220, 38, 38), (180, 180, 180)
    for i, (r, p) in enumerate(zip(rows, per, strict=True)):
        ox, oy = (i % cols) * cell_w, 60 + (i // cols) * cell_h
        x0, y0, x1, y1 = ox + pad, oy + 30, ox + cell_w - 16, oy + cell_h - 34
        d.rectangle([x0, y0, x1, y1], outline=(200, 200, 200))
        points, prevalence = pr_points(r["y"], r["s"])

        def xy(rc, pr, x0=x0, y0=y0, x1=x1, y1=y1):
            return x0 + rc * (x1 - x0), y1 - pr * (y1 - y0)

        by = xy(0, prevalence)[1]
        d.line([x0, by, x1, by], fill=base, width=1)  # rastgele tahmin düzeyi
        d.line([xy(rc, pr) for rc, pr in points], fill=line, width=2)
        cm = p["point"]
        mx, my = xy(cm["recall"], cm["precision"] if not math.isnan(cm["precision"]) else 0)
        d.ellipse([mx - 5, my - 5, mx + 5, my + 5], fill=mark)
        d.text((x0, oy + 6), f"{NAMES[r['category']]}  AUROC {fmt(p['point']['auroc'])}",
               fill=(30, 30, 30), font=small)
        d.text((x0, y1 + 6), "duyarlılık →", fill=(110, 110, 110), font=tiny)
        d.text((ox + 2, (y0 + y1) / 2 + 14), "kesinlik", fill=(110, 110, 110), font=tiny)
        for v in (0.5, 1.0):
            d.text((ox + 14, xy(0, v)[1] - 7), f"{v:.1f}".replace(".", ","), fill=(140, 140, 140), font=tiny)
    OUT_FIG.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT_FIG)


# ---- rapor ----------------------------------------------------------------------------------
def fmt(v: float, digits: int = 3) -> str:
    return "—" if v is None or math.isnan(v) else f"{v:.{digits}f}".replace(".", ",")


def rng_txt(pair: list[float]) -> str:
    return f"[{fmt(pair[0])}; {fmt(pair[1])}]"


def render(state: dict) -> None:
    lines = [
        "# Final Sonuçları: Güven Aralıkları, MCC ve Kesinlik–Duyarlılık Eğrileri", "",
        f"Güncelleme: {state['generated_at']}. Üreten: `scripts/metrics_ci.py`.", "",
        "> **Final yeniden açılmadı.** Model çalıştırılmadı, final görüntüsüne erişilmedi. Kayıtlı final "
        "skorları okundu; dondurulmuş eşikle hesaplanan karışıklık matrisleri final kayıtlarıyla birebir "
        "karşılaştırıldı (15/15 aynı). Eşik geliştirmede (dev_search) seçilmiştir; burada hiçbir şey ayarlanmadı.", "",
        f"**Yöntem.** %95 güven aralığı, {state['reps']} tabakalı bootstrap yeniden örneklemesiyle (sabit tohum "
        f"{state['seed']}): her üründe sağlam ve kusurlu görüntüler ayrı ayrı yeniden örneklenir. Genel satırda "
        "aynı yeniden örneklemelerden AUROC ürün ortalaması (makro), dengeli doğruluk / F1 / MCC ise toplanmış "
        "karışıklık matrisinden (mikro) hesaplanır.", "",
        "**MCC** (Matthews korelasyon katsayısı): −1 ile +1 arası; dört hücrenin (TP, FP, TN, FN) hepsini "
        "hesaba katar, sınıflar dengesizken doğruluktan daha güvenilir bir özettir. 1 = kusursuz, 0 = rastgele.", "",
        "## 1. Genel (15 ürün, 688 final görüntüsü)", "",
        "| Ölçü | Değer | %95 güven aralığı |", "|---|---:|---|",
    ]
    o = state["overall"]
    for key, label in (("auroc_macro", "AUROC (ürün ortalaması)"),
                       ("balanced_accuracy_macro", "Dengeli doğruluk (ürün ortalaması; model kartındaki sayı)"),
                       ("balanced_accuracy", "Dengeli doğruluk (bütün görüntüler toplanarak)"),
                       ("f1", "F1"), ("mcc", "MCC")):
        lines.append(f"| {label} | {fmt(o['point'][key])} | {rng_txt(o['ci95'][key])} |")
    lines += ["", "## 2. Ürün bazında (dondurulmuş eşik)", "",
              "| Ürün | Görüntü (kusurlu) | AUROC [%95 GA] | Dengeli doğruluk [%95 GA] | F1 [%95 GA] | MCC [%95 GA] |",
              "|---|---:|---|---|---|---|"]
    for p in state["per_category"]:
        pt, c = p["point"], p["ci95"]
        lines.append(f"| {NAMES[p['category']]} | {p['n']} ({p['n_anomalous']}) | {fmt(pt['auroc'])} {rng_txt(c['auroc'])} | "
                     f"{fmt(pt['balanced_accuracy'])} {rng_txt(c['balanced_accuracy'])} | {fmt(pt['f1'])} {rng_txt(c['f1'])} | "
                     f"{fmt(pt['mcc'])} {rng_txt(c['mcc'])} |")
    weakest = sorted(state["per_category"], key=lambda p: p["point"]["mcc"])[:3]
    lines += ["", "## 3. Okuma", "",
              "- En zayıf üç ürün (MCC'ye göre): " + ", ".join(
                  f"{NAMES[p['category']]} ({fmt(p['point']['mcc'])})" for p in weakest) + ". "
              "Diş fırçasında aralık çok geniştir: yalnız 17 final görüntüsü vardır; bu ürünün sonucu "
              "tek başına güçlü bir yargıya dayanak olamaz.",
              "- AUROC aralıkları dar, eşikli ölçülerin (dengeli doğruluk, MCC) aralıkları daha geniştir: "
              "sıralama iyi, ama tek bir eşikteki karar az sayıda sınır görüntüsüne duyarlıdır. Sınıra yakın "
              "vakaların insana yönlendirilmesi (R1d) bu nedenle vardır.",
              "- Bu aralıklar yalnız görüntü örneklemesinin belirsizliğini içerir; eşik seçimi ve ürün seçimi "
              "belirsizliği dahil değildir.", "",
              "## 4. Kesinlik–duyarlılık eğrileri", "",
              "![Kesinlik–duyarlılık eğrileri](figures/pr_curves.png)", "",
              "Mavi çizgi eğri, kırmızı nokta dondurulmuş eşikteki çalışma noktası, gri çizgi rastgele tahmin "
              "düzeyidir (kusurlu oranı). Nokta eğrinin sağ üst köşesine ne kadar yakınsa eşik o kadar iyi yerleşmiştir.", ""]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    rows = load()
    state = analyse(rows)
    write_json_atomic(state, OUT_JSON)
    render(state)
    draw(rows, state["per_category"])
    o = state["overall"]
    print(f"AUROC {o['point']['auroc_macro']:.3f} {o['ci95']['auroc_macro']} · "
          f"MCC {o['point']['mcc']:.3f} {o['ci95']['mcc']} · ürün {len(rows)}")


if __name__ == "__main__":
    main()
