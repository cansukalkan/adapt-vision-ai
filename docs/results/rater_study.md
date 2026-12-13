# İnsan Döngüde: Değerlendirici Çalışması (Öncelik 7, DEC-018 §3)

- **Tarih:** 13.12.2026
- **Set:** 60 vaka = 15 ürün × (2 sağlam + 2 kusurlu), `dev_confirm`, tohum 20261213. **Final test kullanılmadı.**
- **Protokol:** her vakada önce yalnız görüntü (aşama 1), sonra modelin önerisi + skoru + ısı haritası (aşama 2).
- **Araç:** `demo/rater_study/index.html` (sunucusuz), karar dosyaları `demo/rater_study/ratings/`.

Modelin (v3) bu sette doğruluğu: **57/60**.

## Durum: kararlar bekleniyor

Henüz hiçbir değerlendirici dosyası yok. Sonuç **uydurulmadı**; dosyalar gelince `report` komutu bu sayfayı yeniden yazar.

## Nasıl okunmalı

- **Kappa** iki kişinin şans eseri beklenenin ötesinde ne kadar uyuştuğunu ölçer: 0 = şans düzeyi, 1 = tam uyum. Landis–Koch: 0–0,20 çok hafif, 0,21–0,40 hafif, 0,41–0,60 orta, 0,61–0,80 makul, 0,81+ neredeyse tam.
- **Aşama 2'de kappa artarsa** model önerisi insanları ortak bir karara çekiyor demektir; bu, doğruluk da artıyorsa yararlı, artmıyorsa **otomasyon yanlılığı** işaretidir.
- **Fikir değiştirme "yanlışa"** sayısı, insanın modele gereğinden çok güvendiği vakalardır.
