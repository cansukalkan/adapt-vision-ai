# Final Değerlendirme Sonuçları (`final_v1`)

- **Paket:** `final_v1`, dondurulma 2026-11-16T11:14:57+00:00, özet `f880d9cb0f8e73a0…` · [DEC-008](../decisions/DEC-008-final-evaluation-protocol.md)
- **Protokol:** `protocol_v1` (özet `6f148b6143226a38…`) · split özeti `d3aec4edee3c6bc5…`
- Final test **bir kez** açıldı; bu dosya `adapt final report` ile veri tabanındaki tekil kayıttan üretilir.

## 1. Muayene modeli (temiz, final test)

| Kategori | Model | AUROC | %95 GA | Görüntü (kusurlu) | pixel-AUROC |
|---|---|---:|---|---|---:|
| capsule | Klasik referans | 0.770 | [0.618, 0.904] | 52 (43) | 0.965 |
| capsule | MobileNetV3 + patch-NN | 0.842 | [0.700, 0.964] | 52 (43) | 0.984 |
| tile | Klasik referans | 0.952 | [0.882, 1.000] | 45 (32) | 0.870 |
| tile | MobileNetV3 + patch-NN | 0.909 | [0.808, 0.978] | 45 (32) | 0.905 |
| zipper | Klasik referans | 0.676 | [0.483, 0.843] | 60 (47) | 0.909 |
| zipper | MobileNetV3 + patch-NN | 0.784 | [0.601, 0.933] | 60 (47) | 0.952 |

## 2. Ön kayıtlı karşılaştırmalar (final kazancı, Holm düzeltmeli)

Final kazancı = AUROC_final(son incumbent) − AUROC_final(E0, aynı koşul ve seed).

| Karşılaştırma | Rol | Hücre | Ortalama fark | %95 GA | Kazanan / eşit / kaybeden | p (Holm) |
|---|---|---:|---:|---|---|---:|
| B5 / E4 D-BADE − B0 / E3 sabit sıra | ana | 9 | -0.0393 | [-0.0973, +0.0037] | 1 / 5 / 3 | 1.000 |
| B5 / E4 D-BADE − B1 rastgele | ikincil | 9 | -0.0135 | [-0.0525, +0.0115] | 2 / 5 / 2 | 1.000 |
| B5 / E4 D-BADE − B6 kural | ikincil | 9 | -0.0405 | [-0.0985, +0.0000] | 0 / 7 / 2 | 1.000 |

Pratik anlamlı fark eşiği: 0.005.

## 3. Seçici özeti (final; keşifsel)

| Seçici | Kampanya | Final AUROC (ort.) | Final kazancı (ort.) | Geliştirme kazancının işareti finalde korunan |
|---|---:|---:|---:|---|
| E1 yalnız veri | 9 | 0.818 | +0.051 | 4/4 |
| E2 yalnız model | 9 | 0.781 | +0.014 | 3/4 |
| B0 / E3 sabit sıra | 9 | 0.819 | +0.053 | 5/5 |
| B1 rastgele | 9 | 0.794 | +0.027 | 3/4 |
| B6 kural | 9 | 0.821 | +0.054 | 5/5 |
| B5 / E4 D-BADE | 9 | 0.780 | +0.013 | 4/4 |
| D-BADE (kalite sinyalsiz) | 9 | 0.780 | +0.013 | 4/4 |
| D-BADE (maliyet terimsiz) | 9 | 0.821 | +0.054 | 5/5 |

## 4. Hücre tablosu

