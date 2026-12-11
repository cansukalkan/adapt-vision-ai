# DEC-009: Vaka Galerisi ve İki İmaj (Sprint 6 kapanışı)

- **Tarih:** 17 Kasım 2026
- **Durum:** Kabul edildi. Final değerlendirmeden (DEC-008) sonra yazıldı; dondurulmuş sonuçların hiçbirini değiştirmez.
- **Bağlam:** Ürün sahibi: "vakaları incele derken sadece 6 fotoğraf çıkmamalı, projeye dair daha fazla şey arayüzde görünmeli." · PB-49 (imaj bölme) · PB-48

## 1. Vaka galerisi

**Sorun:** Muayene sekmesinde yalnız 6 demo görüntüsü vardı (`demo/fixtures/fixtures.json`). Bu dosya aynı zamanda deneylerin **hariç tutma listesidir**: bu görüntüler normal bankaya ve deney değerlendirmesine girmez. Dosyayı büyütmek bankayı ve değerlendirme kümelerini değiştirir. Bu da dondurulmuş protokolün (`protocol_v1`) ve finalin yeniden üretimini bozardı.

**Karar:** Ayrı bir galeri dosyası: `demo/gallery/gallery.json` (`adapt data gallery`).

- Yalnız kilitli split'te (`split_v1`, özet `d3aec4ed…`) **dev_search** olan **resmî test** görüntüleri seçilir:
  - bu görüntüler eğitim değildir, yani normal bankada yoklar;
  - final test de değildir.
- Kategoriler capsule, metal_nut, tile ve zipper. Her kategoriden 2 sağlam ve her kusur türünden 1 görüntü alınır; seed `20261117`. Toplam 29 görüntü; 6 fixture ile birlikte 35.
- `fixtures.json` **değişmez**. Deney hariç tutması (`excluded`) yalnız onu okur. Galeri yalnız iki yerde kullanılır:
  - veri tabanına kayıt (`adapt db seed`);
  - vaka zincirindeki köken eşlemesi (Split Bekçisi, kopyanın ham kaynağını denetler).
- Testler: galeriye final test, eğitim ya da fixture görüntüsü girmez; her kusur türü bulunur; seçim deterministiktir (`tests/unit/test_gallery_and_project.py`).

## 2. Proje sekmesi

`/proje/` sayfası ve `/api/project/summary` yalnız kayıtlı dosyaları okur. Bu dosyalar: kilitli split, galeri, ofis yerleşimi, model kaydı, `docs/results/final_v1.json` ve karar kayıtları. Yeni bir sayı üretilmez. Dosya yoksa ilgili bölüm "yok" der.

## 3. İki imaj (PB-49)

- torch ve torchvision ayrı bir bağımlılık grubuna (`vision`) taşındı. Yerelde varsayılan gruplar `dev` ve `vision` olduğu için `uv run` davranışı değişmez. Kilit dosyasında hiçbir paket sürümü değişmedi.
- `docker/app/Dockerfile` iki hedef üretir:
  - `api`: torch'suz; API, arayüz, şema kurulumu ve seed;
  - `worker`: CPU torch ve doğrulanmış MobileNetV3 ağırlıkları.
- API tarafı torch yüklemez; bunu bir test denetler.
- Sonuç: API imajı 3,47 GB'tan 1,14 GB'a indi; worker 3,46 GB. Temiz kurulum kabulü: `releases/sprint-06/split_images.log`.

## 4. PB-48 neden yapılmadı

Bulanıklık kuralı (`quality_rules_v1`) yalnız vaka zincirinde değil, deney politikalarının kalite sinyalinde de kullanılıyor (`experiments/policies.py`). Kuralı şimdi değiştirmek dondurulmuş protokolü ve final sonucunu yeniden üretilemez kılar. Kural, yeni bir ön kayıtla (`quality_rules_v2`) ve yeni bir veride ele alınmalıdır. Bu, PB-53 ile birlikte gelecek çalışmadır.


## Ek (11 Aralık 2026): galeri 15 ürüne genişletildi

- Ürün sahibinin isteğiyle (Öncelik 2) kalan 11 ürün de galeriye eklendi: her birinden 1 sağlam + 1 kusurlu görüntü (kusur türü deterministik seçilir, seed `20261211`).
- İlk 4 ürünün seçimi değişmedi (aynı seed `20261117`); eski 29 görüntünün hepsi korundu. Galeri 51 görüntü, sabit 6 demo görüntüsüyle 57.
- Kural aynı: yalnız kilitli split'te `dev_search` olan resmî test görüntüleri; eğitim bankasında ve final testte yoklar. Deney hariç tutma listesi (`fixtures.json`) değişmedi.

### Denge (11 Aralık 2026, aynı gün)

- Ürün başına görüntü sayıları dengesizdi (ör. şişe 2, kapsül 9). Kalan 11 ürün her biri **7 görüntüye** tamamlandı: 2 sağlam + 5 kusurlu; kusurlularda önce henüz temsil edilmeyen kusur türleri seçilir (tamamlama seed'i `20261212`). Tek kusur türü olan diş fırçasında 5 kusurlu görüntü aynı türdendir.
- Tamamlama yalnız ekler: önceki 51 görüntünün hepsi korundu. Galeri 106 görüntü, 6 demo görüntüsüyle 112; arayüzde her ürün 7–9 görüntü.
- Rapor ızgarasının örnekleri (`docs/results/figures/category_grid_selection.json`) sabitlendi; galeri büyüse de değişmez, böylece örnek seçimi sonuca bağlı olmaz.
