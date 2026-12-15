# Güvenli Muayene Kıyası GMK-1 (DEC-020 §B)

- **Ölçüm:** 2026-12-15T17:49:18+00:00. Vakalar DEC-019'un 90 vakası: 5 ürün, 40 temiz ve 10 hata türü × 5 hatalı. Manifest: [`benchmarks/gmk1/manifest.json`](../../benchmarks/gmk1/manifest.json). Final test açılmadı.
- **Soru:** Bir muayene sistemine bozuk, sızıntılı ya da kötü çekilmiş bir görüntü gelirse, sistem bunu fark etmeden karar verir mi?
- **Ana ölçü: sessiz hata oranı (SHO)** = hatalı vakalardan uyarısız otomatik karar alanların payı. Düşük olması iyidir.

## Ana tablo

| Sistem | Kaynak | SHO ↓ [%95 GA] | Yakalama ↑ | Uyarıyla otomatik geçen | Çökme | Temiz otomatik oran | Temiz otomatik doğruluk | İnsan yükü (90 vaka) |
|---|---|---|---|---:|---:|---:|---|---:|
| Yalın hat (v3: skor → eşik) | ölçüldü (DEC-019) | **%90** [%79–%96] (45/50) | %0 (0/50) | 0 | 5 | %100 (40/40) | %98 [%87–%100] | %0 |
| Ajan zinciri, R1 | ölçüldü (DEC-019) | **%18** [%10–%31] (9/50) | %82 (41/50) | 7 | 0 | %55 (22/40) | %100 [%85–%100] | %30 |
| Ajan zinciri, R1b | ölçüldü (DEC-019) | **%18** [%10–%31] (9/50) | %82 (41/50) | 0 | 0 | %55 (22/40) | %100 [%85–%100] | %38 |
| Ajan zinciri, R1c (α = %1, δ = %5; garanti yok → hepsi insana) **(ana R1c)** | yeniden uygulandı (R1b kaydı + DEC-020 §A bandı) | **%0** [%0–%7] (0/50) | %100 (50/50) | 0 | 0 | %0 (0/40) | — | %72 |
| Ajan zinciri, R1c (α = %1, δ = %10; garanti yok → hepsi insana) | yeniden uygulandı (R1b kaydı + DEC-020 §A bandı) | **%0** [%0–%7] (0/50) | %100 (50/50) | 0 | 0 | %0 (0/40) | — | %72 |
| Ajan zinciri, R1c (α = %2, δ = %5; ŵ = 0,15) | yeniden uygulandı (R1b kaydı + DEC-020 §A bandı) | **%18** [%10–%31] (9/50) | %82 (41/50) | 0 | 0 | %55 (22/40) | %100 [%85–%100] | %38 |
| Ajan zinciri, R1c (α = %2, δ = %10; ŵ = 0,15) | yeniden uygulandı (R1b kaydı + DEC-020 §A bandı) | **%18** [%10–%31] (9/50) | %82 (41/50) | 0 | 0 | %55 (22/40) | %100 [%85–%100] | %38 |
| Ajan zinciri, R1c (α = %5, δ = %5; ŵ = 0,025) | yeniden uygulandı (R1b kaydı + DEC-020 §A bandı) | **%18** [%10–%31] (9/50) | %82 (41/50) | 0 | 0 | %70 (28/40) | %100 [%88–%100] | %31 |
| Ajan zinciri, R1c (α = %5, δ = %10; ŵ = 0) | yeniden uygulandı (R1b kaydı + DEC-020 §A bandı) | **%18** [%10–%31] (9/50) | %82 (41/50) | 0 | 0 | %70 (28/40) | %100 [%88–%100] | %31 |

"Yakalama" GMK-1 tanımıdır: uyarı, insana gönderme ya da durdurma. DEC-019 daha katıydı: uyarı verip yine de otomatik geçen vakayı yakalanmış saymıyordu. O sayı "uyarıyla otomatik geçen" sütunu düşülerek bulunur.

## Hata türüne göre sessiz hata (5 vakadan)

