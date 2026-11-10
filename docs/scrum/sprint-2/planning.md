# Sprint 2 Planning — Veri Pipeline'ı ve PatchCore Baseline

**Tarih aralığı:** 24 Kasım 2026 – 7 Aralık 2026 (Hafta 3–4) · erken başlangıç: 10 Kasım 2026
**Sprint hedefi:** Seçilen üç MVTec AD kategorisi için idempotent, sızıntıya karşı korumalı ve sürümlü bir veri pipeline'ı; final test içermeyen Colab araştırma paketi; PatchCore ile ilk `dev_search` baseline'ı ve hata profili.
**Çıkış kapısı (needs §22 H3–4):** İdempotent pipeline ve sızıntı engeli; ilk baseline ve hata profili.
**Uygulama planı:** [`2026-11-10-sprint-2-data-pipeline-baseline.md`](../../superpowers/plans/2026-11-10-sprint-2-data-pipeline-baseline.md)

## Girdiler (Sprint 1'den)
- Kategoriler: tile, capsule, metal_nut ([DEC-001](../../decisions/DEC-001-category-selection.md))
- Colab ortamı çalışıyor (pilot notebook başarılı)
- Anomalib API spike'ı: `anomalib==2.7.0` CPU'da doğrulandı (R18 azaltıldı)

## Sprint backlog

| PB | Madde | SP | Task |
|---|---|---|---|
| — | Atomik yazım, depo tabloları, yeni sözleşmeler (altyapı) | — | 1 |
| PB-10 | MVTec alımı | 5 | 2 |
| PB-11 | Doğrulama + karantina | 5 | 3 |
| PB-12 | Tekrar tespiti + gruplama | 5 | 4 |
| PB-13 | Grup bazlı split + kilit + araştırma görünümü | 5 | 5 |
| PB-14 | Dönüşümler + lineage + DatasetVersion | 5 | 6 |
| — | Uçtan uca hazırlık + paket + DEC-002 (gerçek veri) | — | 7 |
| PB-15 | AnomalyModel + PatchCore adapter | 8 | 8 |
| PB-16 | Metrikler, hata profili, Colab baseline | 5 | 9–10 |
| PB-17 | LLM sağlayıcı kararı | 2 | 11 |
| | **Toplam** | **45** | |

Velocity S1 = 37 SP; S2 taahhüdü 45 SP olduğu için risk: Task 10'un Colab koşusu PO'ya bağlı. Gecikirse PB-16'nın "baseline sonuçları" kısmı S3'ün ilk gününe taşınır, kod kısmı bu sprintte biter.

## Product Owner aksiyonları
1. `adapt bundle` çıktısı olan `research_split_mvtec3_v1.zip` dosyasını Google Drive'da `adapt-vision/bundles/` klasörüne yüklemek.
2. `notebooks/colab_baseline.ipynb` dosyasını T4 GPU'da çalıştırıp çıktıları paylaşmak.

## Riskler
- Yakın tekrar eşiği MVTec'teki hizalı nesneleri (metal_nut) yanlışlıkla birleştirebilir → eşik, model sonucu görülmeden dağılıma göre seçilir (DEC-002) ve grup boyutları raporlanır.
- Final test fiziksel olarak ham alanda da bulunur (ham alan değiştirilemez). Azaltma: araştırma tarafındaki tüm türev dosyalar ve Colab paketi final kimliği/dosyası içermez; bu durum negatif testle korunur.
