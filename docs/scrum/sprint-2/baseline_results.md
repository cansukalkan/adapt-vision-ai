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
| metal_nut | **0.9970** | 37 | 9 | 220 | 22 528 | 80.9 | 2.8 |
| **Makro ortalama** | **0.9914** | | | | | | |

## Hata profili (max-F1 eşiğinde, `dev_search`)

| Kategori | Kusur türü | n | FP | FN |
|---|---|---|---|---|
| tile | crack / glue_strip / gray_stroke / oil / rough / good | 7/7/7/7/5/13 | 0 | 0 |
| capsule | **faulty_imprint** | 9 | 0 | **1** |
| capsule | **scratch** | 9 | 0 | **1** |
| capsule | crack / poke / squeeze / good | 9/9/8/9 | 0 | 0 |
| metal_nut | **good** | 9 | **1** | — |
| metal_nut | bent / color / flip / scratch | 10/9/9/9 | 0 | 0 |

Toplam 146 görüntüde 3 hata var:
- capsule'da 2 kaçırılan kusur: biri baskı hatası (`faulty_imprint`), biri çizik. Her ikisi de küçük alanlı ve ince kusurlar.
- metal_nut'ta 1 yanlış alarm.

Her hücrede 5–13 örnek bulunduğundan oranlar (örneğin %11) tek bir görüntüye karşılık gelir.
Bu oranlar alt grup karşılaştırması için istatistiksel kanıt sayılmaz, yalnız sayılarıyla raporlanır (needs §7.3).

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
  beklentiyle uyumlu: küçük ve ince kusurlar, hizalama değişkenliği. Kaçırılan iki kusur
  da küçük alanlıdır (`faulty_imprint`, `scratch`). Yüksek çözünürlük ya da ince yama
  ölçeği bu kusurlar için aday iyileştirmelerdir (Sprint 4 eylem kataloğu).
- **Maliyet:** GPU'da kategori başına fit süresi ≈1.5 dakika, tahmin 5 saniyenin altında.
  Süreyi coreset seçimi belirliyor. CPU'da aynı ayar 85 dakikada bitmemişti (retro), bu da ADR-003'ü doğruluyor.

## Eşik

Her kategori için max-F1 eşiği **yalnız `dev_search`** üzerinde seçildi ve `model_version.json`
dosyasına `threshold_source="dev_search"` olarak yazıldı. Bu eşik `dev_confirm` üzerinde ayrıca
doğrulanmadan ajan kararlarında kullanılmayacak (needs §12.4).
