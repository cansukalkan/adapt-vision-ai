# Veri Kapsam Matrisi — MVTec AD

Bu tablo, tezde adı geçen üç hedef kusur türü (çatlak, korozyon, deformasyon) için veri setinde kaç kusurlu görüntü ve kaç **maske** (kusurun yerini gösteren siyah-beyaz görüntü) bulunduğunu gösterir.

> Eşleme: `mvtec_target_mapping_v1`. Aday eşlemedir; yalnız MVTec kusur klasör adlarına dayanır, uzman doğrulaması yoktur. Eşlenmeyen her kusur 'other' sayılır.

## Özet

| Hedef | Kusurlu görüntü | Maske | Kategori sayısı | Durum |
|---|---:|---:|---:|---|
| Çatlak | 84 | 84 | 4 | var |
| Korozyon | 0 | 0 | 0 | **veri yok**. MVTec AD'de korozyon etiketi yoktur. 'color', 'oil' gibi renk/leke kusurları korozyon kanıtı değildir. |
| Deformasyon (görsel şekil bozulması) | 113 | 113 | 7 | var |
| Diğer anomali | 1061 | 1061 | 15 | var |

## Ayrıntı

| Hedef | Kategori | MVTec kusur türü | Görüntü | Maske |
|---|---|---|---:|---:|
| Çatlak | capsule | `crack` | 23 | 23 |
| Çatlak | hazelnut | `crack` | 18 | 18 |
| Çatlak | pill | `crack` | 26 | 26 |
| Çatlak | tile | `crack` | 17 | 17 |
| Deformasyon (görsel şekil bozulması) | cable | `bent_wire` | 13 | 13 |
| Deformasyon (görsel şekil bozulması) | capsule | `squeeze` | 20 | 20 |
| Deformasyon (görsel şekil bozulması) | grid | `bent` | 12 | 12 |
| Deformasyon (görsel şekil bozulması) | leather | `fold` | 17 | 17 |
| Deformasyon (görsel şekil bozulması) | metal_nut | `bent` | 25 | 25 |
| Deformasyon (görsel şekil bozulması) | transistor | `bent_lead` | 10 | 10 |
| Deformasyon (görsel şekil bozulması) | zipper | `squeezed_teeth` | 16 | 16 |
| Diğer anomali | bottle | `broken_large` | 20 | 20 |
| Diğer anomali | bottle | `broken_small` | 22 | 22 |
| Diğer anomali | bottle | `contamination` | 21 | 21 |
| Diğer anomali | cable | `cable_swap` | 12 | 12 |
| Diğer anomali | cable | `combined` | 11 | 11 |
| Diğer anomali | cable | `cut_inner_insulation` | 14 | 14 |
| Diğer anomali | cable | `cut_outer_insulation` | 10 | 10 |
| Diğer anomali | cable | `missing_cable` | 12 | 12 |
| Diğer anomali | cable | `missing_wire` | 10 | 10 |
| Diğer anomali | cable | `poke_insulation` | 10 | 10 |
| Diğer anomali | capsule | `faulty_imprint` | 22 | 22 |
| Diğer anomali | capsule | `poke` | 21 | 21 |
| Diğer anomali | capsule | `scratch` | 23 | 23 |
| Diğer anomali | carpet | `color` | 19 | 19 |
| Diğer anomali | carpet | `cut` | 17 | 17 |
| Diğer anomali | carpet | `hole` | 17 | 17 |
| Diğer anomali | carpet | `metal_contamination` | 17 | 17 |
| Diğer anomali | carpet | `thread` | 19 | 19 |
| Diğer anomali | grid | `broken` | 12 | 12 |
| Diğer anomali | grid | `glue` | 11 | 11 |
| Diğer anomali | grid | `metal_contamination` | 11 | 11 |
| Diğer anomali | grid | `thread` | 11 | 11 |
| Diğer anomali | hazelnut | `cut` | 17 | 17 |
| Diğer anomali | hazelnut | `hole` | 18 | 18 |
| Diğer anomali | hazelnut | `print` | 17 | 17 |
| Diğer anomali | leather | `color` | 19 | 19 |
| Diğer anomali | leather | `cut` | 19 | 19 |
| Diğer anomali | leather | `glue` | 19 | 19 |
| Diğer anomali | leather | `poke` | 18 | 18 |
| Diğer anomali | metal_nut | `color` | 22 | 22 |
| Diğer anomali | metal_nut | `flip` | 23 | 23 |
| Diğer anomali | metal_nut | `scratch` | 23 | 23 |
| Diğer anomali | pill | `color` | 25 | 25 |
| Diğer anomali | pill | `combined` | 17 | 17 |
| Diğer anomali | pill | `contamination` | 21 | 21 |
| Diğer anomali | pill | `faulty_imprint` | 19 | 19 |
| Diğer anomali | pill | `pill_type` | 9 | 9 |
| Diğer anomali | pill | `scratch` | 24 | 24 |
| Diğer anomali | screw | `manipulated_front` | 24 | 24 |
| Diğer anomali | screw | `scratch_head` | 24 | 24 |
| Diğer anomali | screw | `scratch_neck` | 25 | 25 |
| Diğer anomali | screw | `thread_side` | 23 | 23 |
| Diğer anomali | screw | `thread_top` | 23 | 23 |
| Diğer anomali | tile | `glue_strip` | 18 | 18 |
| Diğer anomali | tile | `gray_stroke` | 16 | 16 |
| Diğer anomali | tile | `oil` | 18 | 18 |
| Diğer anomali | tile | `rough` | 15 | 15 |
| Diğer anomali | toothbrush | `defective` | 30 | 30 |
| Diğer anomali | transistor | `cut_lead` | 10 | 10 |
| Diğer anomali | transistor | `damaged_case` | 10 | 10 |
| Diğer anomali | transistor | `misplaced` | 10 | 10 |
| Diğer anomali | wood | `color` | 8 | 8 |
| Diğer anomali | wood | `combined` | 11 | 11 |
| Diğer anomali | wood | `hole` | 10 | 10 |
| Diğer anomali | wood | `liquid` | 10 | 10 |
| Diğer anomali | wood | `scratch` | 21 | 21 |
| Diğer anomali | zipper | `broken_teeth` | 19 | 19 |
| Diğer anomali | zipper | `combined` | 16 | 16 |
| Diğer anomali | zipper | `fabric_border` | 17 | 17 |
| Diğer anomali | zipper | `fabric_interior` | 16 | 16 |
| Diğer anomali | zipper | `rough` | 17 | 17 |
| Diğer anomali | zipper | `split_teeth` | 18 | 18 |

## Ne anlama geliyor?

- **Korozyon** için veri yoktur. Sistem bir görüntüye "korozyon" demez; en fazla `unknown_anomaly` (türü bilinmeyen anomali) der (needs §2.1, §5.1).
- Çatlak ve deformasyon türleri klasör adlarına göre eşlenmiştir. Bu eşleme uzman tarafından doğrulanmamıştır.
- Tezin ölçülen ana görevi **genel anomali tespiti ve lokalizasyonudur**. Kusur türü sınıflandırması ana sonuç değildir.
