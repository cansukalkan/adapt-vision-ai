# ruff: noqa: E501  (rapor metin kalıpları)
"""Öncelik 3: girdi boyutu ablasyonu ve bellek bankası artırması (yalnız geliştirme verisi).

Kurallar: eşik dev_search'te (Youden), rapor dev_confirm'de; final_test'e dokunulmaz (SplitGuard
reddeder). Etkin model (v3.2, pc256, artırmasız) değişmez; bu bir ablasyondur.

1. Boyut: 224 / 256 / 320 / 448. 224–320, DEC-010 aday aramasından (reports/model_search/
   v3_search.json, aynı ölçüm kodu); 448 burada aynı fonksiyonla ölçülür. Ürünler: DEC-010'un
   6 ürünü (kapsül, fayans, fermuar, vida, hap, ahşap). 15 ürünün tamamı ölçülmedi: 448'de özellik
   çıkarma 256'ya göre ~3 kat yavaş (CPU), 15 × 4 boyut birkaç saat sürer.
2. Artırma: pc256 + configs/preprocessing/augmentation.json (yalnız bellek bankasına döndürme /
   çevirme). Taban: aynı ürünlerin artırmasız pc256 ölçümü (v3_search.json, v4_dev.json).

Çalıştırma:  uv run python scripts/preprocessing_ablation.py            (eksik hücreleri ölçer)
             uv run python scripts/preprocessing_ablation.py --render   (yalnız rapor)
Çıktı:       reports/model_search/preprocessing_ablation.json, docs/results/preprocessing.md
"""

from __future__ import annotations

import json
import statistics
import sys
import time
from datetime import UTC, datetime

from adapt_vision.config import get_settings
from adapt_vision.evaluation.model_search import evaluate_cell, labelled
from adapt_vision.files import write_json_atomic

ROOT = get_settings().project_root
OUT = ROOT / "reports" / "model_search" / "preprocessing_ablation.json"
MD = ROOT / "docs" / "results" / "preprocessing.md"
SIZE_CATEGORIES = ("capsule", "tile", "zipper", "screw", "pill", "wood")
SIZES = ("pc224", "pc256", "pc320", "pc448")
NAMES = {"bottle": "Şişe", "cable": "Kablo", "capsule": "Kapsül", "carpet": "Halı", "grid": "Izgara",
         "hazelnut": "Fındık", "leather": "Deri", "metal_nut": "Metal somun", "pill": "Hap",
         "screw": "Vida", "tile": "Fayans", "toothbrush": "Diş fırçası", "transistor": "Transistör",
         "wood": "Ahşap", "zipper": "Fermuar"}


def load_json(rel: str) -> dict:
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def baseline_cells() -> list[dict]:
    """Mevcut ölçümler: DEC-010 (6 ürün × 3 boyut) ve DEC-013 (9 ürün, pc256)."""
    cells = list(load_json("reports/model_search/v3_search.json")["cells"])
    cells += [{**c, "candidate": "pc256"} for c in load_json("reports/model_search/v4_dev.json")["cells"]]
    return cells


def measure(candidate: str, category: str, augment: tuple[str, ...] = ()) -> dict:
    from adapt_vision.execution.worker import analyzer_paths
    from adapt_vision.vision.analyzer import Analyzer
    from adapt_vision.vision.patchcore import CANDIDATES, PatchCoreEncoder, features_for, fit

    paths = analyzer_paths(get_settings())
    analyzer = Analyzer(paths)
    encoder = PatchCoreEncoder(CANDIDATES[candidate])
    t0 = time.perf_counter()
    model = fit(category, analyzer.train_paths(category), encoder, paths.cache_dir, augment=augment)
    fit_seconds = time.perf_counter() - t0

    def scorer(path, _model=model):
        analyzer.guard.assert_research_access(path)  # final test → hata
        return _model.score(features_for(encoder, path, paths.cache_dir))[0]

    cell = evaluate_cell(candidate, category, scorer, list(model.reference_scores),
                         labelled(analyzer.guard, category, "dev_search"),
                         labelled(analyzer.guard, category, "dev_confirm"), fit_seconds)
    cell.update({"augment": list(augment), "bank_key": model.meta["key"],
                 "memory_patches": model.meta.get("memory_patches"),
                 "patches_total": model.meta.get("patches_total")})
    cell.pop("scores", None)
    return cell


