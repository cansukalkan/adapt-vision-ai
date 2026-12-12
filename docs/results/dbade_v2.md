# D-BADE Genişletilmiş Matris (protocol_v2) Sonuçları

- **Protokol:** `protocol_v2` (dondurulmuş, özet `37662ec0f9eff89a…`) · [DEC-015](../decisions/DEC-015-dbade-expanded-matrix-preregistration.md)
- **Kapsam:** capsule, screw, pill, wood · 4 ürün × 16 koşul × 5 seed × 8 seçici · tamamlanan 2560/2560 kampanya
- **Bölüm:** arama yalnız `dev_search`; final test kapalı. Nominal bütçe 22.1 sn.
- Bu dosya `adapt experiment analyze` ile veri tabanından üretilir; elle düzenlenmez.

> **Okuma kılavuzu.** `AUC_norm`: nominal maliyete karşı "o ana kadarki en iyi" AUROC eğrisinin alanı (bütçeye bölünmüş); erken ve ucuz kazanç bu değeri yükseltir. Pratik anlamlı fark eşiği 0.005. Çıkarım birimi (ürün, koşul) kümesidir (64 küme; her kümede 5 seed'in ortalaması), çünkü seed'ler bağımsız veri tekrarı değildir. Hücre düzeyi sonuçlar yalnız duyarlılık analizidir. p ≥ 0,05 ise sonuç 'anlamlı fark bulunamadı' olarak raporlanır (DEC-015).

## 1. Seçici özeti

| Seçici | Kampanya | AUC_norm (ort. ± ss) | Son AUROC (ort.) | Kazanç (ort.) | Nominal harcama (sn) | Aday (ort.) | Kabul (ort.) |
|---|---:|---:|---:|---:|---:|---:|---:|
| E1 yalnız veri | 320 | 0.7678 ± 0.1365 | 0.782 | +0.016 | 18.8 | 1.3 | 0.2 |
| E2 yalnız model | 320 | 0.7885 ± 0.1263 | 0.790 | +0.024 | 9.6 | 3.0 | 0.8 |
| B0 / E3 sabit sıra | 320 | 0.7691 ± 0.1366 | 0.793 | +0.027 | 19.0 | 2.6 | 0.7 |
| B1 rastgele | 320 | 0.7778 ± 0.1318 | 0.794 | +0.028 | 18.3 | 2.8 | 0.7 |
| B6 kural | 320 | 0.7812 ± 0.1317 | 0.802 | +0.036 | 17.1 | 3.1 | 0.8 |
| B5 / E4 D-BADE | 320 | 0.7908 ± 0.1266 | 0.796 | +0.030 | 9.8 | 2.3 | 0.7 |
| D-BADE (kalite sinyalsiz) | 320 | 0.7908 ± 0.1266 | 0.796 | +0.030 | 9.9 | 2.3 | 0.7 |
| D-BADE (maliyet terimsiz) | 320 | 0.7837 ± 0.1315 | 0.801 | +0.035 | 11.8 | 2.1 | 0.7 |

## 2. Ön kayıtlı karşılaştırmalar (AUC_norm, Holm düzeltmeli)

| Karşılaştırma | Rol | Küme | Ortalama fark | %95 GA | Kazanan / eşit / kaybeden | p (işaret çevirme) | p (Holm) |
|---|---|---:|---:|---|---|---:|---:|
| B5 / E4 D-BADE − B0 / E3 sabit sıra | ana | 64 | +0.0217 | [+0.0172, +0.0267] | 63 / 1 / 0 | < 0.001 | < 0.001 |
| B5 / E4 D-BADE − B1 rastgele | ikincil | 64 | +0.0130 | [+0.0096, +0.0166] | 56 / 1 / 7 | < 0.001 | < 0.001 |
| B5 / E4 D-BADE − B6 kural | ikincil | 64 | +0.0097 | [+0.0061, +0.0137] | 48 / 0 / 16 | < 0.001 | < 0.001 |

## 3. Keşifsel karşılaştırmalar (düzeltme yok; hipotez üretir, kanıt değil)

### AUC_norm

| Karşılaştırma | Rol | Küme | Ortalama fark | %95 GA | Kazanan / eşit / kaybeden | p (işaret çevirme) |
|---|---|---:|---:|---|---|---:|
| B5 / E4 D-BADE − D-BADE (kalite sinyalsiz) | keşifsel | 64 | +0.0000 | [-0.0000, +0.0001] | 2 / 58 / 4 | 0.751 |
| B5 / E4 D-BADE − D-BADE (maliyet terimsiz) | keşifsel | 64 | +0.0072 | [+0.0046, +0.0099] | 37 / 22 / 5 | < 0.001 |
| B5 / E4 D-BADE − E1 yalnız veri | keşifsel | 64 | +0.0230 | [+0.0185, +0.0279] | 63 / 1 / 0 | < 0.001 |
| B5 / E4 D-BADE − E2 yalnız model | keşifsel | 64 | +0.0023 | [+0.0005, +0.0042] | 38 / 4 / 22 | 0.017 |
| B0 / E3 sabit sıra − B1 rastgele | keşifsel | 64 | -0.0087 | [-0.0110, -0.0067] | 4 / 1 / 59 | < 0.001 |
| B6 kural − B0 / E3 sabit sıra | keşifsel | 64 | +0.0121 | [+0.0082, +0.0163] | 48 / 16 / 0 | < 0.001 |

### Son incumbent kazancı (dev_search)

| Karşılaştırma | Rol | Küme | Ortalama fark | %95 GA | Kazanan / eşit / kaybeden | p (işaret çevirme) |
|---|---|---:|---:|---|---|---:|
| B5 / E4 D-BADE − B0 / E3 sabit sıra | keşifsel (son kazanç) | 64 | +0.0024 | [-0.0042, +0.0085] | 37 / 8 / 19 | 0.470 |
| B5 / E4 D-BADE − B1 rastgele | keşifsel (son kazanç) | 64 | +0.0012 | [-0.0030, +0.0053] | 30 / 3 / 31 | 0.585 |
| B5 / E4 D-BADE − B6 kural | keşifsel (son kazanç) | 64 | -0.0060 | [-0.0118, -0.0009] | 21 / 6 / 37 | 0.035 |

### Duyarlılık: her hücre ayrı gözlem (seed'ler bağımsız sayılırsa)

| Karşılaştırma | Rol | Hücre | Ortalama fark | %95 GA | Kazanan / eşit / kaybeden | p (işaret çevirme) |
|---|---|---:|---:|---|---|---:|
| B5 / E4 D-BADE − B0 / E3 sabit sıra | duyarlılık (cell) | 320 | +0.0217 | [+0.0181, +0.0256] | 183 / 105 / 32 | < 0.001 |
| B5 / E4 D-BADE − B1 rastgele | duyarlılık (cell) | 320 | +0.0130 | [+0.0100, +0.0161] | 141 / 125 / 54 | < 0.001 |
| B5 / E4 D-BADE − B6 kural | duyarlılık (cell) | 320 | +0.0097 | [+0.0069, +0.0126] | 127 / 140 / 53 | < 0.001 |

### Ana karşılaştırmanın kırılımı (B5 / E4 D-BADE − B0 / E3 sabit sıra, AUC_norm; keşifsel)

| Ürün / koşul | Hücre | Ortalama fark | %95 GA | Kazanan / eşit / kaybeden |
|---|---:|---:|---|---|
| capsule | 80 | +0.0166 | [+0.0110, +0.0226] | 42 / 30 / 8 |
| pill | 80 | +0.0119 | [+0.0077, +0.0167] | 36 / 43 / 1 |
| screw | 80 | +0.0478 | [+0.0382, +0.0576] | 57 / 9 / 14 |
| wood | 80 | +0.0108 | [+0.0051, +0.0165] | 48 / 23 / 9 |
| clean | 20 | +0.0203 | [+0.0082, +0.0352] | 13 / 6 / 1 |
| illumination_s1 | 20 | +0.0186 | [+0.0081, +0.0306] | 11 / 8 / 1 |
| illumination_s2 | 20 | +0.0193 | [+0.0044, +0.0362] | 10 / 6 / 4 |
| illumination_s3 | 20 | +0.0132 | [-0.0051, +0.0303] | 10 / 7 / 3 |
| blur_s1 | 20 | +0.0302 | [+0.0143, +0.0497] | 14 / 5 / 1 |
| blur_s2 | 20 | +0.0251 | [+0.0112, +0.0427] | 11 / 7 / 2 |
| blur_s3 | 20 | +0.0242 | [+0.0099, +0.0413] | 10 / 10 / 0 |
| noise_s1 | 20 | +0.0210 | [+0.0093, +0.0355] | 13 / 6 / 1 |
| noise_s2 | 20 | +0.0274 | [+0.0124, +0.0446] | 12 / 5 / 3 |
| noise_s3 | 20 | +0.0163 | [+0.0058, +0.0286] | 8 / 10 / 2 |
| jpeg_s1 | 20 | +0.0263 | [+0.0095, +0.0468] | 11 / 7 / 2 |
| jpeg_s2 | 20 | +0.0261 | [+0.0122, +0.0422] | 14 / 5 / 1 |
| jpeg_s3 | 20 | +0.0237 | [+0.0112, +0.0395] | 12 / 7 / 1 |
| contrast_s1 | 20 | +0.0228 | [+0.0105, +0.0371] | 13 / 5 / 2 |
| contrast_s2 | 20 | +0.0119 | [+0.0040, +0.0217] | 11 / 6 / 3 |
| contrast_s3 | 20 | +0.0215 | [+0.0081, +0.0380] | 10 / 5 / 5 |

## 4. Hücre tablosu

- 2560 hücre; tam tablo JSON dosyasındadır (`cells`).

## 5. dev_confirm doğrulaması (tek seferlik)

- `dev_confirm` küçüktür (ürün başına 16–33 görüntü); yalnız yön kontrolü için kullanılır.
- dev_search'te kazanç gösteren 1389 kampanyanın 746 tanesinde dev_confirm kazancı da pozitif; 643 tanesinde sıfır veya negatif.
- Ortalama dev_search kazancı +0.052; aynı kampanyalarda ortalama dev_confirm kazancı +0.031.

### Son incumbent'ın dev_confirm kazancı (keşifsel; ön kayıtta hipotez değil)

| Karşılaştırma | Rol | Küme | Ortalama fark | %95 GA | Kazanan / eşit / kaybeden | p (işaret çevirme) |
|---|---|---:|---:|---|---|---:|
| B5 / E4 D-BADE − B0 / E3 sabit sıra | keşifsel (dev_confirm) | 64 | +0.0105 | [+0.0017, +0.0196] | 36 / 9 / 19 | 0.027 |
| B5 / E4 D-BADE − B1 rastgele | keşifsel (dev_confirm) | 64 | +0.0101 | [+0.0015, +0.0187] | 36 / 8 / 20 | 0.027 |
| B5 / E4 D-BADE − B6 kural | keşifsel (dev_confirm) | 64 | +0.0062 | [-0.0029, +0.0159] | 35 / 7 / 22 | 0.207 |

## Çalıştırılmayanlar

| Kod | Neden |
|---|---|
| B2_tpe | kapsam dışı |
| B3_single_llm | LLM kullanılmıyor (DEC-005) |
| B4_static_multi_llm | LLM kullanılmıyor (DEC-005) |
