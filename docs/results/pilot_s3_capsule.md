# Sprint 3 kampanya pilotu: capsule

Bölüm: yalnız `dev_search` (final test kapalı). Katalog: `catalog_v1` (DEC-004). Kabul kapısı: kazanım ≥ +0,005 ve temiz koşulda düşüş ≤ 0,01. Bütçe: en fazla 4 aday, 900 sn, sabır 3.

> **Uyarı:** Her hücre tek seed'dir (seed 0). Bu bir pilottur; seçiciler arasında istatistiksel üstünlük iddia edilmez. Karşılaştırma için çoklu seed ve güven aralığı gerekir (Sprint 4/5).

## Sonuç tablosu

| Seçici | Koşul | Başlangıç AUROC | En iyi AUROC | Kazanım | Temiz AUROC (en iyi) | Kabul / aday | Süre (sn) | Durma nedeni |
|---|---|---:|---:|---:|---:|---:|---:|---|
| B0 sabit sıra | clean | 0.852 | 0.919 | +0.067 | 0.919 | 2/4 | 32 | Aday sınırına ulaşıldı (4). |
| B0 sabit sıra | illumination_s1 | 0.679 | 0.946 | +0.267 | 0.926 | 3/4 | 38 | Aday sınırına ulaşıldı (4). |
| B0 sabit sıra | blur_s1 | 0.812 | 0.914 | +0.101 | 0.919 | 2/4 | 51 | Aday sınırına ulaşıldı (4). |
| B1 rastgele | clean | 0.852 | 0.884 | +0.032 | 0.884 | 1/4 | 11 | Aday sınırına ulaşıldı (4). |
| B1 rastgele | illumination_s1 | 0.679 | 0.862 | +0.183 | 0.884 | 2/4 | 56 | Aday sınırına ulaşıldı (4). |
| B1 rastgele | blur_s1 | 0.812 | 0.859 | +0.047 | 0.884 | 2/4 | 12 | Aday sınırına ulaşıldı (4). |
| B6 kural | clean | 0.852 | 0.852 | +0.000 | 0.852 | 0/3 | 8 | Art arda 3 aday kabul edilmedi. |
| B6 kural | illumination_s1 | 0.679 | 0.862 | +0.183 | 0.884 | 2/4 | 50 | Aday sınırına ulaşıldı (4). |
| B6 kural | blur_s1 | 0.812 | 0.899 | +0.086 | 0.899 | 2/4 | 60 | Aday sınırına ulaşıldı (4). |

## Seçici başına ortalama kazanım (betimsel)

| Seçici | Kampanya | Ortalama kazanım | Ortalama süre (sn) |
|---|---:|---:|---:|
| B0 sabit sıra | 3 | +0.145 | 40 |
| B1 rastgele | 3 | +0.087 | 26 |
| B6 kural | 3 | +0.090 | 40 |

## Kampanya ayrıntıları

### B0 sabit sıra · clean (`camp_a434b9f458`)

| # | Eylem | AUROC | Kazanım | Temiz AUROC | Süre (sn) | Karar | Gerekçe |
|---:|---|---:|---:|---:|---:|---|---|
| 1 | Işık normalizasyonu | 0.849 | -0.002 | 0.849 | 18.2 | rejected | Kazanım -0.0025 < en az 0.005. |
| 2 | Çözünürlük 320 | 0.881 | +0.030 | 0.881 | 3.5 | accepted | Kazanım +0.0296; temiz koşulda değişim +0.0296. Yeni incumbent. |
| 3 | Bankaya parlaklık çeşitlemesi | 0.756 | -0.126 | 0.756 | 9.8 | rejected | Kazanım -0.1259 < en az 0.005. |
| 4 | Banka 10.000 patch | 0.919 | +0.037 | 0.919 | 0.8 | accepted | Kazanım +0.0370; temiz koşulda değişim +0.0370. Yeni incumbent. |

