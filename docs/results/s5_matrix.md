# Sprint 5: Ön Kayıtlı Deney Matrisi Sonuçları

- **Protokol:** `protocol_v1` (dondurulmuş, özet `6f148b6143226a38…`) · [DEC-007](../decisions/DEC-007-dbade-protocol-preregistration.md)
- **Kapsam:** capsule · 3 koşul × 3 seed × 8 seçici · tamamlanan 72/72 kampanya
- **Bölüm:** arama yalnız `dev_search`; final test kapalı. Nominal bütçe 22.1 sn.
- Bu dosya `adapt experiment analyze` ile veri tabanından üretilir; elle düzenlenmez.

> **Okuma kılavuzu.** `AUC_norm`: nominal maliyete karşı "o ana kadarki en iyi" AUROC eğrisinin alanı (bütçeye bölünmüş); erken ve ucuz kazanç bu değeri yükseltir. Pratik anlamlı fark eşiği 0.005. 9 hücre ve 3 seed ile güçlü genelleme iddiası kurulmaz. Deterministik seçicilerde seed yalnız banka örneklemesini değiştirir; bağımsız veri tekrarı değildir.

## 1. Seçici özeti

| Seçici | Kampanya | AUC_norm (ort. ± ss) | Son AUROC (ort.) | Kazanç (ort.) | Nominal harcama (sn) | Aday (ort.) | Kabul (ort.) |
|---|---:|---:|---:|---:|---:|---:|---:|
| E1 yalnız veri | 9 | 0.8444 ± 0.0997 | 0.881 | +0.041 | 20.4 | 1.3 | 0.4 |
| E2 yalnız model | 9 | 0.8545 ± 0.1020 | 0.858 | +0.017 | 8.9 | 3.0 | 0.7 |
| B0 / E3 sabit sıra | 9 | 0.8445 ± 0.0998 | 0.886 | +0.045 | 20.5 | 2.2 | 0.6 |
| B1 rastgele | 9 | 0.8450 ± 0.1016 | 0.865 | +0.024 | 18.9 | 2.7 | 0.6 |
| B6 kural | 9 | 0.8492 ± 0.1026 | 0.885 | +0.045 | 16.6 | 2.9 | 0.6 |
| B5 / E4 D-BADE | 9 | 0.8534 ± 0.1026 | 0.855 | +0.015 | 9.4 | 2.1 | 0.6 |
| D-BADE (kalite sinyalsiz) | 9 | 0.8534 ± 0.1026 | 0.855 | +0.015 | 9.1 | 2.1 | 0.6 |
| D-BADE (maliyet terimsiz) | 9 | 0.8508 ± 0.1026 | 0.885 | +0.045 | 12.2 | 1.8 | 0.6 |

## 2. Ön kayıtlı karşılaştırmalar (AUC_norm, Holm düzeltmeli)

| Karşılaştırma | Rol | Hücre | Ortalama fark | %95 GA | Kazanan / eşit / kaybeden | p (işaret çevirme) | p (Holm) |
|---|---|---:|---:|---|---|---:|---:|
| B5 / E4 D-BADE − B0 / E3 sabit sıra | ana | 9 | +0.0089 | [-0.0014, +0.0201] | 4 / 4 / 1 | 0.188 | 0.562 |
| B5 / E4 D-BADE − B1 rastgele | ikincil | 9 | +0.0084 | [-0.0019, +0.0199] | 3 / 4 / 2 | 0.250 | 0.562 |
| B5 / E4 D-BADE − B6 kural | ikincil | 9 | +0.0042 | [-0.0033, +0.0123] | 3 / 5 / 1 | 0.375 | 0.562 |

## 3. Keşifsel karşılaştırmalar (düzeltme yok; hipotez üretir, kanıt değil)

### AUC_norm