| Koşul | Seed | Seçici | Final E0 | Final incumbent | Final kazancı | Geliştirme kazancı |
|---|---:|---|---:|---:|---:|---:|
| blur_s1 | 11 | E1 yalnız veri | 0.827 | 0.827 | +0.000 | +0.000 |
| blur_s1 | 11 | E2 yalnız model | 0.827 | 0.827 | +0.000 | +0.000 |
| blur_s1 | 11 | B0 / E3 sabit sıra | 0.827 | 0.827 | +0.000 | +0.000 |
| blur_s1 | 11 | B1 rastgele | 0.827 | 0.827 | +0.000 | +0.000 |
| blur_s1 | 11 | B6 kural | 0.827 | 0.827 | +0.000 | +0.000 |
| blur_s1 | 11 | B5 / E4 D-BADE | 0.827 | 0.827 | +0.000 | +0.000 |
| blur_s1 | 11 | D-BADE (kalite sinyalsiz) | 0.827 | 0.827 | +0.000 | +0.000 |
| blur_s1 | 11 | D-BADE (maliyet terimsiz) | 0.827 | 0.827 | +0.000 | +0.000 |
| blur_s1 | 12 | E1 yalnız veri | 0.845 | 0.850 | +0.005 | +0.010 |
| blur_s1 | 12 | E2 yalnız model | 0.845 | 0.817 | -0.028 | +0.035 |
| blur_s1 | 12 | B0 / E3 sabit sıra | 0.845 | 0.850 | +0.005 | +0.010 |
| blur_s1 | 12 | B1 rastgele | 0.845 | 0.845 | +0.000 | +0.000 |
| blur_s1 | 12 | B6 kural | 0.845 | 0.873 | +0.028 | +0.027 |
| blur_s1 | 12 | B5 / E4 D-BADE | 0.845 | 0.873 | +0.028 | +0.027 |
| blur_s1 | 12 | D-BADE (kalite sinyalsiz) | 0.845 | 0.873 | +0.028 | +0.027 |
| blur_s1 | 12 | D-BADE (maliyet terimsiz) | 0.845 | 0.873 | +0.028 | +0.027 |
| blur_s1 | 13 | E1 yalnız veri | 0.788 | 0.827 | +0.039 | +0.030 |
| blur_s1 | 13 | E2 yalnız model | 0.788 | 0.814 | +0.026 | +0.010 |
| blur_s1 | 13 | B0 / E3 sabit sıra | 0.788 | 0.827 | +0.039 | +0.030 |
| blur_s1 | 13 | B1 rastgele | 0.788 | 0.829 | +0.041 | +0.025 |
| blur_s1 | 13 | B6 kural | 0.788 | 0.814 | +0.026 | +0.010 |
| blur_s1 | 13 | B5 / E4 D-BADE | 0.788 | 0.814 | +0.026 | +0.010 |
| blur_s1 | 13 | D-BADE (kalite sinyalsiz) | 0.788 | 0.814 | +0.026 | +0.010 |
| blur_s1 | 13 | D-BADE (maliyet terimsiz) | 0.788 | 0.814 | +0.026 | +0.010 |
| clean | 11 | E1 yalnız veri | 0.829 | 0.829 | +0.000 | +0.000 |
| clean | 11 | E2 yalnız model | 0.829 | 0.829 | +0.000 | +0.000 |
| clean | 11 | B0 / E3 sabit sıra | 0.829 | 0.829 | +0.000 | +0.000 |
| clean | 11 | B1 rastgele | 0.829 | 0.829 | +0.000 | +0.000 |
| clean | 11 | B6 kural | 0.829 | 0.829 | +0.000 | +0.000 |
| clean | 11 | B5 / E4 D-BADE | 0.829 | 0.829 | +0.000 | +0.000 |
| clean | 11 | D-BADE (kalite sinyalsiz) | 0.829 | 0.829 | +0.000 | +0.000 |
| clean | 11 | D-BADE (maliyet terimsiz) | 0.829 | 0.829 | +0.000 | +0.000 |
| clean | 12 | E1 yalnız veri | 0.860 | 0.860 | +0.000 | +0.000 |
| clean | 12 | E2 yalnız model | 0.860 | 0.873 | +0.013 | +0.040 |
| clean | 12 | B0 / E3 sabit sıra | 0.860 | 0.873 | +0.013 | +0.040 |
| clean | 12 | B1 rastgele | 0.860 | 0.850 | -0.010 | +0.007 |
| clean | 12 | B6 kural | 0.860 | 0.873 | +0.013 | +0.040 |
| clean | 12 | B5 / E4 D-BADE | 0.860 | 0.873 | +0.013 | +0.040 |
| clean | 12 | D-BADE (kalite sinyalsiz) | 0.860 | 0.873 | +0.013 | +0.040 |
| clean | 12 | D-BADE (maliyet terimsiz) | 0.860 | 0.873 | +0.013 | +0.040 |
| clean | 13 | E1 yalnız veri | 0.817 | 0.817 | +0.000 | +0.000 |
| clean | 13 | E2 yalnız model | 0.817 | 0.817 | +0.000 | +0.000 |
| clean | 13 | B0 / E3 sabit sıra | 0.817 | 0.817 | +0.000 | +0.000 |
| clean | 13 | B1 rastgele | 0.817 | 0.817 | +0.000 | +0.000 |
| clean | 13 | B6 kural | 0.817 | 0.817 | +0.000 | +0.000 |
| clean | 13 | B5 / E4 D-BADE | 0.817 | 0.817 | +0.000 | +0.000 |
| clean | 13 | D-BADE (kalite sinyalsiz) | 0.817 | 0.817 | +0.000 | +0.000 |
| clean | 13 | D-BADE (maliyet terimsiz) | 0.817 | 0.817 | +0.000 | +0.000 |
| illumination_s1 | 11 | E1 yalnız veri | 0.667 | 0.667 | +0.000 | +0.000 |
| illumination_s1 | 11 | E2 yalnız model | 0.667 | 0.667 | +0.000 | +0.000 |
| illumination_s1 | 11 | B0 / E3 sabit sıra | 0.667 | 0.667 | +0.000 | +0.000 |
| illumination_s1 | 11 | B1 rastgele | 0.667 | 0.667 | +0.000 | +0.000 |
| illumination_s1 | 11 | B6 kural | 0.667 | 0.667 | +0.000 | +0.000 |
| illumination_s1 | 11 | B5 / E4 D-BADE | 0.667 | 0.667 | +0.000 | +0.000 |
| illumination_s1 | 11 | D-BADE (kalite sinyalsiz) | 0.667 | 0.667 | +0.000 | +0.000 |
| illumination_s1 | 11 | D-BADE (maliyet terimsiz) | 0.667 | 0.667 | +0.000 | +0.000 |
| illumination_s1 | 12 | E1 yalnız veri | 0.620 | 0.881 | +0.261 | +0.158 |
| illumination_s1 | 12 | E2 yalnız model | 0.620 | 0.739 | +0.119 | +0.072 |
| illumination_s1 | 12 | B0 / E3 sabit sıra | 0.620 | 0.881 | +0.261 | +0.158 |
| illumination_s1 | 12 | B1 rastgele | 0.620 | 0.674 | +0.054 | +0.017 |
| illumination_s1 | 12 | B6 kural | 0.620 | 0.881 | +0.261 | +0.158 |
| illumination_s1 | 12 | B5 / E4 D-BADE | 0.620 | 0.674 | +0.054 | +0.057 |
| illumination_s1 | 12 | D-BADE (kalite sinyalsiz) | 0.620 | 0.674 | +0.054 | +0.057 |
| illumination_s1 | 12 | D-BADE (maliyet terimsiz) | 0.620 | 0.881 | +0.261 | +0.158 |
| illumination_s1 | 13 | E1 yalnız veri | 0.646 | 0.804 | +0.158 | +0.170 |
| illumination_s1 | 13 | E2 yalnız model | 0.646 | 0.646 | +0.000 | +0.000 |
| illumination_s1 | 13 | B0 / E3 sabit sıra | 0.646 | 0.804 | +0.158 | +0.170 |
| illumination_s1 | 13 | B1 rastgele | 0.646 | 0.804 | +0.158 | +0.170 |
| illumination_s1 | 13 | B6 kural | 0.646 | 0.804 | +0.158 | +0.170 |
| illumination_s1 | 13 | B5 / E4 D-BADE | 0.646 | 0.646 | +0.000 | +0.000 |
| illumination_s1 | 13 | D-BADE (kalite sinyalsiz) | 0.646 | 0.646 | +0.000 | +0.000 |
| illumination_s1 | 13 | D-BADE (maliyet terimsiz) | 0.646 | 0.804 | +0.158 | +0.170 |

## Sınırlar (DEC-008 Karar 6)

- Tek ana kategori (capsule) ve 9 (koşul, seed) hücresi; güçlü genelleme yok.
- Deterministik seçicilerde seed yalnız banka/sinyal örneklemesini değiştirir.
- D-BADE parametreleri Sprint 3 pilotundan sonra seçildi.
- B2 (TPE), B3 (tek LLM), B4 (statik çok LLM ajan) çalıştırılmadı.
- Final bootstrap'ı görüntü düzeyindedir; MVTec AD'de parça/ekipman grubu bilgisi yoktur.