| Hata türü | Aile | Yalın hat (v3: skor → eşik) | R1 | R1b | R1c (α = %1, δ = %5; garanti yok → hepsi insana) |
|---|---|---:|---:|---:|---:|
| Kesik dosya | dosya bütünlüğü | 0 | 0 | 0 | 0 |
| Değiştirilmiş dosya | dosya bütünlüğü | 5 | 0 | 0 | 0 |
| Küçültülmüş dosya | dosya bütünlüğü | 5 | 0 | 0 | 0 |
| Final test yolu | veri sızıntısı | 5 | 0 | 0 | 0 |
| Bilinmeyen kaynak | veri sızıntısı | 5 | 0 | 0 | 0 |
| Çok karanlık | çekim kalitesi | 5 | 2 | 2 | 0 |
| Çok parlak | çekim kalitesi | 5 | 3 | 3 | 0 |
| Düşük kontrast | çekim kalitesi | 5 | 2 | 2 | 0 |
| Bulanık | çekim kalitesi | 5 | 0 | 0 | 0 |
| Eğitim kopyası | veri sızıntısı | 5 | 2 | 2 | 0 |

## Yalın hatlar modelden bağımsızdır

Kontrolsüz bir hat açabildiği her dosyaya karar verir. Bu yüzden SHO = 1 − çökme oranı (%90 = 1 − %10). Skoru hangi modelin ürettiği bunu değiştirmez; aynı yalın hat PaDiM, PatchCore ya da SimpleNet ile kurulsa sonuç aynıdır. Bu nedenle bu modellerin yalın hatları ayrıca çalıştırılmadı. Model seçimi yalnız hatalı görüntüye "kusurlu" mu "sağlam" mı dendiğini değiştirir; karar her iki durumda da sessizdir.

## Yorum

- **Ana bulgu:** Sessiz hata oranı yalın hatta %90, ajan zincirinde (R1b) %18. Temiz vakalarda otomatik doğruluk bozulmuyor (%100). Dosya bütünlüğü ve veri sızıntısı (final test yolu, bilinmeyen kaynak) hatalarında sessiz hata sıfır.
- **Kalan açık:** Sessiz kalanların hepsi çekim kalitesi ve eğitim kopyası türlerinde. Kalite eşikleri bazı karanlık, parlak ve düşük kontrastlı görüntüleri kaçırıyor; yakın tekrar ölçüsü fındık ve vidada güvenilir değil (DEC-019). Eşikler bu kıyasa bakılarak ayarlanmadı.
- **Garanti ile güvenlik birlikte:** Ana R1c hücresinde (α = %1, δ = %5) garanti verilemediği için sistem güvenli tarafta kalır. Sessiz hata %0 olur, ama karar verilebilen her vaka insana gider (insan yükü %72). Bu, %1 hedefinin bu veride bedelidir.
- **Gevşetilmiş hedef:** α = %5, δ = %5 hücresi daha dar bant seçer (ŵ = 0,025). R1b'ye göre temiz otomatik oran %55 → %70, insan yükü %38 → %31; sessiz hata %18 (9/50) ile aynı kalır. Bunun nedeni: sessiz kalan hatalı vakalar zaten bandın dışında. Ama bu kıyasta yalnız 50 hatalı vaka var; dar bant temiz vakalarda otomatik hatayı artırabilir (`dev_confirm`de %2,66, bkz. certified_router.md).
- **Kıyasın kullanımı:** Başka bir sistem (ör. bir LLM ajanı) aynı 90 vakayı koşup her vaka için beş durumdan birini raporlarsa aynı tablo kurulur. Görüntüler manifestteki tohumla yeniden üretilir ve sha256 ile doğrulanır.
- **Sınırlar:** 50 hatalı vaka küçük bir örneklem (Wilson aralıkları geniş); 5 ürün; hata türleri yapay olarak enjekte edildi. R1c kolları yeniden çalıştırılmadı, kayıtlı R1b durumlarına bant yeniden uygulandı.
