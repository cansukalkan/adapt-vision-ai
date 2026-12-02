# DEC-012: Vaka Zinciri İçin Bulanıklık Kuralı v2 (PB-48)

- **Tarih:** 2 Aralık 2026
- **Durum:** Kabul edildi. Ürün sahibi: "eksikleri giderelim".
- **Bağlam:** [DEC-009 §4](DEC-009-case-gallery-and-image-split.md) PB-48'i erteledi, çünkü kural deneylerde de kullanılıyordu. Demo provasında karanlık fayansa yanlış "bulanık" uyarısı verildiği görüldü.

## Sorun

v1 kuralı mutlak bir eşik kullanıyordu: laplace varyansı < 8 ise bulanık. Görüntü karartılınca laplace varyansı karesel olarak düşer. Bu yüzden ayrı bir örneklemde, karanlık ama keskin 120 eğitim görüntüsünün 112'si "bulanık" sayıldı.

## Karar

1. **Eski kural yerinde kalır.** Veri sağlığı, hata enjeksiyonu ve deneyler `quality_rules_v1`'de kalır; dondurulmuş sonuçlar (DEC-007, DEC-008, DEC-010) yeniden üretilebilir. Deneyler zaten kuralı değil yalnız ham ölçümleri kullanıyor.
2. **Vaka zinciri `quality_rules_v2` kullanır:**
   - **Ölçü:** kontrasta göre normalize keskinlik = laplace varyansı / kontrast_std². Pozlama ve kontrast kuralları v1 ile aynıdır.
   - **Eşik:** Her ürün için ayrı, yalnız train görüntüleriyle kalibre edilir (`scripts/calibrate_blur_v2.py`, `configs/quality/blur_v2.json`). Eşik, temiz ve karanlık görüntülerin en küçük değeri ile güçlü bulanıklaştırılmış görüntülerin en büyük değerinin geometrik ortasıdır. Güçlü bulanıklık, hata enjeksiyonundaki dönüşümün aynısıdır.
   - **Ayırt etmeyen ürün:** İki küme çakışıyorsa (ızgara) bulanıklık denetimi yapılmaz ve bu vakada açıkça yazılır.

## Sonuçlar (kalibrasyondan ayrı örneklem, ürün başına 25 train görüntüsü)

| | v1 | v2 (14 ürün) |
|---|---|---|
| Karanlık ama keskin görüntüde yanlış uyarı | %93 (112/120, ayrı ölçüm) | **%0** |
| Temiz görüntüde yanlış uyarı | — | **%0** |
| Güçlü bulanıklığı yakalama | — | **%100** |
| Hafif bulanıklığı (σ = 2) yakalama | %39 (135/350) | %60 (210/350) |

## Sınırlar

- **Hafif bulanıklık** her üründe yakalanmıyor:
  - deri, diş fırçası, fermuar: 0/25;
  - kablo 6/25, hap 10/25, ahşap 11/25, fındık 13/25.
- **Izgara:** Ölçü ayırt etmiyor; bulanıklık denetimi yok.
- **Çok koyu görüntü:** Yuvarlama gürültüsü normalize ölçüyü yükseltir. Bu, bulanık bir görüntüyü "keskin" gösterebilir. Ancak aynı görüntü zaten "çok karanlık" uyarısı aldığı için kalite rotası yine devreye girer.