### B0 sabit sıra · illumination_s1 (`camp_61f09cf558`)

| # | Eylem | AUROC | Kazanım | Temiz AUROC | Süre (sn) | Karar | Gerekçe |
|---:|---|---:|---:|---:|---:|---|---|
| 1 | Işık normalizasyonu | 0.805 | +0.126 | 0.849 | 18.5 | accepted | Kazanım +0.1259; temiz koşulda değişim -0.0025. Yeni incumbent. |
| 2 | Çözünürlük 320 | 0.926 | +0.121 | 0.899 | 17.2 | accepted | Kazanım +0.1210; temiz koşulda değişim +0.0494. Yeni incumbent. |
| 3 | Bankaya parlaklık çeşitlemesi | 0.820 | -0.106 | 0.832 | 0.9 | rejected | Kazanım -0.1062 < en az 0.005. |
| 4 | Banka 10.000 patch | 0.946 | +0.020 | 0.926 | 1.1 | accepted | Kazanım +0.0198; temiz koşulda değişim +0.0272. Yeni incumbent. |

### B0 sabit sıra · blur_s1 (`camp_5c5a584180`)

| # | Eylem | AUROC | Kazanım | Temiz AUROC | Süre (sn) | Karar | Gerekçe |
|---:|---|---:|---:|---:|---:|---|---|
| 1 | Işık normalizasyonu | 0.810 | -0.002 | 0.849 | 26.5 | rejected | Kazanım -0.0025 < en az 0.005. |
| 2 | Çözünürlük 320 | 0.874 | +0.062 | 0.881 | 13.2 | accepted | Kazanım +0.0617; temiz koşulda değişim +0.0296. Yeni incumbent. |
| 3 | Bankaya parlaklık çeşitlemesi | 0.743 | -0.131 | 0.756 | 10.3 | rejected | Kazanım -0.1309 < en az 0.005. |
| 4 | Banka 10.000 patch | 0.914 | +0.040 | 0.919 | 1.4 | accepted | Kazanım +0.0395; temiz koşulda değişim +0.0370. Yeni incumbent. |

### B1 rastgele · clean (`camp_79d2eb378b`)

| # | Eylem | AUROC | Kazanım | Temiz AUROC | Süre (sn) | Karar | Gerekçe |
|---:|---|---:|---:|---:|---:|---|---|
| 1 | 3 komşu ortalaması | 0.835 | -0.017 | 0.835 | 0.3 | rejected | Kazanım -0.0173 < en az 0.005. |
| 2 | Bankaya parlaklık çeşitlemesi | 0.884 | +0.032 | 0.884 | 0.3 | accepted | Kazanım +0.0321; temiz koşulda değişim +0.0321. Yeni incumbent. |
| 3 | Çözünürlük 320 | 0.756 | -0.128 | 0.756 | 9.8 | rejected | Kazanım -0.1284 < en az 0.005. |
| 4 | Işık normalizasyonu | 0.884 | +0.000 | 0.884 | 0.3 | rejected | Kazanım +0.0000 < en az 0.005. |

### B1 rastgele · illumination_s1 (`camp_6299d7e82f`)

| # | Eylem | AUROC | Kazanım | Temiz AUROC | Süre (sn) | Karar | Gerekçe |
|---:|---|---:|---:|---:|---:|---|---|
| 1 | 3 komşu ortalaması | 0.681 | +0.002 | 0.835 | 0.7 | rejected | Kazanım +0.0025 < en az 0.005. |
| 2 | Bankaya parlaklık çeşitlemesi | 0.738 | +0.059 | 0.884 | 9.6 | accepted | Kazanım +0.0593; temiz koşulda değişim +0.0321. Yeni incumbent. |
| 3 | Çözünürlük 320 | 0.691 | -0.047 | 0.756 | 16.5 | rejected | Kazanım -0.0469 < en az 0.005. |
| 4 | Işık normalizasyonu | 0.862 | +0.123 | 0.884 | 29.2 | accepted | Kazanım +0.1235; temiz koşulda değişim +0.0000. Yeni incumbent. |

