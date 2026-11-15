# Sprint 3 Demo Senaryosu: Veri Sağlığı ve Deney Masası (yaklaşık 10 dakika)

**Gösterilen:**
- Veri Uzmanı veri setini tarar. Sorun varsa deney açılamaz.
- Bir çalışma oturumu açılır ve bir deney kampanyası başlatılır.
- Ajanlar sekmesinde Araştırma & Deney departmanı (Hata Analisti, Deney Planlayıcı, Deney Sunucusu) gerçek işte çalışır.
- Deneyler sekmesinde her adayın sonucu, kabul/ret gerekçesi ve kalite–maliyet eğrisi görünür.
- 55. dakika kuralı ve yedekten geri yükleme gösterilir.

**Dürüstlük notu:** Ajanlar **kural tabanlıdır, LLM kullanmaz**. Sayılar `dev_search` geliştirme ölçümüdür ve tek seed'dir; seçiciler arasında üstünlük iddia edilmez. D-BADE, Kanıt Araştırmacısı ve Bakım Danışmanı ofiste "Sprint 5'te" yazar.

## Ön koşul

[demo/sprint-02.md](sprint-02.md) ile aynıdır: `docker compose up -d db`, bir pencerede `uv run adapt serve`, diğerinde `uv run adapt worker`. Veri sağlığı taraması bir kez yapılmış olmalı:

```powershell
uv run adapt data health --category capsule
```

## Adımlar

1. **Deneyler sekmesini aç:** http://127.0.0.1:8000/deneyler/
   - Sol altta **Veri sağlığı**: üç kategoride de "✓ Deney açılabilir".
   - capsule kartındaki sarı not: yakın tekrar ölçüsü bu kategoride güvenilir değil, çünkü görüntülerin %92'si birbirine çok benziyor. Ölçü bunu sessizce geçmiyor, açıkça söylüyor.
2. **Oturumsuz deneme:** Oturum yokken "Kampanyayı sıraya al" düğmesi pasiftir. API'den zorlansa bile `SESSION_REQUIRED` hatası döner.
3. **Oturum başlat:** "Oturum başlat" düğmesine bas. Çubukta geçen süre, kırmızı kesikli çizgide 55. dakika görünür.
4. **Kampanya başlat:** Seçici "B6 kural", koşul "Bulanıklık (şiddet 1)", kategori capsule, seed 0 → "Kampanyayı sıraya al".
5. **Ajanlar sekmesine geç:** http://127.0.0.1:8000/ajanlar/
   - Koordinatör kampanyayı kabul eder.
   - Veri Uzmanı kalite sinyalini ölçer (keskinlik oranı ≈ 0,17: görüntüler bulanık).
   - Hata Analisti başlangıç modelini ölçer.
   - Deney Planlayıcı aday sırasını yapar. Bulanıklık görüldüğü için kural önce "Çözünürlük 320"yi seçer.
   - Her aday için Deney Planlayıcı → Deney Sunucusu (sunucu rafı) → Denetçi arasında dosya taşınır.
6. **Deneyler sekmesine dön:** Kampanya satırına tıkla.
   - Dört kutu: başlangıç AUROC, en iyi AUROC, kazanım, harcanan süre.
   - **Kalite–maliyet eğrisi:** Noktalar adayların puanıdır. Mavi basamaklı çizgi yalnız kabul edilen adaylarla yükselir.
   - **Denenen adaylar** tablosu: her kararın gerekçesi, ör. "Kazanım +0,0049 < en az 0,005".
   - **Ajan zinciri:** her ajanın ne yaptığı ve ne kadar sürdüğü.
7. **Duraklatma:** "Duraklat" → yeni deney başlamaz, kalan süre işlemez. "Sürdür" ile devam edilir.
8. **55. dakika kuralı (kayıttan):** [releases/sprint-03/session_60min.log](../releases/sprint-03/session_60min.log)
   - 54,5. dakikada açılan kampanya, adayı 55. dakikayı aşacağı için durakladı.
   - 55. dakikadan sonra yeni kampanya reddedildi.
   - 60. dakikada oturum kendiliğinden kapandı.
   - Yeni oturumda kampanya kaldığı yerden sürdü.
9. **Yedek ve geri yükleme:**

   ```powershell
   uv run adapt backup create
   uv run adapt backup verify
   ```

   Altı kontrolün hepsi ✓ olmalı: tablo sayıları, son olay imleci, şema sürümü, yetim kayıt yok, dosya özetleri, örnek vaka açıldı. Geçici veri tabanı sonunda silinir.

## Beklenen ekranlar

- [01-deneyler.png](../releases/sprint-03/screenshots/01-deneyler.png)
- [02-ajanlar-kampanya-40s.png](../releases/sprint-03/screenshots/02-ajanlar-kampanya-40s.png)
- [03-oturum-55dk-kampanya-duraklar.png](../releases/sprint-03/screenshots/03-oturum-55dk-kampanya-duraklar.png) … [06-yeni-oturumda-kaldigi-yerden.png](../releases/sprint-03/screenshots/06-yeni-oturumda-kaldigi-yerden.png)
