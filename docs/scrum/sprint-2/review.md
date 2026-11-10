# Sprint 2 Review — Veri Pipeline'ı ve PatchCore Baseline

**Tarih:** 2026-11-10
**Sprint hedefi:** Üç MVTec AD kategorisi için idempotent, sızıntıya karşı korumalı, sürümlü veri
pipeline'ı. Final test içermeyen Colab paketi. PatchCore ile ilk `dev_search` baseline'ı ve hata profili.
→ **Karşılandı.**

**Çıkış kapısı (needs §22 H3–4):**
- İdempotent pipeline ✓
- Sızıntı engeli ✓
- İlk baseline ✓
- Hata profili ✓ (`error_profile.csv` her kategori için üretildi)

## Tamamlanan backlog maddeleri

| PB | Madde | SP | Kanıt |
|---|---|---|---|
| PB-10 | MVTec alımı | 5 | `data/ingest.py`, `adapt prepare`. Lisans/kaynak kaydı ve SHA-256 tutuluyor; ikinci koşu no-op. |
| PB-11 | Doğrulama + karantina | 5 | `data/validate.py`. Kritik bütünlük hataları karantinaya alınıyor; kalite yalnız ölçülüyor. |
| PB-12 | Tekrar tespiti + gruplama | 5 | `data/dedup.py`. Exact eşleşme + dHash ve union-find; kategori bazlı göreli eşik ([DEC-002](../../decisions/DEC-002-split-and-dedup.md)). |
| PB-13 | Grup bazlı split + kilit | 5 | `data/split.py`, `ResearchSplitView`. Tam split için SHA taahhüdü var; tam split final kökünde duruyor. |
| PB-14 | Dönüşümler + lineage | 5 | `data/transforms.py`. `resize_pad_v1` ve `map_to_original` var; `TransformRun` zinciri kuruluyor. |
| PB-15 | AnomalyModel + PatchCore | 8 | `vision/patchcore.py`. Aynı seed ile aynı model üretiliyor (NumPy RNG düzeltmesi). |
| PB-16 | Metrikler, hata profili, baseline | 5 | `evaluation/metrics.py`, `analysis/error_profile.py`, Colab koşusu ([sonuçlar](baseline_results.md)) |
| PB-17 | LLM sağlayıcı kararı | 2 | [ADR-009](../../decisions/ADR-009-llm-provider-profile.md). Final veri ve final metrik hiçbir profilde LLM'e gitmiyor. |
| | **Velocity** | **45** | S1: 37 |

## Baseline sonucu (yalnız `dev_search`, geliştirme amaçlı)

| Kategori | Image AUROC | Pozitif / Negatif |
|---|---|---|
| tile | 1.0000 | 33 / 13 |
| capsule | 0.9773 | 44 / 9 |
| metal_nut | 0.9970 | 37 / 9 |

Makro ortalama 0.9914; kategori başına GPU fit süresi ≈1.5 dakika. Negatif sayısı az olduğu için
belirsizlik geniş: capsule'da yalnız 9 çift yanlış sıralı. Temiz veride tavan etkisi olduğundan
D-BADE'nin katkısı bozulma koşullarında ölçülecek. Ayrıntı: [baseline_results.md](baseline_results.md).

## Gerçek veri

- 1033 görüntü hazırlandı.
- Tile'da gerçek bir tekrar sızıntısı yakalandı ve gruplanarak engellendi: `test/rough/002` ve
  `008`, eğitimdeki karoların kusurlu hâliydi.
- Colab paketi final test kimliği ya da dosyası içermiyor; bu durum negatif testle korunuyor.

## Kalite ölçümleri

- **Testler:** 142 geçti, 0 başarısız. Kapsama %97 (1630 ifade, 44 kapsanmayan).
- **Statik analiz:** `ruff check .` temiz.
- **Temiz klon doğrulaması:** depo sıfırdan klonlandı ve normal kurulumla kuruldu. Tüm modüller
  içe aktarıldı ve 142 test geçti. Colab da aynı commit'le (`cd82c0c`) çalıştı.
- **Paketleme sözleşmesi:** her kaynak dosyanın git'te ve wheel'de bulunduğu testle korunuyor
  (`tests/contracts/test_packaging.py`).

## Demo

```powershell
uv run adapt prepare --help        # kategoriler, arşiv hash'i, seed, dedup eşiği, split kimliği
uv run adapt bundle --split-id <id>  # final test içermeyen araştırma paketi
uv run adapt baseline --bundle-dir <dizin> --category tile --out <dizin>   # yerel duman testi
# Colab: notebooks/colab_baseline.ipynb → T4 GPU → Run all
```

## Bilgi grafiği (graphify)

Sprint 1 grafiği: 474 düğüm, 890 kenar, 43 topluluk. Sprint 2 grafiği:
**894 düğüm · 2119 kenar · 74 topluluk.** En bağlantılı düğümler:

| # | Düğüm | Kenar | Yorum |
|---|---|---|---|
| 1 | `MetadataStore` | 49 | Pipeline'ın tüm adımları kaydı buraya yazıyor |
| 2 | `Settings` | 42 | Veri kökü ve final kökü ayrımı |
| 3 | `DomainModel` | 40 | Sözleşmelerin tabanı |
| 4 | `prepare_mvtec()` | 29 | Uçtan uca hazırlık orkestrasyonu |
| 5 | `ingest_mvtec()` | 28 | |
| 6 | needs.md | 28 | |
| 7 | `run_baseline()` | 27 | Model, metrik, hata profili ve ortam kaydını birleştiriyor |
| 8 | `sha256_file()` | 21 | İçerik adresleme her katmanda |
| 9 | `SplitVersion` | 20 | |

**Mimari gözlem:**
- Yeni merkezler (`prepare_mvtec`, `run_baseline`) orkestrasyon katmanında toplandı.
- `domain` hâlâ iç paketlere bağımlı değil.
- Final test erişimi yalnız `SplitGuard` üzerinden geçiyor; import sınırı testi yeşil.

## Plandan sapmalar

- Yakın tekrar eşiği tek global değer yerine kategori bazlı göreli eşik oldu (DEC-002).
- Resmi baseline CPU'da bitmediği için ADR-003 uyarınca Colab GPU'ya taşındı.
- `.gitignore` hatası nedeniyle Colab koşusu bir tur gecikti. Düzeltildi ve DoD'ye temiz klon
  doğrulaması eklendi (bkz. [retro.md](retro.md)).

## Sprint 3'e devredilenler

- Bootstrap güven aralıkları: PB-19.
- Hata profilinde 146 görüntüde 3 hata var: capsule'da `faulty_imprint` ve `scratch` türlerinde birer FN, metal_nut'ta 1 FP. Küçük alanlı kusurlar, bozulma deneylerinde öncelikli izlenecek alt grup.