### B1 rastgele · blur_s1 (`camp_78e90e3cdd`)

| # | Eylem | AUROC | Kazanım | Temiz AUROC | Süre (sn) | Karar | Gerekçe |
|---:|---|---:|---:|---:|---:|---|---|
| 1 | 3 komşu ortalaması | 0.815 | +0.002 | 0.835 | 0.7 | rejected | Kazanım +0.0025 < en az 0.005. |
| 2 | Bankaya parlaklık çeşitlemesi | 0.837 | +0.025 | 0.884 | 0.7 | accepted | Kazanım +0.0247; temiz koşulda değişim +0.0321. Yeni incumbent. |
| 3 | Çözünürlük 320 | 0.743 | -0.094 | 0.756 | 10.3 | rejected | Kazanım -0.0938 < en az 0.005. |
| 4 | Işık normalizasyonu | 0.859 | +0.022 | 0.884 | 0.7 | accepted | Kazanım +0.0222; temiz koşulda değişim +0.0000. Yeni incumbent. |

### B6 kural · clean (`camp_2b5865a439`)

| # | Eylem | AUROC | Kazanım | Temiz AUROC | Süre (sn) | Karar | Gerekçe |
|---:|---|---:|---:|---:|---:|---|---|
| 1 | Banka 10.000 patch | 0.840 | -0.012 | 0.840 | 0.6 | rejected | Kazanım -0.0123 < en az 0.005. |
| 2 | 3 komşu ortalaması | 0.835 | -0.017 | 0.835 | 0.3 | rejected | Kazanım -0.0173 < en az 0.005. |
| 3 | Özellik katmanı 7 | 0.849 | -0.002 | 0.849 | 7.5 | rejected | Kazanım -0.0025 < en az 0.005. |

### B6 kural · illumination_s1 (`camp_c62d1557c2`)

| # | Eylem | AUROC | Kazanım | Temiz AUROC | Süre (sn) | Karar | Gerekçe |
|---:|---|---:|---:|---:|---:|---|---|
| 1 | Işık normalizasyonu | 0.805 | +0.126 | 0.849 | 18.5 | accepted | Kazanım +0.1259; temiz koşulda değişim -0.0025. Yeni incumbent. |
| 2 | Bankaya parlaklık çeşitlemesi | 0.862 | +0.057 | 0.884 | 29.2 | accepted | Kazanım +0.0568; temiz koşulda değişim +0.0346. Yeni incumbent. |
| 3 | Çözünürlük 320 | 0.820 | -0.042 | 0.832 | 0.9 | rejected | Kazanım -0.0420 < en az 0.005. |
| 4 | Banka 10.000 patch | 0.867 | +0.005 | 0.916 | 1.5 | rejected | Kazanım +0.0049 < en az 0.005. |

### B6 kural · blur_s1 (`camp_62521ed3b6`)

| # | Eylem | AUROC | Kazanım | Temiz AUROC | Süre (sn) | Karar | Gerekçe |
|---:|---|---:|---:|---:|---:|---|---|
| 1 | Çözünürlük 320 | 0.874 | +0.062 | 0.881 | 13.2 | accepted | Kazanım +0.0617; temiz koşulda değişim +0.0296. Yeni incumbent. |
| 2 | Işık normalizasyonu | 0.899 | +0.025 | 0.899 | 25.4 | accepted | Kazanım +0.0247; temiz koşulda değişim +0.0173. Yeni incumbent. |
| 3 | Bankaya parlaklık çeşitlemesi | 0.775 | -0.123 | 0.832 | 20.3 | rejected | Kazanım -0.1235 < en az 0.005. |
| 4 | Banka 10.000 patch | 0.904 | +0.005 | 0.926 | 1.2 | rejected | Kazanım +0.0049 < en az 0.005. |
