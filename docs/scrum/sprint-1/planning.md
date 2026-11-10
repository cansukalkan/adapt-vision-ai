# Sprint 1 Planning — Temel Altyapı

**Tarih aralığı:** 10 Kasım 2026 – 23 Kasım 2026 (Hafta 1–2)
**Sprint hedefi:** Sonraki tüm sprintlerin güvenle üzerine inşa edeceği, test edilmiş domain sözleşmeleri ve depolama çekirdeği; final test erişim kapısı; veri kapsam kararını mümkün kılan tarayıcı; donanım kararını mümkün kılan Colab pilotu; dondurulmaya hazır protokol v0.
**Çıkış kapısı (needs §22 H1–2):** Protokol taslağı, kaynak envanteri, özgünlük karşılaştırma tablosu, veri kartı, üç kusur türü için destek durumu.
**Uygulama planı:** [`2026-11-10-sprint-1-foundation.md`](../../superpowers/plans/2026-11-10-sprint-1-foundation.md)

## Sprint backlog

| PB | Madde | SP | Task |
|---|---|---|---|
| PB-01 | Proje iskeleti + ayarlar | 3 | 1 |
| PB-02 | Domain temel tipleri | 3 | 2 |
| PB-03 | Veri varlıkları + şemalar | 5 | 3 |
| PB-04 | Hash + atomik manifest | 5 | 4 |
| PB-05 | Olay günlüğü + metadata deposu | 5 | 5 |
| PB-06 | SplitGuard + import sınırı | 3 | 6 |
| PB-07 | MVTec kapsam tarayıcısı + CLI | 5 | 7 |
| PB-08 | Ortam kaydı + Colab pilot | 3 | 8 |
| PB-09 | Protokol/ADR/literatür/veri kartı | 5 | 9 |
| | **Toplam** | **37** | |

## Product Owner aksiyonları (sprint içinde)

Bu adımlar lisans kabulü ve hesap erişimi gerektirdiği için PO tarafından yapılır:

1. **MVTec AD indirme:** Resmi sayfadan (needs [S1]) lisansı kabul edip indir; `ADAPT_DATA_ROOT` altına (ör. `C:/adapt-data/raw/mvtec_ad/`) aç. **OneDrive klasörüne koyma.** Lisans dosyasını sakla.
2. **Kapsam raporu:** `uv run adapt scan-mvtec C:/adapt-data/raw/mvtec_ad --out docs/data_coverage_mvtec.md`
3. **GitHub'a push** (özel depo önerilir) ve `notebooks/colab_pilot.ipynb` dosyasını GPU runtime'da çalıştır; `env.json` + `pilot_timing.json` çıktılarını paylaş.
4. Danışmanla protokol v0 ve kategori seçim ölçütlerini gözden geçir.

## Riskler

- MVTec erişimi gecikirse PB-07'nin *gerçek veri* çıktısı Sprint 2'nin ilk gününe kayar. Kod sentetik fixture'la tamamlanır.
- Colab GPU tipi oturuma göre değişebilir (T4/L4/A100). Her ölçüm `env.json` ile birlikte kaydedilir.
