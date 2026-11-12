# Sprint 3 Review — EfficientAD, Metrikler, Bozulmalar ve Eylem Kataloğu

**Tarih:** 2026-11-12
**Sprint hedefi:** Sprint şunları eklemeyi hedefliyordu:
- ikinci model ailesi ve klasik referans;
- tam metrik altyapısı;
- kaynak ölçer;
- kontrollü bozulma düzeneği;
- kalite/drift;
- dondurulabilir eylem kataloğu;
- pilot maliyetle matris fizibilitesi.

→ **Karşılandı.** Kapsam kararı: EfficientAD arama ailesi değil, E0 referansıdır ([DEC-003 §4](../../decisions/DEC-003-catalog-budget-tolerances.md)).

**Çıkış kapısı (needs §22 H5–6):**
- Matris fizibilitesi ✓
- Katalog/bütçe/tolerans kararı ✓ ([DEC-003](../../decisions/DEC-003-catalog-budget-tolerances.md))
- İki aile, ortak ölçüm ve maliyet kaydı ✓
- Kontrollü olaylar ✓

## Tamamlanan backlog maddeleri

| PB | Madde | SP | Kanıt |
|---|---|---|---|
| PB-20 | Kaynak ölçer | 3 | `execution/resources.py`. GPU/CPU/duvar süresi, VRAM tepe değeri ve depolama ayrı ölçülüyor; başarısız işin maliyeti de kaydediliyor. |
| PB-19 | Metrikler + grup bootstrap | 8 | `evaluation/metrics.py`, `pixel.py`, `bootstrap.py`. AUPRC scikit-learn ile 1e-12 içinde aynı. AUPRO 8-komşulukla hesaplanıyor (FPR ≤ 0,3). Bootstrap grup düzeyinde (2000 yeniden örneklem). |
| PB-21 | Bozulma düzeneği | 5 | `data/corruptions.py` (`corruptions_v1`). 3 tür × 2 dev şiddeti var. Görülmemiş şiddet (3) geliştirmede kullanılırsa `SplitViolation` fırlıyor (sızıntı testi). |
| PB-22 | Kalite profili + drift | 5 | `analysis/quality_profile.py`, `drift.py`. KS + Holm ve gömme-PCA drift'i var. Gerçek veride bozulmaların 18/18'i yakalandı; temiz koşuldaki yanlış alarm bulgusu aşağıda. |
| PB-18 | EfficientAD | 5 | `vision/efficientad.py`, [ADR-010](../../decisions/ADR-010-efficientad-training.md). Kendi eğitim döngümüz var; quantile'lar train holdout'undan hesaplanıyor (Anomalib'deki sızıntı önlendi). Adım sayısı 10 000 (ön-kayıtlı kural). |
| PB-41 | Klasik referans | 3 | `vision/classic.py`. Histogram + Mahalanobis; lokalizasyon yok. |
| PB-23 | Eylem kataloğu + pilot | 5 | `execution/catalog.py`, `pilot.py`. `actions_v1` donduruldu: `b5df7964…`, 10 eylem. |
| | **Velocity** | **34** | S1: 37 · S2: 45 |

Bunlara ek olarak:
- deney koşucusu (`execution/experiment.py`): koşullu değerlendirme, kalite/drift, maliyet, kopmada devam;
- fizibilite hesabı;
- CLI komutları: `experiment`, `feasibility`, `freeze-catalog`;
- Colab notebook'u `colab_sprint3.ipynb`.

## Colab sonucu (yalnız `dev_search`, seed 0)

| Makro AUROC | Temiz | blur s2 | ışık s2 | çözünürlük s2 |
|---|---:|---:|---:|---:|
| PatchCore | 0,991 | 0,818 | 0,946 | 0,741 |
| EfficientAD | 0,880 | 0,736 | 0,713 | 0,751 |
| Klasik | 0,642 | 0,639 | 0,483 | 0,640 |

Ayrıntılar, GA'lar ve lokalizasyon: [main_results.md](main_results.md). Öne çıkanlar:
- PatchCore Sprint 2 ile birebir aynı sonucu verdi; tekrarlanabilirlik doğrulandı.
- En büyük düşüş PatchCore capsule'da: çözünürlük s2'de −0,62, blur s2'de −0,40. D-BADE'nin kazanım alanı burada.
- EfficientAD capsule'da zayıf (0,639).
- Mutlak drift, temiz koşulda kusur bileşimini de "drift" sayıyor. Bu durum S4'teki kalite sinyali tasarımını değiştiriyor ([retro](retro.md) aksiyonu 1).

**Pilot ve fizibilite** ([pilot_costs.csv](pilot_costs.csv), [DEC-003](../../decisions/DEC-003-catalog-budget-tolerances.md)):

| Aile | Tek deney (s) | Politika koşusu, 8 fit beklenen | En kötü durumda fit | Karar |
|---|---:|---:|---:|---|
| PatchCore | 77–990 | 1,08 GPU-saat (≤ 2) | 4 | Arama ailesi |
| EfficientAD | 1 605 | 5,35 GPU-saat | 2 | E0 referansı |

Benzersiz deney sayısının katı üst sınırı 648'dir, yaklaşık 58 GPU-saat (önbellek anahtarı: yapılandırma × kategori × seed).

## Kalite ölçümleri

- **Testler:** 224 geçti, 0 başarısız. Kapsama %97 (2795 ifade, 73 kapsanmayan).
- **Statik analiz:** `ruff check .` temiz.
- **Temiz klon doğrulaması:** `ba0ba5b` (son kod değişikliği `5d22fa3` dahil) kısa yolda (`C:/adapt-tmp`) sıfırdan klonlandı. Python 3.12.7 ile `uv sync --all-extras` kuruldu; 224 test geçti. Colab ana koşuları `d299e14` ile çalıştı. Sonrasındaki kod değişiklikleri (bütçe birimi, flatfield FFT, aile filtresi) Colab sonuçlarını değiştirmez; flatfield çıktısının birebir aynı olduğu testle korunuyor.
- **Kod/sonuç tutarlılığı:** Pilot tablosundaki 8 PatchCore yapılandırma anahtarı yerelde yeniden hesaplandı; Colab çıktısıyla aynı.

## Demo

```powershell
uv run adapt feasibility --pilot-csv docs/scrum/sprint-3/pilot_costs.csv
uv run adapt freeze-catalog --pilot-csv docs/scrum/sprint-3/pilot_costs.csv `
  --out configs/action_catalog_v1.json --pilot-ref sprint3_pilot_capsule_seed0 --family patchcore
uv run adapt experiment --help     # tek deney: fit + 7 koşul + kalite/drift + maliyet
# Colab: notebooks/colab_sprint3.ipynb → T4 GPU → Run all (kopmada kaldığı yerden devam)
```

## Bilgi grafiği (graphify)

Sprint 2: 894 düğüm, 2119 kenar, 74 topluluk. Sprint 3: **1367 düğüm · 3689 kenar · 115 topluluk.**

| # | Düğüm | Kenar | Yorum |
|---|---|---|---|
| 1 | Dosya haritası (plan) | 62 | S3 planı 14 task ile çok sayıda modüle bağlanıyor |
| 2 | `DomainModel` | 60 | Sözleşme tabanı (S2: 40); yeni varlıklar: kaynak, eylem, katalog |
| 3 | `MetadataStore` | 50 | |
| 4 | `Settings` | 43 | |
| 5 | `prepare_mvtec()` | 34 | |
| 6 | `ingest_mvtec()` | 32 | |
| 7 | `run_experiment()` | 29 | S3'ün merkezi: model, bozulma, metrik, drift ve maliyeti birleştiriyor |
| 8 | `sha256_file()` | 29 | |
| 9 | `run_baseline()` | 28 | |

Grafik, DEC-003 §3'ten `build_catalog_v1()`'e uzanan kararı belge–kod bağı olarak gösteriyor.

## Kabul edilmeyen / ertelenen

- **Pilot aşama B (EfficientAD eylemleri):** koşulmadı; DEC-003 §3–4 sonrası gereksiz.
- **Token bütçesi:** S4'e ertelendi (DEC-003 §6).
- **ADR-011:** ajan altyapısının 10 bileşeni bu sprintte kararlaştırıldı. Kodu S4–S5'te yazılacak (PB-45…53).
