# Geliştirme Ölçümleri: Sprint 2 (dev_search)

> **Bu bir geliştirme ölçümüdür, tezin final sonucu değildir.** Yalnız `dev_search` bölmesi kullanıldı; `dev_confirm` ve `final_test` hiç ölçülmedi (needs §12.4).

- Split: `split_v1` (özet `d3aec4edee3c6bc5…`), ana kategori capsule ([DEC-003](../decisions/DEC-003-category-and-split-lock.md))
- Normal banka: kategori başına 90 eğitim görüntüsü, en fazla 5.000 patch; 10 ayrı normal görüntü referans için
- Pixel-AUROC 256×256 çözünürlükte hesaplandı
- Güven aralığı: %95, katmanlı bootstrap (2.000 tekrar)
- Yeniden üretmek için: `uv run adapt eval dev --category <kat> --model <model>` ve `uv run python scripts/render_dev_report.py`

## Özet

| Kategori | Model | Görüntü (kusurlu / normal) | AUROC [%95 GA] | AUPRC | Pixel-AUROC | ms/görüntü |
|---|---|---|---|---:|---:|---:|
| capsule | MobileNetV3 + patch-NN | 45 / 9 | **0,852** [0,714–0,960] | 0,967 | 0,983 | 70.9 |
| capsule | Klasik (renk + kenar) | 45 / 9 | **0,706** [0,536–0,857] | 0,933 | 0,967 | 56.3 |
| tile | MobileNetV3 + patch-NN | 35 / 13 | **0,956** [0,888–1,000] | 0,983 | 0,927 | 54.6 |
| tile | Klasik (renk + kenar) | 35 / 13 | **0,905** [0,802–0,980] | 0,963 | 0,854 | 48.6 |
| zipper | MobileNetV3 + patch-NN | 49 / 13 | **0,947** [0,871–0,994] | 0,985 | 0,962 | 46.4 |
| zipper | Klasik (renk + kenar) | 49 / 13 | **0,856** [0,738–0,943] | 0,959 | 0,921 | 37.8 |

## Kusur türüne göre AUROC (her tür, bölmedeki bütün normallere karşı)

### capsule

| Kusur türü | Örnek | MobileNetV3 | Klasik |
|---|---:|---:|---:|
| `crack` | 10 | 0,844 | 0,711 |
| `faulty_imprint` | 9 | 0,840 | 0,617 |
| `poke` | 9 | 0,815 | 0,593 |
| `scratch` | 9 | 0,778 | 0,642 |
| `squeeze` | 8 | 1,000 | 1,000 |

### tile

| Kusur türü | Örnek | MobileNetV3 | Klasik |
|---|---:|---:|---:|
| `crack` | 8 | 1,000 | 0,990 |
| `glue_strip` | 7 | 0,934 | 0,868 |
| `gray_stroke` | 7 | 0,934 | 0,978 |
| `oil` | 7 | 0,989 | 0,879 |
| `rough` | 6 | 0,910 | 0,782 |

### zipper

| Kusur türü | Örnek | MobileNetV3 | Klasik |
|---|---:|---:|---:|
| `broken_teeth` | 7 | 0,967 | 0,802 |
| `combined` | 7 | 0,989 | 0,967 |
| `fabric_border` | 7 | 1,000 | 1,000 |
| `fabric_interior` | 7 | 0,901 | 0,714 |
| `rough` | 7 | 0,989 | 0,857 |
| `split_teeth` | 7 | 0,890 | 0,912 |
| `squeezed_teeth` | 7 | 0,890 | 0,736 |

## Nasıl okunmalı?

- **AUROC** ana metriktir: 1,0 kusursuz sıralama, 0,5 yazı tura.
- **AUPRC** kusur oranına bağlıdır. Bu bölmelerde görüntülerin %70–83'ü kusurlu olduğu için AUPRC doğal olarak yüksektir; tek başına yorumlanmamalıdır.
- Normal görüntü sayısı az (9–13) olduğu için güven aralıkları geniştir. İki model arasındaki farklar bu aralıklarla birlikte okunmalıdır.
- Kusur türü başına örnek sayısı küçüktür (bazen 5–9); bu satırlar keşifseldir.
