# Sprint 3 Ana Sonuçları — Üç Aile × Üç Kategori × Yedi Koşul

> **Yalnız `dev_search`, geliştirme sonucu.** `dev_confirm` ve final test kullanılmadı; bu sayılar tez iddiası değildir. Bozulmalar `corruptions_v1` şiddet 1–2 (dev) kapsamındadır; görülmemiş şiddet (3) kullanılmadı.

- **Koşu:** `sprint3_main_seed0` · Colab T4 · seed 0 · `d299e14` · 2026-11-12
- **Varlık hash'leri (SHA-256):**
  - EfficientAD teacher small `a16ded54…10ae7d`
  - teacher medium `f7356663…dfdf718`
  - `imagenette2.tgz` `6cbfac23…1de4efd` (9 469 ceza görüntüsü)
  - Tam değerler: [data_card](../../data_card.md) harici varlıklar tablosu
- **Örnek sayıları (dev_search, kusurlu / normal):** tile 33/13 · capsule 44/9 · metal_nut 37/9. AUROC çözünürlüğü 1/(P·N) ≈ 0,0023–0,0030.

## 1. Temiz koşul

| Aile | Kategori | AUROC [%95 GA] | AUPRC | pixel-AUROC | AUPRO | GPU (s) | VRAM (GB) |
|---|---|---|---:|---:|---:|---:|---:|
| Klasik | tile | 0,993 [0,971; 1,000] | 0,998 | — | — | CPU | — |
| Klasik | capsule | 0,520 [0,307; 0,712] | 0,869 | — | — | CPU | — |
| Klasik | metal_nut | 0,411 [0,172; 0,663] | 0,759 | — | — | CPU | — |
| PatchCore | tile | 1,000 [1,000; 1,000] | 1,000 | 0,967 | 0,905 | 155 | 3,04 |
| PatchCore | capsule | 0,977 [0,929; 1,000] | 0,996 | 0,992 | 0,895 | 159 | 2,91 |
| PatchCore | metal_nut | 0,997 [0,983; 1,000] | 0,999 | 0,988 | 0,944 | 129 | 2,93 |
| EfficientAD | tile | 1,000 [1,000; 1,000] | 1,000 | 0,925 | 0,868 | 1 600 | 0,90 |
| EfficientAD | capsule | 0,639 [0,460; 0,811] | 0,913 | 0,864 | 0,557 | 1 605 | 0,89 |
| EfficientAD | metal_nut | 1,000 [1,000; 1,000] | 1,000 | 0,972 | 0,911 | 1 593 | 0,88 |

**Makro temiz AUROC:** PatchCore 0,991 · EfficientAD 0,880 · klasik 0,642.

PatchCore, Sprint 2 baseline'ıyla birebir aynıdır (1,000 / 0,9773 / 0,9970). Pilotun PatchCore capsule satırı da aynı temiz AUROC (0,9773) ve ortalama dev AUROC (0,7466) değerlerini verdi. Bu, üç ayrı koşuda tekrarlanabilirlik kontrolüdür. GPU süresi değerlendirmeyi de içerir: fit ve yedi koşulda tahmin.

## 2. Bozulma koşulları (AUROC; parantezde temize göre fark)

| Aile | Kategori | blur s1 | blur s2 | ışık s1 | ışık s2 | çözünürlük s1 | çözünürlük s2 |
|---|---|---|---|---|---|---|---|
| Klasik | tile | 0,944 (−0,05) | 0,755 (−0,24) | 0,825 (−0,17) | 0,634 (−0,36) | 0,937 (−0,06) | 0,776 (−0,22) |
| Klasik | capsule | 0,543 (+0,02) | 0,697 (+0,18) | 0,230 (−0,29) | 0,227 (−0,29) | 0,591 (+0,07) | 0,692 (+0,17) |
| Klasik | metal_nut | 0,472 (+0,06) | 0,466 (+0,05) | 0,354 (−0,06) | 0,589 (+0,18) | 0,487 (+0,08) | 0,451 (+0,04) |
| PatchCore | tile | 0,998 (−0,00) | 0,972 (−0,03) | 1,000 (0) | 1,000 (0) | 1,000 (0) | 0,970 (−0,03) |
| PatchCore | capsule | 0,884 (−0,09) | **0,581 (−0,40)** | 0,939 (−0,04) | 0,841 (−0,14) | 0,874 (−0,10) | **0,361 (−0,62)** |
| PatchCore | metal_nut | 0,982 (−0,02) | 0,901 (−0,10) | 0,997 (0) | 0,997 (0) | 0,979 (−0,02) | 0,892 (−0,11) |
| EfficientAD | tile | 0,942 (−0,06) | 0,818 (−0,18) | 0,984 (−0,02) | 0,900 (−0,10) | 0,949 (−0,05) | 0,839 (−0,16) |
| EfficientAD | capsule | 0,775 (+0,14) | 0,591 (−0,05) | 0,444 (−0,19) | 0,316 (−0,32) | 0,755 (+0,12) | 0,583 (−0,06) |
| EfficientAD | metal_nut | 0,994 (−0,01) | 0,799 (−0,20) | 1,000 (0) | 0,922 (−0,08) | 0,997 (−0,00) | 0,832 (−0,17) |

| Koşul (makro AUROC) | PatchCore | EfficientAD | Klasik |
|---|---:|---:|---:|
| temiz | 0,991 | 0,880 | 0,642 |
| blur s1 / s2 | 0,955 / 0,818 | 0,904 / 0,736 | 0,653 / 0,639 |
| ışık s1 / s2 | 0,979 / 0,946 | 0,809 / 0,713 | 0,470 / 0,483 |
| çözünürlük s1 / s2 | 0,951 / 0,741 | 0,900 / 0,751 | 0,672 / 0,640 |

