# Sprint 5 Retrospektif

## İyi gidenler

- **Sıra disiplini.** Ön kayıt, kalibrasyon, prior, dondurma, matris, analiz kodu ve sonuç ayrı commit'lerde, bu sırayla. Analiz kodu, sonuçlar görülmeden yazıldı.
- **Olumsuz sonucu saklamamak.** Ana karşılaştırma belirsiz çıktı; D-BADE'nin son kazancı daha düşük. İkisi de ilk sayfada.
- **Şeffaf karar izi.** Hata modu yalnız toplam sayılardan değil, karar tablosundan da okunabiliyor. Tablo, ışık normalizasyonunun neden seçilmediğini gösteriyor.
- **Kanıtta temkin.** İlk arama bulanıklık iddiasını aydınlatma pasajına bağladı. Konu terimi şartı eklenince iddia dürüstçe "kanıt yok" oldu.

## Zorlananlar

- **Kalibrasyon hassas.** İlk ölçüm dosya okumayı dışarıda bırakmıştı; geçiş başına süre 4 kat küçük çıktı. Dosya okuma eklenip ölçüm tekrarlandı. Protokol, kalibrasyondan sonra donduruldu.
- **Veri tabanı container'ı sprint sırasında yeniden başladı.** Worker bağlantıyı kaybedip kapandı. Matris o sırada bitmişti; veri kaybı olmadı.
- **Kayıt oynatma yavaş.** 110 olaylık zincirde kanıt adımlarına ulaşmak yaklaşık 2 dakika sürüyor.
- **Kabuk betiklerinde tırnak sorunları** yine yaşandı. Uzun içerikler dosyaya yazılarak çözüldü.

## Aksiyonlar (Sprint 6)

1. Worker, veri tabanı bağlantısı koparsa yeniden bağlanmayı denesin (PB-51).
2. Kayıt oynatmaya hız seçeneği eklensin (PB-52).
3. D-BADE iyileştirmeleri ancak yeni bir ön kayıtla ve yeni veride (PB-53).