| Karşılaştırma | Rol | Hücre | Ortalama fark | %95 GA | Kazanan / eşit / kaybeden | p (işaret çevirme) |
|---|---|---:|---:|---|---|---:|
| B5 / E4 D-BADE − D-BADE (kalite sinyalsiz) | keşifsel | 9 | +0.0000 | [+0.0000, +0.0000] | 0 / 9 / 0 | 1.000 |
| B5 / E4 D-BADE − D-BADE (maliyet terimsiz) | keşifsel | 9 | +0.0026 | [-0.0041, +0.0102] | 2 / 6 / 1 | 0.750 |
| B5 / E4 D-BADE − E1 yalnız veri | keşifsel | 9 | +0.0090 | [-0.0013, +0.0203] | 4 / 4 / 1 | 0.188 |
| B5 / E4 D-BADE − E2 yalnız model | keşifsel | 9 | -0.0011 | [-0.0026, +0.0000] | 0 / 7 / 2 | 0.500 |
| B0 / E3 sabit sıra − B1 rastgele | keşifsel | 9 | -0.0005 | [-0.0030, +0.0018] | 3 / 4 / 2 | 0.750 |
| B6 kural − B0 / E3 sabit sıra | keşifsel | 9 | +0.0047 | [-0.0002, +0.0133] | 2 / 6 / 1 | 0.500 |

### Son incumbent kazancı (dev_search)

| Karşılaştırma | Rol | Hücre | Ortalama fark | %95 GA | Kazanan / eşit / kaybeden | p (işaret çevirme) |
|---|---|---:|---:|---|---|---:|
| B5 / E4 D-BADE − B0 / E3 sabit sıra | keşifsel (son kazanç) | 9 | -0.0305 | [-0.0738, +0.0019] | 1 / 5 / 3 | 0.250 |
| B5 / E4 D-BADE − B1 rastgele | keşifsel (son kazanç) | 9 | -0.0096 | [-0.0540, +0.0195] | 3 / 4 / 2 | 0.938 |
| B5 / E4 D-BADE − B6 kural | keşifsel (son kazanç) | 9 | -0.0302 | [-0.0716, +0.0000] | 0 / 7 / 2 | 0.500 |

## 4. Hücre tablosu

