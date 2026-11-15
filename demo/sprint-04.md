# Sprint 4 Demo Senaryosu: Gerçek Ajanlarla Çalışan 30 Ajanlık Ofis (yaklaşık 10 dakika)

**Gösterilen:**
- 5 departman × 6 ajan. Vaka açılınca her ajan kendi gerçek adımını çalıştırır ve dosyayı bir sonrakine götürür.
- Yönlendirici duruma göre farklı uzman çağırır ve çağırmadıklarını gerekçesiyle yazar.
- "Yetersiz kanıt" durumunda sistem kesin karar üretmez; kararı İnsan Onay Masası'nda sen verirsin.
- Sunucu kapanıp açılınca sayfa kaçırdığı olayları tamamlar.
- 2D ve düşük güç modları.

**Dürüstlük notu:**
- Ajanlar kural tabanlıdır, LLM kullanmaz (ürün sahibinin kararı, DEC-005).
- D-BADE Karar Uzmanı, Kanıt Araştırmacısı ve Bakım Danışmanı Sprint 5'te gerçek işe bağlanır; ofiste "Sprint 5'te" yazar.
- Skorlar geliştirme ölçümüdür; tez sonucu değildir.

## Ön koşul

```powershell
docker compose --profile demo up -d --build   # veya: adapt serve + adapt worker (README)
```

## Adımlar

1. **Ajanlar sekmesi:** http://127.0.0.1:8000/ajanlar/
   - Her departmanda 6 ajan var. Boştaki ajanın etiketi küçük, çalışanınki büyük görünür.
   - Sağdaki "Departmanlar" listesinde "x/6 çalışıyor" yazar.
2. **Standart rota:** Muayene sekmesinde "tile · kusurlu (crack)" ile vaka aç, hemen Ajanlar'a dön. Görev şu sırayla devredilir:
   1. Kuyruk Sorumlusu → Koordinatör → Yönlendirici;
   2. Veri Güvenilirliği: Bütünlük Denetçisi → Split Bekçisi → Kalite Ölçümcüsü → Tekrar Avcısı → Veri Uzmanı;
   3. Görsel Analiz: Banka Sorumlusu → Özellik Çıkarıcı → Patch Eşleştirici → Isı Haritası Uzmanı;
   4. Lineage Kayıtçısı → Görsel Analist → Yönlendirici;
   5. Kanıt & Doğrulama: Şema Kapısı → İzin Kapısı → Denetçi;
   6. Raporlayıcı → Koordinatör → İnsan Onay Masası.

   Skor referansın 2,26 katı olduğu için ek uzman çağrılmaz.
3. **Kalite rotası:** "tile · kusurlu (crack)" karanlık kopyasıyla vaka aç. Komut: `uv run adapt db dark-copy ast_3147a26044e455f2`.
   - Kalite Ölçümcüsü "çok karanlık" der.
   - Veri Uzmanı ışık normalizasyonuyla yeniden analiz ister.
   - Şema ve İzin Kapısı bu eylemi denetler; Bütçe Sorumlusu onaylar.
   - Özellik Çıkarıcı ve Patch Eşleştirici ikinci kez çalışır.
4. **Belirsiz → çelişki:** "capsule · kusurlu (crack)" ile vaka aç.
   - Skor referansa çok yakın (oran 0,94). Yönlendirici Hata Analisti'ni çağırır; o da klasik modelle ikinci görüş alır.
   - İki model anlaşamaz. Denetçi kesin karar üretmez, sonuç "yetersiz kanıt" olur.
5. **Muayene ekranı (kapsül vakası):**
   - turuncu "Yetersiz kanıt" kutusu,
   - "Yönlendirici: hangi uzmanlar neden çağrıldı?" bölümü,
   - 22 adımlık ajan izi.

   **Ek kanıt iste** düğmesine bir not yazarak bas. Vaka durumu "Ek kanıt istendi" olur; ofiste İnsan Onay Masası "Tamamladı"ya döner.
6. **Kanıt paneli:** Ajanlar'da Patch Eşleştirici'ye tıkla. Son sonuçlar, süreleri ve "Vakayı Muayene'de aç" bağlantısı görünür.
7. **2D ve düşük güç:** Sağ üstte **Düşük güç** seçilince ofis 12 FPS'e iner. **2D liste** seçilince 3D çizimi tamamen durur ve ajanlar departman sütunlarında listelenir. Ajanların işi etkilenmez.
8. **Yeniden bağlanma (kayıttan):** [browser_reconnect_report.json](../releases/sprint-04/browser_reconnect_report.json)
   - Sunucu kapatılınca kırmızı "BAĞLANTI YOK" rozeti çıktı.
   - Kapalıyken 82 olay oluştu; sunucu açılınca hepsi tamamlandı, tekrar eden olay olmadı.
   - Sayfa yenilenince aynı durum geldi.

## Beklenen ekranlar

`releases/sprint-04/screenshots/` içindeki 01–06.