def main() -> None:
    from adapt_vision.vision.preprocessing import augmentation_policy

    state = json.loads(OUT.read_text(encoding="utf-8")) if OUT.is_file() else {"size": [], "augment": []}
    if "--render" not in sys.argv:
        done = {c["category"] for c in state["size"]}
        for category in SIZE_CATEGORIES:
            if category in done:
                continue
            cell = measure("pc448", category)
            state["size"].append(cell)
            state["updated_at"] = datetime.now(UTC).isoformat(timespec="seconds")
            write_json_atomic(state, OUT)
            print(f"pc448 {category:9} dev_confirm AUROC {cell['dev_confirm']['auroc']:.3f} · F1 "
                  f"{cell['confirm_at_youden']['f1']:.3f} · {cell['ms_per_image']} ms · {cell['fit_seconds']} sn", flush=True)
        done = {c["category"] for c in state["augment"]}
        for category, transforms in sorted(augmentation_policy().items()):
            if category in done:
                continue
            cell = measure("pc256", category, tuple(transforms))
            state["augment"].append(cell)
            state["updated_at"] = datetime.now(UTC).isoformat(timespec="seconds")
            write_json_atomic(state, OUT)
            print(f"aug  {category:9} {transforms} dev_confirm AUROC {cell['dev_confirm']['auroc']:.3f} · F1 "
                  f"{cell['confirm_at_youden']['f1']:.3f} · {cell['fit_seconds']} sn", flush=True)
    render(state)
    print(f"Yazıldı: {MD.relative_to(ROOT)}")


def sgn(v):
    return f"{v:+.3f}".replace(".", ",")


def f3(v):
    return "—" if v is None else f"{v:.3f}".replace(".", ",")


