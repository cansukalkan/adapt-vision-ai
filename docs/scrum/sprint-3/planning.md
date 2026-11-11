# Sprint 3 Planning — EfficientAD, Metrikler, Bozulmalar ve Eylem Kataloğu

**Tarih aralığı:** 8 Aralık 2026 – 21 Aralık 2026 (Hafta 5–6) · erken başlangıç: 11 Kasım 2026
**Sprint hedefi:** Sprint şunları ekler:
- ikinci model ailesi (EfficientAD) ve klasik referans;
- tam metrik altyapısı (AUPRC, pixel-AUROC, AUPRO, grup bootstrap);
- kaynak ölçer;
- kontrollü bozulma düzeneği;
- kalite profili ve drift özeti;
- dondurulabilir eylem kataloğu.

Pilot maliyet ölçümüyle deney matrisinin fizibilitesi ortaya konur.

**Çıkış kapısı (needs §22 H5–6):** Matris fizibilitesi; katalog/bütçe/tolerans kararı (DEC-003).
**Uygulama planı:** [`2026-11-11-sprint-3-models-metrics-catalog.md`](../../superpowers/plans/2026-11-11-sprint-3-models-metrics-catalog.md)

## Girdiler (Sprint 2'den)
- **PatchCore baseline (dev_search):** tile 1,000 · capsule 0,977 · metal_nut 0,997 ([sonuçlar](../sprint-2/baseline_results.md)).
- **Temiz veride tavan etkisi:** D-BADE'nin katkısı bozulma koşullarında ölçülmeli. Bu yüzden bozulma düzeneği bu sprintin merkezindedir.
- **Hata profili:** capsule `faulty_imprint` ve `scratch` türlerinde birer FN var. Küçük alanlı kusurlar izlenecek.
- **Retro aksiyonları:**
  1. EfficientAD API spike'ı plan öncesi yapıldı. Bulgular plana işlendi: 256 px alt sınır, zorunlu ceza terimi, quantile sızıntısı.
  2. Bozulma türevleri `TransformRun` ile kaydedilir.
  3. CPU ve GPU süreleri ayrı raporlanır.
  4. Kod üreten yardımcılar `scripts/` altında tutulur.

## Sprint backlog

| PB | Madde | SP | Task |
|---|---|---|---|
| PB-20 | Kaynak ölçer | 3 | 1 |
| PB-19 | AUPRC, eşikli metrikler, pixel-AUROC, AUPRO, grup bootstrap | 8 | 2–3 |
| PB-21 | Bozulma düzeneği (3 tür × 2 dev şiddet + görülmemiş şiddet) | 5 | 4 |
| PB-22 | Kalite profili ve drift özeti | 5 | 5–6 |
| PB-18 | EfficientAD adapter'ı (ADR-010) | 5 | 7 |
| PB-41 | Klasik referans (SHOULD) | 3 | 8 |
| PB-23 | Eylem kataloğu + pilot maliyet | 5 | 9–10, 12 |
| — | Deney koşucusu, CLI, Colab notebook'u, DEC-003 | — | 11, 13, 14 |
| | **Toplam** | **34** | |

Velocity: S1 37 SP, S2 45 SP. S3 taahhüdü 34 SP ve gerçekçi. Risk Colab koşusunun süresidir: ana koşular ~45 dk, pilot ~1,5 saat. Notebook kaldığı yerden devam eder (`run_or_resume`).

## Product Owner aksiyonları
1. `notebooks/colab_sprint3.ipynb` dosyasını T4 GPU'da çalıştırmak. Oturum koparsa **Run all** tekrarlanır; biten koşular Drive'dan yüklenir.
2. Şunları paylaşmak: ana tablo, pilot tablosu, fizibilite tablosu ve SHA-256 satırları.

## Riskler
- **EfficientAD maliyeti:** Makaledeki 70 000 adım deney döngüsüne sığmaz. Başlangıç 10 000 adım; nihai değer pilotun adım–kalite eğrisine göre DEC-003'te seçilir (ADR-010).
- **Bozulma şiddetleri:** Şiddetler sonuç görülmeden sabitlendi (`corruptions_v1`). Görülmemiş şiddet geliştirmede `SplitViolation` ile engellenir.
- **Örneklem küçüklüğü:** Negatif sayısı kategori başına 9–13'tür ve güven aralıkları geniş olacaktır. Grup bootstrap bunu açıkça raporlar.
- **Ağ indirmeleri:** Teacher ağırlıkları ve Imagenette (~1,5 GB) gerekir. Notebook ikisinin de SHA-256'sını yazdırır; lisans koşulları veri kartında yer alır.
