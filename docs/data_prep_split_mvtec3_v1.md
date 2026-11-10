# Veri hazırlık raporu — split_mvtec3_v1

- Ham sürüm: `raw_mvtec_ad_capsule-metal_nut-tile` (`7dbb08069845f34844763e149d5a14b53fe406376efdb38445801604d0a75ecc`)
- Araştırma sürümü: `ds_research_split_mvtec3_v1` (`570dab88e4472879739d306927c336b10258d0ddff98b3c909800333646be6e6`)
- Araştırma split görünümü SHA-256: `e116cb93cd3718e6b44232b869ed75541dd54eb914a1905f24ddd1761eb9c232`
- Görüntü: 1033 · karantina: 0 · uyarı: 0 · dışlanan: 2 · çoklu tekrar grubu: 3
- Bölme sayıları: {'train': 669, 'dev_search': 145, 'dev_confirm': 74, 'final_test': 143}

## En yakın komşu dHash mesafesi (final test hariç, kategori bazında)

| category   |   count |    mean |      std |   min |    1% |    5% |   50% |   max |
|:-----------|--------:|--------:|---------:|------:|------:|------:|------:|------:|
| capsule    |     299 | 15.7124 |  3.1213  |     8 |  9    | 11    |    15 |    26 |
| metal_nut  |     289 | 27.5467 |  5.64691 |    13 | 15.64 | 18.4  |    28 |    55 |
| tile       |     302 | 98.947  | 16.449   |     6 |  8.08 | 94.05 |   102 |   109 |

## Araştırma bölmeleri (final_test hariç)

| category   | source_label   | split       |   n_images |
|:-----------|:---------------|:------------|-----------:|
| capsule    | crack          | dev_confirm |          5 |
| capsule    | crack          | dev_search  |          9 |
| capsule    | faulty_imprint | dev_confirm |          4 |
| capsule    | faulty_imprint | dev_search  |          9 |
| capsule    | good           | dev_confirm |          5 |
| capsule    | good           | dev_search  |          9 |
| capsule    | good           | train       |        219 |
| capsule    | poke           | dev_confirm |          4 |
| capsule    | poke           | dev_search  |          9 |
| capsule    | scratch        | dev_confirm |          5 |
| capsule    | scratch        | dev_search  |          9 |
| capsule    | squeeze        | dev_confirm |          4 |
| capsule    | squeeze        | dev_search  |          8 |
| metal_nut  | bent           | dev_confirm |          5 |
| metal_nut  | bent           | dev_search  |         10 |
| metal_nut  | color          | dev_confirm |          4 |
| metal_nut  | color          | dev_search  |          9 |
| metal_nut  | flip           | dev_confirm |          5 |
| metal_nut  | flip           | dev_search  |          9 |
| metal_nut  | good           | dev_confirm |          4 |
| metal_nut  | good           | dev_search  |          9 |
| metal_nut  | good           | train       |        220 |
| metal_nut  | scratch        | dev_confirm |          5 |
| metal_nut  | scratch        | dev_search  |          9 |
| tile       | crack          | dev_confirm |          3 |
| tile       | crack          | dev_search  |          7 |
| tile       | glue_strip     | dev_confirm |          4 |
| tile       | glue_strip     | dev_search  |          7 |
| tile       | good           | dev_confirm |          7 |
| tile       | good           | dev_search  |         13 |
| tile       | good           | train       |        230 |
| tile       | gray_stroke    | dev_confirm |          3 |
| tile       | gray_stroke    | dev_search  |          7 |
| tile       | oil            | dev_confirm |          4 |
| tile       | oil            | dev_search  |          7 |
| tile       | rough          | dev_confirm |          3 |
| tile       | rough          | dev_search  |          5 |