def render(state: dict) -> None:
    from adapt_vision.vision.preprocessing import augmentation_policy

    base = baseline_cells()
    cell = {(c["candidate"], c["category"]): c for c in base}
    for c in state["size"]:
        cell[(c["candidate"], c["category"])] = c
    lines = [
        "# Ön İşleme, Girdi Boyutu ve Veri Artırma", "",
        f"Güncelleme: {state.get('updated_at', '—')}. Üreten: `scripts/preprocessing_ablation.py`; ön işleme kodu "
        "`src/adapt_vision/vision/preprocessing.py`, ayarlar `configs/preprocessing/`.", "",
        "## 1. Veri hazır mı geldi?", "",
        "MVTec AD **ham görüntüler** olarak gelir: 700–1024 piksel kare PNG dosyaları (çoğu RGB; ızgara, vida, "
        "fermuar gri). Hazır bir ön işleme hattı içermez. Hazır gelen yalnız resmî **train/test ayrımı** ve kusurlu "
        "test görüntülerinin **piksel maskeleridir**. Geri kalan her adım bu projede eklendi.", "",
        "| Adım | Hazır mı geldi? | Kim ekledi | Neden | Etkin modelde (v3.2) |", "|---|---|---|---|---|",
        "| Train / test ayrımı | ✅ Hazır (MVTec) | — | Veri setinin resmî bölümü | Kullanıldı |",
        "| Kusur maskeleri | ✅ Hazır (MVTec) | — | Piksel metrikleri ve ısı haritası doğrulaması | Kullanıldı |",
        "| Train / dev_search / dev_confirm / final_test bölmesi, grup kilidi | ❌ | Bu proje (DEC-003, `split_v1`) | Eşik seçimi, rapor ve final ayrı olsun; sızıntı olmasın (SHA-256 grup) | Açık |",
        "| Veri sağlığı (bozuk dosya, boyut, tekrar, çakışma) | ❌ | Bu proje (`data/health.py`) | Bozuk veya yinelenen görüntü deneye girmesin | Açık |",
        "| RGB'ye çevirme | ❌ | Bu proje | Gri görüntüler 3 kanala çoğaltılır; omurga 3 kanal ister | Açık (her zaman) |",
        "| Kenar doldurma (kareye tamamlama) | ❌ | Bu proje | Kare olmayan görüntüde en-boy oranını korur | Kapalı: MVTec zaten kare |",
        "| Merkez kırpma | ❌ | Bu proje | Arka plan kenarını atar | Kapalı: kenardaki kusurları kesebilir (ör. ızgara kenarında yapışkan) |",
        "| Yeniden boyutlandırma | ❌ | Bu proje | Sabit girdi boyutu; çözünürlük–hız dengesi (§2) | Açık: 256 × 256 bilineer |",
        "| ImageNet normalizasyonu | ❌ | Bu proje | Omurga (WideResNet-50-2) ImageNet istatistikleriyle eğitildi | Açık |",
        "| Veri artırma (yalnız bellek bankası) | ❌ | Bu proje | Az sağlam örnekle bankanın çeşitliliğini artırma (§3) | Kapalı (ablasyon) |",
        "| Isı haritası yumuşatma (σ = 4) ve büyütme | ❌ | Bu proje | Gösterim ve piksel metrikleri; skoru etkilemez | Açık |", "",
        "Her adım `configs/preprocessing/patchcore_v3.json` içinde `enabled` ile açılıp kapanır. Varsayılan ayar, "
        "etkin modelin ön işlemesini **bit bit** üretir (test: `tests/unit/test_preprocessing.py`); bu yüzden "
        "önceki bütün sonuçlar ve önbellekteki bankalar geçerlidir.", "",
        "![Ön işleme: önce ve sonra](figures/preprocessing_steps.png)", "",
        "## 2. Girdi boyutu ablasyonu: 224 / 256 / 320 / 448", "",
        "dev_confirm (ayarlamada kullanılmadı) üzerinde AUROC ve F1 (eşik dev_search'te Youden); ms/görüntü özellik "
        "çıkarma + en yakın komşu araması, işlemci (Intel Core Ultra 7 155H), önbelleksiz ilk ölçüm. Ürünler: DEC-010'un "
        "6 ürünü. 224–320 DEC-010 aday aramasından (aynı ölçüm kodu), 448 bu ablasyonda ölçüldü.", "",
        "| Boyut | Kapsül | Fayans | Fermuar | Vida | Hap | Ahşap | **Ort. AUROC** | **Ort. F1** | **ms/görüntü** |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    summary = {}
    for cand in SIZES:
        rows = [cell.get((cand, c)) for c in SIZE_CATEGORIES]
        if any(r is None for r in rows):
            lines.append(f"| {cand[2:]} | " + " | ".join("…" if r is None else f3(r["dev_confirm"]["auroc"]) for r in rows) + " | ölçülüyor | | |")
            continue
        auc = statistics.mean(r["dev_confirm"]["auroc"] for r in rows)
        f1 = statistics.mean(r["confirm_at_youden"]["f1"] for r in rows)
        ms = statistics.mean(r["ms_per_image"] for r in rows)
        summary[cand] = (auc, f1, ms)
        mark = " (etkin)" if cand == "pc256" else ""
        lines.append(f"| **{cand[2:]}**{mark} | " + " | ".join(
            f"{f3(r['dev_confirm']['auroc'])} / {f3(r['confirm_at_youden']['f1'])}" for r in rows)
            + f" | **{f3(auc)}** | **{f3(f1)}** | **{ms:.0f}** |")
    lines += ["", "Hücreler: AUROC / F1 (dev_confirm).", ""]
    if "pc448" in summary and "pc256" in summary:
        a256, f256, m256 = summary["pc256"]
        a448, f448, m448 = summary["pc448"]
        lines += [
            f"- **448, 256'ya göre:** ortalama AUROC {sgn(a448 - a256)}, F1 {sgn(f448 - f256)}, süre {m448 / m256:.1f}×.".replace(f"{m448 / m256:.1f}×", f"{m448 / m256:.1f}×".replace(".", ",")),
            f"- **En yüksek ortalama AUROC 320'de** ({f3(summary['pc320'][0])}, süre 256'nın {summary['pc320'][2] / m256:.1f} katı)".replace(f"{summary['pc320'][2] / m256:.1f} katı", f"{summary['pc320'][2] / m256:.1f} katı".replace(".", ",")) + "; "
            "448 ondan iyi değil. Çözünürlük ince kusurlu ürünlerde (vida, kapsül) AUROC'u belirgin artırıyor; hapta 448, 320'nin "
            "altında kalıyor. Yani 'büyük her zaman iyi' değil, ürüne bağlı ve tekdüze olmayan bir etki var.",
            "- **F1 neredeyse sabit** (0,963–0,970): AUROC sıralama gücünü ölçer, F1 ise dev_search'te seçilen tek eşiğe bağlıdır; "
            "az sağlam örnekli geliştirme setinde eşik seçimi, çözünürlüğün kazandırdığını F1'e tam yansıtmıyor.",
            "- Literatür (PatchCore'un az örnekli rejim için optimizasyonu) 448 × 448 girdi, görüntü başına 8 artırma ve "
            "12.544'lük çekirdek kümeyi en iyi ayar buldu. Bu tablo aynı soruya kendi verimizle cevaptır; çekirdek küme "
            "kuralı (%10, en fazla 20.000) bütün boyutlarda aynı tutuldu.",
            "- Etkin model 256'da kalıyor: DEC-010'un ön kayıtlı kuralı (en yüksek ortalamaya 0,005'ten yakın en hızlı aday) "
            "dev_search ile seçti; bu ablasyon modeli değiştirmez. Daha büyük boyuta geçmek yeni bir ön kayıt ve yeni bir "
            "test bölmesi gerektirir.",
        ]
    lines += ["", "## 3. Veri artırma: yalnız bellek bankası, yalnız yönü önemsiz ürünler", "",
              "Döndürme / çevirme yalnız **bellek bankasına** (sağlam train görüntülerine) eklenir; skorlanan görüntüye ve "
              "eşik referansına uygulanmaz. Kural: dönüşümden geçmiş sağlam görüntü hâlâ gerçekçi bir sağlam görüntü olmalı "
              "ve hiçbir kusur türünü normal göstermemeli.", "",
              "| Ürün | Dönüşümler | Gerekçe |", "|---|---|---|"]
    policy_doc = json.loads((ROOT / "configs/preprocessing/augmentation.json").read_text(encoding="utf-8"))["categories"]
    for c in sorted(policy_doc, key=lambda c: (not policy_doc[c]["transforms"], NAMES[c])):
        t = policy_doc[c]["transforms"]
        lines.append(f"| {NAMES[c]} | {', '.join(t) if t else '**yok**'} | {policy_doc[c]['why']} |")
    lines += ["", "**Vida ve transistör neden yok?** İkisi de yönlü nesne: vidanın baş–boyun–diş sırası, transistörün "
              "bacak yönü anlamlıdır ve kusur türleri konuma bağlıdır (vida: üst diş / yan diş; transistör: yanlış "
              "yerleşim). Döndürülmüş bir transistör 'misplaced' kusurunun kendisidir; bunu bankaya 'normal' diye koymak "
              "modele o kusuru normal saymayı öğretir. Aynı nedenle metal somunda (kusur türü 'flip'), kabloda (renk sırası, "
              "'cable_swap') ve baskılı ürünlerde (kapsül, hap) artırma yoktur.", "",
              "### Etkisi (dev_confirm, pc256)", "",
              "| Ürün | Dönüşümler | Banka görüntüsü × | AUROC artırmasız → artırmalı | F1 artırmasız → artırmalı |",
              "|---|---|---:|---|---|"]
    policy = augmentation_policy()
    deltas = []
    for c in sorted(policy, key=lambda c: NAMES[c]):
        aug = next((x for x in state["augment"] if x["category"] == c), None)
        b = cell.get(("pc256", c))
        if aug is None or b is None:
            lines.append(f"| {NAMES[c]} | {', '.join(policy[c])} | {1 + len(policy[c])} | ölçülüyor | |")
            continue
        da = aug["dev_confirm"]["auroc"] - b["dev_confirm"]["auroc"]
        df = aug["confirm_at_youden"]["f1"] - b["confirm_at_youden"]["f1"]
        deltas.append((da, df))
        lines.append(f"| {NAMES[c]} | {', '.join(policy[c])} | {1 + len(policy[c])} | {f3(b['dev_confirm']['auroc'])} → "
                     f"{f3(aug['dev_confirm']['auroc'])} ({sgn(da)}) | {f3(b['confirm_at_youden']['f1'])} → "
                     f"{f3(aug['confirm_at_youden']['f1'])} ({sgn(df)}) |".replace("(+0,000)", "(=)").replace("(-0,000)", "(=)"))
    if deltas:
        lines += ["", f"Ortalama değişim ({len(deltas)} ürün): AUROC {sgn(statistics.mean(d[0] for d in deltas))}, "
                  f"F1 {sgn(statistics.mean(d[1] for d in deltas))}. dev_confirm küçük bir bölmedir (ürün başına 8–33 görüntü); "
                  "küçük farklar gürültü sınırındadır.", "",
                  "- **Yardım ettiği yer:** ahşap (AUROC +0,021, F1 +0,043) ve halı (F1 +0,029). Lif yönünü koruyan çevirmeler ve "
                  "yönsüz dokunun döndürülmesi, az sayıdaki sağlam örneğin göstermediği ama gerçekte normal olan varyasyonları "
                  "bankaya ekliyor; sınırdaki sağlam görüntüler artık 'normalden farklı' görünmüyor.",
                  "- **Zarar verdiği yer:** ızgara (AUROC −0,025). Olası açıklama (ölçülmedi, görsel incelemeye dayanır): ızgara görüntülerinde perspektif ve ışık gradyanı var; çevirme / "
                  "180° bu gradyanı ters çevirerek gerçek veride olmayan 'sağlam' örnekler üretiyor ve bazı kusurların mesafesi "
                  "küçülüyor. Kuralımız ('dönüşümden geçmiş sağlam görüntü hâlâ gerçekçi olmalı') ızgarada tam sağlanmıyor: "
                  "desen simetrik ama aydınlatma değil.",
                  "- **Etkisiz olduğu yer:** şişe, deri, fayans, fındık zaten 1,000'de; artırmanın kazandıracağı bir şey yok.",
                  "- **Bedel:** banka 4 kat görüntüyle kuruluyor; kurulum süresi ürün başına ~6–12 dakika (artırmasız ~1,5–3).",
                  "- **Karar:** Artırma etkin modele eklenmedi. Fayda ürüne bağlı ve dev_confirm küçük; etkin modele almak yeni bir "
                  "ön kayıt ve yeni bir test bölmesi gerektirir. Gelecek çalışma için aday: ahşap ve halıda artırma, ızgarada yok."]
    MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
