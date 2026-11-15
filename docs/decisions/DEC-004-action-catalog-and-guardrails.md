# DEC-004: Eylem kataloğu v1, koşullar, kabul kapısı ve bütçe (pilot sürüm)

- **Durum:** Kabul edildi (pilot) · 15 Kasım 2026
- **Sonuç görülmeden mi?** Evet. Hiçbir aday deney çalıştırılmadan yazıldı. Daha önce görülen tek sonuçlar, başlangıç yapılandırmasının (E0) `dev_search` ölçümleridir ([dev_baseline_s2.md](../results/dev_baseline_s2.md)).
- **Etkilenen gereksinimler:** needs §11.1–§11.4, §12.1–§12.2, §25 ("Aday katalog, bütçe ve toleranslar")
- **Dondurma:** Bu bir **pilot** sürümdür. S3 pilotundan sonra gerekirse değiştirilir. Protokol S5'te (hafta 9) dondurulur. Değişiklikler sonuç görüldükten sonra yapılırsa "keşifsel" olarak işaretlenir.

## Başlangıç yapılandırması (E0 / incumbent)

MobileNetV3-Small `features[:9]`, giriş 224, banka 90 görüntü / ≤ 5.000 patch, k = 1, veri dönüşümü yok.

## Eylem kataloğu v1 (`configs/actions/catalog_v1.json`)

| Kimlik | Aile | Ne değişir? | Neden adaydır? |
|---|---|---|---|
| `d_illum_norm` | Veri | Banka ve ölçülen görüntülere gri dünya beyaz dengesi + %1–%99 kontrast germe | Aydınlatma kaymasına karşı |
| `d_resolution_320` | Veri | Giriş 224 → 320 piksel | İnce kusurları korumak (capsule çatlağı bulgusu) |
| `d_bank_brightness_aug` | Veri | Banka görüntülerinin ×0,7 ve ×1,3 parlaklık kopyaları da bankaya eklenir (yalnız train) | Normalin ışık çeşitliliğini genişletmek |
| `m_bank_10k` | Model | Banka üst sınırı 5.000 → 10.000 patch | Daha zengin normal örneği |
| `m_knn_3` | Model | Skor: en yakın 3 normal patch'in ortalama mesafesi | Gürültüye karşı daha kararlı skor |
| `m_layer_7` | Model | Özellik katmanı `features[:9]` → `features[:7]` (40 kanal, aynı 14×14) | Daha az soyut, daha yerel özellik |

Analiz eylemleri (kalite profili, hata profili) bütçeye girer ama kalite kazanımı sayılmaz (needs §11.3).

## Koşullar

| Koşul | Tanım | Uygulandığı yer |
|---|---|---|
| `clean` | Değişiklik yok | — |
| `illumination_s1` | Parlaklık ×0,55, ardından gama 1,4 | Yalnız ölçülen `dev_search` görüntülerine; banka temiz kalır |
| `blur_s1` | Gauss bulanıklığı σ = 2 piksel (orijinal çözünürlükte) | Yalnız ölçülen `dev_search` görüntülerine |

Bozulmuş görüntü, kaynağının grup kimliğini taşır. Final teste bozulma uygulanmaz.

## Kabul kapısı

Bir aday incumbent olur, ancak şu üç koşulun hepsi sağlanırsa:
1. Hedef koşulda AUROC kazanımı **≥ 0,005**.
2. Aynı adayın temiz koşuldaki AUROC'si incumbent'ın temiz AUROC'sinden en fazla **0,01** düşük.
3. Bütçe aşılmamış.

Bu sayılar mühendislik toleranslarıdır, istatistiksel anlamlılık eşiği değildir.

## Bütçe ve durma (pilot)

- **Kampanya başına:** en fazla **4 aday**; duvar saati üst sınırı **900 s**.
- **Maliyet tahmini:** her eylem ailesi için ilk ölçümün 1,5 katı. İlk ölçümden önce kullanılan değerler: 60 s (aynı çözünürlük) ve 120 s (`d_resolution_320` ve `m_layer_7`, çünkü özellikler yeniden çıkarılır).
- **Durma:** uygun aday kalmazsa, bütçe yetmezse ya da art arda 3 aday kabul edilmezse kampanya durur.

## Seçiciler (S3)

| Kod | Seçici | Kural |
|---|---|---|
| B0 | Sabit sıra | Katalog sırası (tablodaki sıra) |
| B1 | Rastgele | `random.Random(seed)` ile karıştırılmış katalog |
| B6 | Kural | Veri Uzmanı'nın kalite sinyali: ortalama parlaklık referansın %70'inin altındaysa `d_illum_norm` önce; Laplace varyansı referansın %50'sinin altındaysa `d_resolution_320` önce; sinyal yoksa model eylemleri önce, sonra veri eylemleri |

Referans değerler, kategorinin temiz `train` görüntülerinin ortalamasıdır.

D-BADE (B5), TPE (B2) ve LLM'li seçiciler (B3/B4) S5'te eklenecek.
