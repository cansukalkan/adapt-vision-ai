# Sprint 2 — PatchCore Baseline Sonuçları (yalnız `dev_search`)

> **Bunlar geliştirme sonuçlarıdır, tezin final sonucu değildir.** Model `train` üzerinde kuruldu ve
> yalnız `dev_search` üzerinde değerlendirildi. `dev_confirm` okunmadı. Final test Colab paketinde
> yoktur (needs §5.3, §12.4).

**Koşu:** 2026-11-10 · Colab T4 GPU · depo commit `cd82c0c` · seed 0
**Paket:** `research_split_mvtec3_v1.zip`, hash'leri açılışta doğrulandı
**Çıktılar (Drive):** `adapt-vision/runs/baseline_patchcore_seed0/<kategori>/`. Klasörde
`metrics.json`, `model_version.json`, `predictions.parquet` / `.jsonl`, `error_profile.csv`, `maps/` ve `summary.csv` bulunur.

## Yapılandırma

`PatchCoreConfig()` varsayılanları kullanıldı. Bu ayarlar bir sonuç görüldükten sonra değiştirilmedi.

| Parametre | Değer |
|---|---|
| Backbone | `wide_resnet50_2` (ImageNet ön eğitimli) |
| Katmanlar | `layer2`, `layer3` |
| Görüntü boyutu | 256 (`resize_pad_v1`, en-boy oranı korunur) |
| Coreset oranı | 0.10 |
| Komşu sayısı | 9 |
| Kütüphane | `anomalib==2.7.0`, `PatchcoreModel` + kendi adapter'ımız (ADR-001) |

## Sonuçlar

| Kategori | Image AUROC | Pozitif | Negatif | Train | Bellek bankası | Fit (s) | Tahmin (s) |
|---|---|---|---|---|---|---|---|
| tile | **1.0000** | 33 | 13 | 230 | 23 552 | 93.8 | 3.6 |
| capsule | **0.9773** | 44 | 9 | 219 | 22 425 | 80.3 | 4.9 |
| metal_nut | **0.9970** | 37 | 9 | 220 | 22 528¹ | ≈80¹ | —¹ |
| **Makro ortalama** | **0.9914** | | | | | | |

¹ Yapıştırılan çıktının son satırı kesik geldi. Bellek bankası boyutu coreset ilerleme çubuğundan
(22 527 + 1) çıkarıldı; diğer iki kategoride de aynı ilişki var. Süreler ise
`summary.csv` dosyasından tamamlanacak.

## Yorum

- **Ayırt etme gücü yüksek; literatürde PatchCore için bildirilen bantla (≈0.98–1.00) uyumlu.** Doğrudan
  karşılaştırma yapılamaz, çünkü değerlendirme kümemiz resmi test kümesinin grup bazlı
  ayrılmış bir alt kümesidir.
- **Örneklem küçük, belirsizlik geniş.** Negatif sayısı 9–13:
  - capsule'daki 0.9773 değeri 44 × 9 = 396 çiftten yalnız **9'unun** yanlış sıralanması demek;
  - metal_nut'ta yalnız **1** çift yanlış sıralı;
  - tile'daki 1.0 değeri "kusursuz model" olarak yorumlanmamalı.

  Kategori sonuçları güven aralığıyla raporlanacak. Bootstrap/DeLong, Sprint 3'te PB-19 ile gelecek.
- **Tavan etkisi (ceiling).** Temiz veride AUROC zaten ≈1 olduğundan, tezin asıl katkısı olan
  D-BADE'nin değeri temiz görüntülerde değil şu iki koşulda ölçülmeli:
  - bozulmuş koşullarda (Sprint 3 bozulma düzeneği, PB-21),
  - kusur türü bazında (hata profili).

  Bu, protokoldeki "bozulma altında sağlamlık" eksenini destekliyor.
- **capsule en zayıf kategori** ve iyileştirme için en çok yer bırakan kategori. Bu, DEC-001'deki
  beklentiyle uyumlu: küçük ve ince kusurlar, hizalama değişkenliği. Hangi kusur
  türlerinin kaçırıldığı `error_profile.csv` dosyasından okunacak.
- **Maliyet:** GPU'da kategori başına fit süresi ≈1.5 dakika, tahmin 5 saniyenin altında.
  Süreyi coreset seçimi belirliyor. CPU'da aynı ayar 85 dakikada bitmemişti (retro), bu da ADR-003'ü doğruluyor.

## Eşik

Her kategori için max-F1 eşiği **yalnız `dev_search`** üzerinde seçildi ve `model_version.json`
dosyasına `threshold_source="dev_search"` olarak yazıldı. Bu eşik `dev_confirm` üzerinde ayrıca
doğrulanmadan ajan kararlarında kullanılmayacak (needs §12.4).