## 3. Yorum

**Klasik referans (needs §7.1).** Sabit özellik + Mahalanobis yöntemi tile dokusunda iş görüyor (0,993). Nesne kategorilerinde rastgele düzeyde ya da altında kalıyor: capsule 0,520, metal_nut 0,411. GA'ları 0,5'i kapsar. metal_nut'ta 0,5'in altında olması, renk ve yön kusurlarının global histogramı normal örneklere yaklaştırdığını düşündürüyor. Klasik ile derin öğrenme arasındaki makro fark yaklaşık 0,35 AUROC'tur (PatchCore). Bu fark, DL ailesinin bu kategorilerde gerekli olduğunu gösterir.

**EfficientAD.** tile ve metal_nut'ta PatchCore düzeyinde (1,000), capsule'da zayıf (0,639; GA rastgele düzeyi kapsar). Adım ızgarasında da capsule kalitesi 0,52–0,64 aralığında kaldı ([DEC-003 §1](../../decisions/DEC-003-catalog-budget-tolerances.md)). Olası açıklama, makaledeki 70 000 adıma göre eksik eğitimdir. Ek ayar yapılmadı; yapılsaydı hem bütçeyi aşardı hem de sonuç güdümlü olurdu. Capsule'daki bazı "bozulmayla artışlar" (blur s1 +0,14) temiz değerin zaten rastgele düzeyine yakın olmasından kaynaklanır; dayanıklılık olarak yorumlanmamalıdır.

**Bozulmalar (RQ5).**
- Şiddet 2 her ailede belirgin düşüş yaratır.
- PatchCore'da en büyük düşüş capsule'da: çözünürlük s2'de −0,62, blur s2'de −0,40. Kapsülün ince baskı ve çizik kusurları yüksek frekans bilgisine dayanır; bu bilgi düşük çözünürlükte ve blur'da kaybolur. Sprint 2'deki FN'lerin `faulty_imprint` ve `scratch` olması bununla tutarlıdır.
- Aydınlatmada PatchCore dayanıklıdır (makro −0,01 / −0,05); EfficientAD daha duyarlıdır (−0,07 / −0,17).
- D-BADE'nin kazanım alanı en çok capsule blur/çözünürlük ve metal_nut/tile şiddet 2 koşullarındadır.
- Pilot ön göstergesi capsule'da şu: flatfield ortalama dev AUROC'u 0,747'den 0,824'e çıkardı; `d_resize_320` 0,787'ye çıkardı ([pilot_costs.csv](pilot_costs.csv)). Bu yalnız tek seed ve tek kategoridir; kabul kararı değildir.

**Kalite drift'i (needs §13, "veri kalite aracı").** Referans train, hedef dev_search'tür; KS + Holm, α 0,01, etki ≥ 0,5. Sonuçlar PatchCore ana koşularından alınmıştır; drift aileden bağımsızdır.

| Kategori | temiz | blur s1/s2 | ışık s1/s2 | çözünürlük s1/s2 | Gömme (PCA) |
|---|---|---|---|---|---|
| tile | **drift** (brightness_mean) | drift / drift | drift / drift | drift / drift | 7/7 drift |
| capsule | no_drift | drift / drift (blur) | drift / drift (blur, brightness, contrast) | drift / drift (blur) | 7/7 drift |
| metal_nut | **drift** (blur_laplacian_var) | drift / drift (blur, clipped) | drift / drift (4 özellik) | drift / drift (blur, clipped) | ışık ve temizde no_drift; 4/7 drift |

- **Duyarlılık:** Kalite drift'i bozulmalı 18 koşulun 18'ini yakaladı ve doğru özellik ailesini işaretledi: blur ve çözünürlükte `blur_laplacian_var`, aydınlatmada parlaklık ve kontrast.
- **Yanlış alarm:** Temiz koşulda 3 kategorinin 2'sinde (tile, metal_nut) alarm verdi. Gömme drift'i capsule ve tile'da temiz koşulda da alarm verdi.
- **Neden:** Referans (train) yalnız normal görüntülerden oluşur, hedef (dev_search) ise yaklaşık %80 kusurludur. Temiz koşuldaki "drift", çekim koşulu kayması değil, kusur bileşimidir. Gömme özellikleri kusuru da kodladığı için bu etkiye daha açıktır.
- **Sonuç:** Mutlak (train → dev) drift, D-BADE için yanıltıcı bir kalite sinyalidir. S4'te Data Reliability rolü drift'i iki yoldan biriyle ölçecek: (a) koşulu dev'in temiz koşuluyla karşılaştırarak (göreli drift), ya da (b) yalnız dev normal görüntüleriyle. Bu karar S4 planlamasında kayda geçecek ([retro](retro.md) aksiyonu). Bu, RQ3'ün ("kalite sinyali yararlı mı") ölçüm tasarımını doğrudan etkiler.

## 4. Az örnek uyarısı

Her kategoride normal örnek sayısı 9–13'tür. Tek bir normal görüntünün sıralaması AUROC'u 1/P ≈ 0,02–0,03 oynatabilir; bu yüzden GA'lar geniştir. Örneğin capsule PatchCore'da GA [0,929; 1,000]. Kusur türü alt grupları 5–10 örnektir (veri hazırlık raporu). Alt grup bazında yalnız betimsel sonuç verilir. Tek seed ile seed varyansı henüz ölçülmedi; S5'te 3 seed koşulacak.
