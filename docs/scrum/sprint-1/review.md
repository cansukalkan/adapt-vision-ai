# Sprint 1 Review — Temel Altyapı

**Tarih:** 2026-11-10 (geliştirme bölümü tamamlandı; PO aksiyonları sprint süresince açık)
**Sprint hedefi:** Test edilmiş domain sözleşmeleri ve depolama çekirdeği, final test erişim kapısı, veri kapsam tarayıcısı, Colab pilotu, protokol v0. → **Geliştirme tarafı karşılandı.** Çıkış kapısındaki *veri kapsam kararı* PO'nun MVTec indirmesini bekliyor.

## Tamamlanan backlog maddeleri

| PB | Madde | SP | Kanıt |
|---|---|---|---|
| PB-01 | Proje iskeleti + ayarlar | 3 | `config.py`, 5 test; OneDrive/iç içe kök reddi |
| PB-02 | Domain temel tipleri | 3 | `domain/base.py`, `enums.py`, `errors.py`; 15 test |
| PB-03 | Veri varlıkları + şemalar | 5 | `domain/data.py`, `schemas/` (7 JSON Schema), sözleşme drift testi |
| PB-04 | Hash + atomik manifest | 5 | `storage/hashing.py`, `manifest.py`; bilinen SHA-256 vektörleri, çakışma ve değişmiş dosya tespiti |
| PB-05 | Olay günlüğü + metadata | 5 | `storage/events.py`, `metadata.py`; yarım satır toleransı, idempotency, FK bütünlüğü |
| PB-06 | SplitGuard + import sınırı | 3 | `data/split_guard.py`; `tests/leakage/` (9 test) |
| PB-07 | MVTec kapsam tarayıcısı + CLI | 5 | `data/mvtec_scan.py`, `adapt scan-mvtec`; sentetik ağaçla doğrulandı |
| PB-08 | Ortam kaydı + Colab pilot | 3 | `execution/environment.py`, `benchmark.py`, `adapt env`, `notebooks/colab_pilot.ipynb` |
| PB-09 | Protokol/ADR/literatür/veri kartı | 5 | `docs/protocol.md`, 8 ADR, `literature_matrix.md`, `data_card.md`, `risk_register.md`, `README.md` |
| | **Velocity** | **37** | |

## Kalite ölçümleri

- **Testler:** 81 geçti, 0 başarısız (`uv run pytest`)
- **Kapsama:** %97 satır (650 ifade, 19 kapsanmayan). Kapsanmayanlar: CUDA dalı (yalnız Colab'da çalışır), git başarısızlık dalı, birkaç basit yol property'si, atomik yazım hata temizliği.
- **Statik analiz:** `ruff check .` temiz (E, F, I, UP, B kuralları).
- **Sızıntı kapıları:** grup bazlı split sızıntısı model düzeyinde reddediliyor; `SplitGuard` final test listeleme, varlık çözümleme ve string split değerlerini engelliyor; import sınırı testi `evaluation.final` modülüne dışarıdan erişimi yasaklıyor.

## Demo

```powershell
uv run pytest -q                       # 81 passed
uv run adapt env --out artifacts/env.json
uv run adapt scan-mvtec <mvtec_kök> --out docs/data_coverage_mvtec.md
```

## Bilgi grafiği (graphify, commit `539dc26`)

474 düğüm · 890 kenar · 43 topluluk · %85 doğrudan çıkarım. En bağlantılı düğümler:

| # | Düğüm | Kenar | Yorum |
|---|---|---|---|
| 1 | `DomainModel` | 28 | Tüm sözleşmelerin tabanı; beklenen merkez |
| 2 | needs.md | 28 | Gereksinim belgesi tüm ADR/protokolle bağlı |
| 3 | `MetadataStore` | 18 | Depolama çekirdeği |
| 4 | `Settings` | 18 | Veri kökü koruması |
| 5 | `Split` | 15 | Sızıntı kuralının sözlüğü |
| 6 | `Asset` | 14 | |
| 7 | `capture_environment()` | 14 | Yeniden üretim kaydı |
| 8 | `SplitVersion` | 12 | |

**Mimari gözlem:** Bağımlılıklar spec §2'deki tek yönlü katman sırasına uyuyor; `domain` iç paketlere bağımlı değil. Rapor: `graphify-out/GRAPH_REPORT.md`, etkileşimli görünüm: `graphify-out/graph.html`.

## Açık PO aksiyonları (çıkış kapısı için)

1. **MVTec AD indir** (lisansı kabul et), `ADAPT_DATA_ROOT/raw/mvtec_ad/` altına aç; `uv run adapt scan-mvtec ... --out docs/data_coverage_mvtec.md` çalıştır. → Kategori seçimi `docs/data_card.md` §4 kuralıyla yapılacak.
2. **GitHub'a push** (özel depo) ve `notebooks/colab_pilot.ipynb` dosyasını GPU runtime'da çalıştır → `env.json`, `pilot_timing.json`.
3. Protokol v0 ve kategori seçim ölçütlerini danışmanla gözden geçir.

## Plandan sapmalar

- `MetadataStore._get` için `TypeVar` yerine Python 3.12 yerel generic sözdizimi kullanıldı (ruff UP047 uyumu). Davranış aynı.
- Sanal ortam OneDrive dışına alındı (`UV_PROJECT_ENVIRONMENT`), ADR-004'e eklendi.
- Notebook'taki döngü içi lambda, varsayılan argümanla değişkene bağlandı (B023).
