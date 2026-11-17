# DEC-010: Muayene Modeli v3, Eşik ve Doğruluk Metrikleri (Ön Kayıt)

- **Tarih:** 17 Kasım 2026
- **Durum:** Kabul edildi. **Hiçbir v3 adayı çalıştırılmadan önce** yazıldı.
- **Bağlam:** Ürün sahibi: "doğruluğun kaç olduğu metriklere dikkat etmemiz ve bunları yüksek tutmamız gerekiyor." Vida, hap ve ahşapla başlanacak; veri seti gerçek ve yayımlanmış olmalı.
- **İlgili kararlar:** [DEC-003](DEC-003-category-and-split-lock.md) (split kilidi) · [DEC-008](DEC-008-final-evaluation-protocol.md) (final bir kez) · [DEC-009](DEC-009-case-gallery-and-image-split.md)

## 1. Veri

- **Veri seti:** MVTec AD (Bergmann vd., CVPR 2019), CC BY-NC-SA 4.0. Arşiv özeti `cf4313b1…` (`manifests/mvtec_ad_raw.json`). Yeni ya da üretilmiş veri yoktur.
- **Kategoriler:**
  - capsule, tile, zipper (mevcut);
  - screw, pill, wood (yeni). Bunların `final_test` bölmesi bugüne kadar hiç açılmadı.
- **Split:** Kilitli `split_v1` (`d3aec4ed…`) değişmez. Bölmelerin kullanımı:

| Bölme | Kullanım |
|---|---|
| `train` (yalnız sağlam) | Normal banka. Seed'li %10'u bankaya girmez; normal-referans eşiği için ayrılır |
| `dev_search` | Aday seçimi ve eşik kalibrasyonu |
| `dev_confirm` | Seçilen modelin raporlanan geliştirme sonucu. Ayar için **kullanılmaz** |
| `final_test` | capsule, tile, zipper: **kullanılmaz** (DEC-008'de bir kez açıldı; v1 final sonuçları değişmez). screw, pill, wood: model ve eşik donduruldıktan sonra **bir kez**, ürün sahibinin onayıyla |

## 2. Adaylar (yalnız bunlar)

| Kimlik | Model |
|---|---|
| `v1` | Mevcut dondurulmuş model: MobileNetV3-Small, 224, 90 eğitim görüntüsü, rastgele 5.000 patch (karşılaştırma) |
| `pc224` | PatchCore tarzı: WideResNet-50-2 (ImageNet, torchvision `95faca4d…`). layer2 + layer3 özellikleri; 3×3 yerel ortalama; layer3 layer2 ızgarasına büyütülür; kanal ortalamasıyla 512 boyuta indirilir. Girdi 224 |
| `pc256` | `pc224` ile aynı, girdi 256 |
| `pc320` | `pc224` ile aynı, girdi 320 |

Ortak kurallar (`pc*`):
- Banka, eğitim görüntülerinin %90'ı ile kurulur.
- Çekirdek küme (greedy k-center): 128 boyutlu rastgele izdüşüm, patch sayısının %10'u, en fazla 20.000; seed `20261117`.
- Görüntü skoru, en uzak patch'in bankadaki en yakın komşusuna mesafesidir.
- Isı haritası yalnız gösterim içindir (σ = 4 Gauss yumuşatma); skoru etkilemez.

## 3. Seçim kuralı

- **Kural:** 6 kategorinin `dev_search` görüntü-AUROC ortalaması en yüksek olan aday seçilir.
- **Eşitlik:** Fark 0,005'ten küçükse daha küçük girdili (daha hızlı) aday seçilir.
- **Süre:** Görüntü başına ortalama süre raporlanır. İşlemcide 1 saniyeyi aşan aday seçilmez.

## 4. Eşik ve doğruluk metrikleri

- **Ana eşik:** Her kategori için `dev_search`'te dengeli doğruluğu (Youden J) en yüksek yapan skor. Eşitlikte en küçük eşik seçilir.
- **İkincil eşik:** Ayrılmış %10 normal eğitim görüntüsünün en yüksek skoru. Bu eşik kusurlu örnek görmez.
- **Raporlanan metrikler:** `dev_confirm`'de eşikten bağımsız AUROC ve AUPRC; eşikle birlikte doğruluk, **dengeli doğruluk**, kesinlik, duyarlılık, özgüllük, F1 ve karışıklık matrisi.
- **Not:** Geliştirme bölmelerinde kusur oranı yaklaşık %80'dir. Her şeye "kusurlu" diyen bir model %80 doğruluk alır. Bu yüzden ana eşik metriği **dengeli doğruluktur**; düz doğruluk her zaman yanında verilir.
- **Güven:** AUROC ve dengeli doğruluk için %95 katmanlı bootstrap güven aralığı (2.000 tekrar). Sağlam örnek sayısı küçüktür (4–8); aralıkların geniş olması beklenir ve olduğu gibi raporlanır.

## 5. Dürüstlük kuralları

- capsule, tile ve zipper için v3 sonuçları "geliştirme doğrulaması" olarak raporlanır. Final sayıları (`final_v1`) yerinde kalır ve "v3'ün final sonucu" diye sunulmaz.
- Seçilen model kayda (`registry`) yeni bir sürüm olarak girer. Vaka zincirinin etkin modeli ürün sahibinin onayı olmadan değişmez.
- Sonuç ne çıkarsa çıksın raporlanır; adaylar sonuç görüldükten sonra genişletilmez. Genişletme gerekirse yeni bir ön kayıtla yapılır.
