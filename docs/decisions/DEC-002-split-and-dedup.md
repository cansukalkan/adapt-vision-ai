# DEC-002 — Split oranları ve yakın tekrar eşiği

- **decision_id:** DEC-002 · **Tarih:** 2026-11-10 · **Durum:** Kabul edildi
- **Sonuç görüldü mü?** **Hayır.** Yalnız görüntü benzerlik dağılımı ve görsel inceleme kullanıldı; hiçbir model fit/çıkarımı yapılmadı.
- **Etkilenen gereksinimler:** FR-03, FR-14, AC-03; needs §5.3, §21; protokol §2
- **Split kimliği:** `split_mvtec3_v1` · **Seed:** 42

## 1. Split oranları

Resmi `train/good` → `train`. Resmi test görüntüleri, (kategori, kaynak kusur tipi) tabakası içinde **tekrar grubu düzeyinde** ayrılır:

| Bölme | Oran | Gerekçe |
|---|---|---|
| `dev_search` | 0,4 | Hata profili ve politika araması için kusur tipi başına ~7–9 örnek |
| `dev_confirm` | 0,2 | Tek seferlik geliştirme teyidi ve eşik kontrolü (~3–4 / tip) |
| `final_test` | 0,4 | Son karşılaştırmada makul belirsizlik için dev_search ile eşit pay |

Yuvarlama: en büyük kalan yöntemi, eşitlikte `dev_search → dev_confirm → final_test` sırası. **Resmi MVTec AD protokolünden sapılmıştır**; sonuçlar leaderboard sayılarıyla doğrudan karşılaştırılmaz (needs §5.3).

## 2. Yakın tekrar eşiği

**Gözlem (`adapt dedup-stats`, dHash 16×16 = 256 bit, kategori içi en yakın komşu mesafesi):**

| Kategori | n | min | %1 | %5 | medyan | max |
|---|---|---|---|---|---|---|
| capsule | 351 | 8 | 9 | 11 | 16 | 36 |
| metal_nut | 335 | 13 | 14,0 | 19 | 28 | 55 |
| tile | 347 | 6 | 11,7 | 94,3 | 102 | 109 |

Birebir (SHA-256) kopya: **0**.

**Görsel inceleme:** tile'da `test/rough/002 ↔ train/good/113` (6), `train/good/148 ↔ 150` (8), `test/rough/008 ↔ train/good/094` (16) çiftlerinin benek desenleri aynı fiziksel karoya aittir (biri kusur eklenmiş hâli). capsule'daki `test/good/016 ↔ train/good/143` (8) çifti ise standart görünümlü farklı kapsüllerdir. Hizalı nesnelerde dHash mesafesi doğal olarak düşüktür.

**Karar:** Sabit bir global eşik ya tile sızıntılarını kaçırır ya da capsule'da sahte tekrar üretir. Eşik kategori bazında göreli seçilir:

> `max_distance[kategori] = ⌊0,25 × kategorinin medyan en yakın komşu mesafesi⌋`

| Kategori | Eşik |
|---|---|
| tile | **25** |
| capsule | **4** |
| metal_nut | **7** |

Sonuç: tile'daki üç çift tekrar grubu olur. Resmi train ile grup paylaşan test görüntüleri (`rough/002`, `rough/008`) **değerlendirme dışında bırakılır** (`cross_split_duplicate`). capsule ve metal_nut'ta birleştirme olmaz.

## 3. Sınırlılıklar (tezde raporlanacak)

- dHash, hizalı nesnelerde (capsule, metal_nut) **aynı fiziksel parçanın tekrar çekimini** ayırt edemeyebilir; bu kategoriler için kalan sızıntı riski sıfır değildir. MVTec AD'nin her görüntüsünün ayrı parça olduğu varsayımı kaynak belgelemesine dayanır.
- Yakın tekrar tespitinin başarısı yalnız sentetik fixture'da ölçülmüştür (exact + parlaklık kayması); gerçek veride etiketli tekrar referansı yoktur (needs §21).
- Ham alan değiştirilemez olduğu için final test dosyaları fiziksel olarak `raw/` altında da durur. Azaltma: araştırma tarafındaki tüm türev dosyalar ve Colab paketi final kimliği/dosyası içermez (entegrasyon testi); tam split ve tam raporlar yalnız `ADAPT_FINAL_ROOT` altındadır; `metadata.sqlite` sistem kaydıdır ve araştırma araçları doğrudan erişmez.