| Koşul | Seed | Seçici | Başlangıç | Son | Kazanç | AUC_norm | Nominal (sn) | Aday / kabul | dev_confirm kazancı | Durma nedeni |
|---|---:|---|---:|---:|---:|---:|---:|---|---:|---|
| blur_s1 | 11 | E1 yalnız veri | 0.933 | 0.933 | +0.000 | 0.9333 | 19.9 | 1 / 0 | +0.000 | Bütçeye sığan aday kalmadı (kalan 2.2 sn). |
| blur_s1 | 11 | E2 yalnız model | 0.933 | 0.933 | +0.000 | 0.9333 | 9.7 | 3 / 0 | +0.000 | Art arda 3 aday kabul edilmedi. |
| blur_s1 | 11 | B0 / E3 sabit sıra | 0.933 | 0.933 | +0.000 | 0.9333 | 20.1 | 3 / 0 | +0.000 | Art arda 3 aday kabul edilmedi. |
| blur_s1 | 11 | B1 rastgele | 0.933 | 0.933 | +0.000 | 0.9333 | 17.5 | 3 / 0 | +0.000 | Art arda 3 aday kabul edilmedi. |
| blur_s1 | 11 | B6 kural | 0.933 | 0.933 | +0.000 | 0.9333 | 17.6 | 3 / 0 | +0.000 | Art arda 3 aday kabul edilmedi. |
| blur_s1 | 11 | B5 / E4 D-BADE | 0.933 | 0.933 | +0.000 | 0.9333 | 8.4 | 2 / 0 | +0.000 | Dur: umut veren aday yok (en yüksek iyimser kazanım -0.0379 < 0.005). Bütçe tüketilmedi. |
| blur_s1 | 11 | D-BADE (kalite sinyalsiz) | 0.933 | 0.933 | +0.000 | 0.9333 | 8.4 | 2 / 0 | +0.000 | Dur: umut veren aday yok (en yüksek iyimser kazanım -0.0290 < 0.005). Bütçe tüketilmedi. |
| blur_s1 | 11 | D-BADE (maliyet terimsiz) | 0.933 | 0.933 | +0.000 | 0.9333 | 8.4 | 2 / 0 | +0.000 | Dur: umut veren aday yok (en yüksek iyimser kazanım -0.0379 < 0.005). Bütçe tüketilmedi. |
| blur_s1 | 12 | E1 yalnız veri | 0.864 | 0.874 | +0.010 | 0.8652 | 19.9 | 1 / 1 | +0.010 | Bütçeye sığan aday kalmadı (kalan 2.2 sn). |
| blur_s1 | 12 | E2 yalnız model | 0.864 | 0.899 | +0.035 | 0.8953 | 9.9 | 3 / 2 | +0.181 | Denenecek aday kalmadı. |
| blur_s1 | 12 | B0 / E3 sabit sıra | 0.864 | 0.874 | +0.010 | 0.8652 | 19.9 | 1 / 1 | +0.010 | Bütçeye sığan aday kalmadı (kalan 2.2 sn). |
| blur_s1 | 12 | B1 rastgele | 0.864 | 0.864 | +0.000 | 0.8642 | 18.8 | 3 / 0 | +0.000 | Art arda 3 aday kabul edilmedi. |
| blur_s1 | 12 | B6 kural | 0.864 | 0.891 | +0.027 | 0.8698 | 17.7 | 4 / 1 | +0.038 | Aday sınırına ulaşıldı (4). |
| blur_s1 | 12 | B5 / E4 D-BADE | 0.864 | 0.891 | +0.027 | 0.8912 | 8.4 | 2 / 1 | +0.038 | Dur: umut veren aday yok (en yüksek iyimser kazanım -0.0095 < 0.005). Bütçe tüketilmedi. |
| blur_s1 | 12 | D-BADE (kalite sinyalsiz) | 0.864 | 0.891 | +0.027 | 0.8912 | 8.4 | 2 / 1 | +0.038 | Dur: umut veren aday yok (en yüksek iyimser kazanım -0.0006 < 0.005). Bütçe tüketilmedi. |
| blur_s1 | 12 | D-BADE (maliyet terimsiz) | 0.864 | 0.891 | +0.027 | 0.8912 | 8.4 | 2 / 1 | +0.038 | Dur: umut veren aday yok (en yüksek iyimser kazanım -0.0095 < 0.005). Bütçe tüketilmedi. |
| blur_s1 | 13 | E1 yalnız veri | 0.884 | 0.914 | +0.030 | 0.8869 | 19.9 | 1 / 1 | +0.029 | Bütçeye sığan aday kalmadı (kalan 2.2 sn). |
| blur_s1 | 13 | E2 yalnız model | 0.884 | 0.894 | +0.010 | 0.8938 | 9.9 | 3 / 1 | -0.048 | Denenecek aday kalmadı. |
| blur_s1 | 13 | B0 / E3 sabit sıra | 0.884 | 0.914 | +0.030 | 0.8869 | 19.9 | 1 / 1 | +0.029 | Bütçeye sığan aday kalmadı (kalan 2.2 sn). |
| blur_s1 | 13 | B1 rastgele | 0.884 | 0.909 | +0.025 | 0.8951 | 20.1 | 2 / 2 | +0.000 | Bütçeye sığan aday kalmadı (kalan 2.0 sn). |
| blur_s1 | 13 | B6 kural | 0.884 | 0.894 | +0.010 | 0.8860 | 17.7 | 4 / 1 | -0.048 | Aday sınırına ulaşıldı (4). |
| blur_s1 | 13 | B5 / E4 D-BADE | 0.884 | 0.894 | +0.010 | 0.8938 | 8.4 | 2 / 1 | -0.048 | Dur: umut veren aday yok (en yüksek iyimser kazanım -0.0181 < 0.005). Bütçe tüketilmedi. |
| blur_s1 | 13 | D-BADE (kalite sinyalsiz) | 0.884 | 0.894 | +0.010 | 0.8938 | 8.4 | 2 / 1 | -0.048 | Dur: umut veren aday yok (en yüksek iyimser kazanım -0.0093 < 0.005). Bütçe tüketilmedi. |
| blur_s1 | 13 | D-BADE (maliyet terimsiz) | 0.884 | 0.894 | +0.010 | 0.8938 | 8.4 | 2 / 1 | -0.048 | Dur: umut veren aday yok (en yüksek iyimser kazanım -0.0181 < 0.005). Bütçe tüketilmedi. |
| clean | 11 | E1 yalnız veri | 0.943 | 0.943 | +0.000 | 0.9432 | 21.5 | 2 / 0 | +0.000 | Bütçeye sığan aday kalmadı (kalan 0.6 sn). |
| clean | 11 | E2 yalnız model | 0.943 | 0.943 | +0.000 | 0.9432 | 7.1 | 3 / 0 | +0.000 | Art arda 3 aday kabul edilmedi. |
| clean | 11 | B0 / E3 sabit sıra | 0.943 | 0.943 | +0.000 | 0.9432 | 21.5 | 3 / 0 | +0.000 | Art arda 3 aday kabul edilmedi. |
| clean | 11 | B1 rastgele | 0.943 | 0.943 | +0.000 | 0.9432 | 21.9 | 3 / 0 | +0.000 | Art arda 3 aday kabul edilmedi. |
| clean | 11 | B6 kural | 0.943 | 0.943 | +0.000 | 0.9432 | 7.1 | 3 / 0 | +0.000 | Art arda 3 aday kabul edilmedi. |
| clean | 11 | B5 / E4 D-BADE | 0.943 | 0.943 | +0.000 | 0.9432 | 8.3 | 2 / 0 | +0.000 | Dur: umut veren aday yok (en yüksek iyimser kazanım -0.0300 < 0.005). Bütçe tüketilmedi. |
| clean | 11 | D-BADE (kalite sinyalsiz) | 0.943 | 0.943 | +0.000 | 0.9432 | 8.3 | 2 / 0 | +0.000 | Dur: umut veren aday yok (en yüksek iyimser kazanım -0.0265 < 0.005). Bütçe tüketilmedi. |
| clean | 11 | D-BADE (maliyet terimsiz) | 0.943 | 0.943 | +0.000 | 0.9432 | 8.3 | 2 / 0 | +0.000 | Dur: umut veren aday yok (en yüksek iyimser kazanım -0.0300 < 0.005). Bütçe tüketilmedi. |
| clean | 12 | E1 yalnız veri | 0.884 | 0.884 | +0.000 | 0.8840 | 21.5 | 2 / 0 | +0.000 | Bütçeye sığan aday kalmadı (kalan 0.6 sn). |
| clean | 12 | E2 yalnız model | 0.884 | 0.923 | +0.040 | 0.9233 | 7.2 | 3 / 1 | +0.048 | Denenecek aday kalmadı. |
| clean | 12 | B0 / E3 sabit sıra | 0.884 | 0.923 | +0.040 | 0.8850 | 21.6 | 4 / 1 | +0.048 | Aday sınırına ulaşıldı (4). |
| clean | 12 | B1 rastgele | 0.884 | 0.891 | +0.007 | 0.8890 | 20.8 | 3 / 1 | +0.095 | Bütçeye sığan aday kalmadı (kalan 1.3 sn). |
| clean | 12 | B6 kural | 0.884 | 0.923 | +0.040 | 0.9233 | 21.9 | 4 / 1 | +0.048 | Aday sınırına ulaşıldı (4). |
| clean | 12 | B5 / E4 D-BADE | 0.884 | 0.923 | +0.040 | 0.9233 | 8.3 | 2 / 1 | +0.048 | Dur: umut veren aday yok (en yüksek iyimser kazanım +0.0021 < 0.005). Bütçe tüketilmedi. |
| clean | 12 | D-BADE (kalite sinyalsiz) | 0.884 | 0.923 | +0.040 | 0.9233 | 15.3 | 3 / 1 | +0.048 | Dur: umut veren aday yok (en yüksek iyimser kazanım +0.0013 < 0.005). Bütçe tüketilmedi. |
| clean | 12 | D-BADE (maliyet terimsiz) | 0.884 | 0.923 | +0.040 | 0.9087 | 8.3 | 2 / 1 | +0.048 | Dur: umut veren aday yok (en yüksek iyimser kazanım +0.0021 < 0.005). Bütçe tüketilmedi. |
| clean | 13 | E1 yalnız veri | 0.938 | 0.938 | +0.000 | 0.9383 | 21.5 | 2 / 0 | +0.000 | Bütçeye sığan aday kalmadı (kalan 0.6 sn). |
| clean | 13 | E2 yalnız model | 0.938 | 0.938 | +0.000 | 0.9383 | 7.1 | 3 / 0 | +0.000 | Art arda 3 aday kabul edilmedi. |
| clean | 13 | B0 / E3 sabit sıra | 0.938 | 0.938 | +0.000 | 0.9383 | 21.5 | 3 / 0 | +0.000 | Art arda 3 aday kabul edilmedi. |
| clean | 13 | B1 rastgele | 0.938 | 0.938 | +0.000 | 0.9383 | 14.8 | 3 / 0 | +0.000 | Art arda 3 aday kabul edilmedi. |
| clean | 13 | B6 kural | 0.938 | 0.938 | +0.000 | 0.9383 | 7.1 | 3 / 0 | +0.000 | Art arda 3 aday kabul edilmedi. |
| clean | 13 | B5 / E4 D-BADE | 0.938 | 0.938 | +0.000 | 0.9383 | 8.3 | 2 / 0 | +0.000 | Dur: umut veren aday yok (en yüksek iyimser kazanım -0.0177 < 0.005). Bütçe tüketilmedi. |
| clean | 13 | D-BADE (kalite sinyalsiz) | 0.938 | 0.938 | +0.000 | 0.9383 | 8.3 | 2 / 0 | +0.000 | Dur: umut veren aday yok (en yüksek iyimser kazanım -0.0142 < 0.005). Bütçe tüketilmedi. |
| clean | 13 | D-BADE (maliyet terimsiz) | 0.938 | 0.938 | +0.000 | 0.9383 | 8.3 | 2 / 0 | +0.000 | Dur: umut veren aday yok (en yüksek iyimser kazanım -0.0177 < 0.005). Bütçe tüketilmedi. |
| illumination_s1 | 11 | E1 yalnız veri | 0.714 | 0.714 | +0.000 | 0.7136 | 19.9 | 1 / 0 | +0.000 | Bütçeye sığan aday kalmadı (kalan 2.2 sn). |
| illumination_s1 | 11 | E2 yalnız model | 0.714 | 0.714 | +0.000 | 0.7136 | 9.7 | 3 / 0 | +0.000 | Art arda 3 aday kabul edilmedi. |
| illumination_s1 | 11 | B0 / E3 sabit sıra | 0.714 | 0.714 | +0.000 | 0.7136 | 20.1 | 3 / 0 | +0.000 | Art arda 3 aday kabul edilmedi. |
| illumination_s1 | 11 | B1 rastgele | 0.714 | 0.714 | +0.000 | 0.7136 | 17.5 | 3 / 0 | +0.000 | Art arda 3 aday kabul edilmedi. |
| illumination_s1 | 11 | B6 kural | 0.714 | 0.714 | +0.000 | 0.7136 | 20.1 | 3 / 0 | +0.000 | Art arda 3 aday kabul edilmedi. |
| illumination_s1 | 11 | B5 / E4 D-BADE | 0.714 | 0.714 | +0.000 | 0.7136 | 8.4 | 2 / 0 | +0.000 | Dur: umut veren aday yok (en yüksek iyimser kazanım +0.0045 < 0.005). Bütçe tüketilmedi. |
| illumination_s1 | 11 | D-BADE (kalite sinyalsiz) | 0.714 | 0.714 | +0.000 | 0.7136 | 8.4 | 2 / 0 | +0.000 | Dur: umut veren aday yok (en yüksek iyimser kazanım -0.0328 < 0.005). Bütçe tüketilmedi. |
| illumination_s1 | 11 | D-BADE (maliyet terimsiz) | 0.714 | 0.714 | +0.000 | 0.7136 | 20.0 | 2 / 0 | +0.000 | Dur: umut veren aday yok (en yüksek iyimser kazanım -0.0752 < 0.005). Bütçe tüketilmedi. |
| illumination_s1 | 12 | E1 yalnız veri | 0.696 | 0.854 | +0.158 | 0.7121 | 19.9 | 1 / 1 | +0.286 | Bütçeye sığan aday kalmadı (kalan 2.2 sn). |
| illumination_s1 | 12 | E2 yalnız model | 0.696 | 0.768 | +0.072 | 0.7436 | 9.9 | 3 / 2 | +0.448 | Denenecek aday kalmadı. |
| illumination_s1 | 12 | B0 / E3 sabit sıra | 0.696 | 0.854 | +0.158 | 0.7121 | 19.9 | 1 / 1 | +0.286 | Bütçeye sığan aday kalmadı (kalan 2.2 sn). |
| illumination_s1 | 12 | B1 rastgele | 0.696 | 0.714 | +0.017 | 0.7062 | 18.7 | 2 / 1 | +0.305 | Bütçeye sığan aday kalmadı (kalan 3.4 sn). |
| illumination_s1 | 12 | B6 kural | 0.696 | 0.854 | +0.158 | 0.7121 | 19.9 | 1 / 1 | +0.286 | Bütçeye sığan aday kalmadı (kalan 2.2 sn). |
| illumination_s1 | 12 | B5 / E4 D-BADE | 0.696 | 0.753 | +0.057 | 0.7379 | 8.4 | 2 / 2 | +0.257 | Dur: umut veren aday yok (en yüksek iyimser kazanım -0.0233 < 0.005). Bütçe tüketilmedi. |
| illumination_s1 | 12 | D-BADE (kalite sinyalsiz) | 0.696 | 0.753 | +0.057 | 0.7379 | 8.4 | 2 / 2 | +0.257 | Dur: umut veren aday yok (en yüksek iyimser kazanım -0.0140 < 0.005). Bütçe tüketilmedi. |
| illumination_s1 | 12 | D-BADE (maliyet terimsiz) | 0.696 | 0.854 | +0.158 | 0.7121 | 19.9 | 1 / 1 | +0.286 | Bütçeye sığan aday kalmadı (kalan 2.2 sn). |
| illumination_s1 | 13 | E1 yalnız veri | 0.706 | 0.877 | +0.170 | 0.7232 | 19.9 | 1 / 1 | +0.200 | Bütçeye sığan aday kalmadı (kalan 2.2 sn). |
| illumination_s1 | 13 | E2 yalnız model | 0.706 | 0.706 | +0.000 | 0.7062 | 9.7 | 3 / 0 | +0.000 | Art arda 3 aday kabul edilmedi. |
| illumination_s1 | 13 | B0 / E3 sabit sıra | 0.706 | 0.877 | +0.170 | 0.7232 | 19.9 | 1 / 1 | +0.200 | Bütçeye sığan aday kalmadı (kalan 2.2 sn). |
| illumination_s1 | 13 | B1 rastgele | 0.706 | 0.877 | +0.170 | 0.7220 | 20.0 | 2 / 1 | +0.200 | Bütçeye sığan aday kalmadı (kalan 2.1 sn). |
| illumination_s1 | 13 | B6 kural | 0.706 | 0.877 | +0.170 | 0.7232 | 19.9 | 1 / 1 | +0.200 | Bütçeye sığan aday kalmadı (kalan 2.2 sn). |
| illumination_s1 | 13 | B5 / E4 D-BADE | 0.706 | 0.706 | +0.000 | 0.7062 | 17.9 | 3 / 0 | +0.000 | Art arda 3 aday kabul edilmedi. |
| illumination_s1 | 13 | D-BADE (kalite sinyalsiz) | 0.706 | 0.706 | +0.000 | 0.7062 | 8.4 | 2 / 0 | +0.000 | Dur: umut veren aday yok (en yüksek iyimser kazanım -0.0093 < 0.005). Bütçe tüketilmedi. |
| illumination_s1 | 13 | D-BADE (maliyet terimsiz) | 0.706 | 0.877 | +0.170 | 0.7232 | 19.9 | 1 / 1 | +0.200 | Bütçeye sığan aday kalmadı (kalan 2.2 sn). |

## 5. dev_confirm doğrulaması (tek seferlik)

- `dev_confirm` küçüktür (26 görüntü); yalnız yön kontrolü için kullanılır.
- dev_search'te kazanç gösteren 35 kampanyanın 29 tanesinde dev_confirm kazancı da pozitif; 6 tanesinde sıfır veya negatif.
- Ortalama dev_search kazancı +0.064; aynı kampanyalarda ortalama dev_confirm kazancı +0.113.

## Çalıştırılmayanlar

| Kod | Neden |
|---|---|
| B2_tpe | kapsam dışı |
| B3_single_llm | LLM kullanılmıyor (DEC-005) |
| B4_static_multi_llm | LLM kullanılmıyor (DEC-005) |
