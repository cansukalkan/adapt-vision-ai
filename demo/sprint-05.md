# Sprint 5 Demo Senaryosu: D-BADE Araştırma Konsolu (yaklaşık 10 dakika)

**Gösterilen:**
- ön kayıt ve dondurma;
- 72 kampanyalık matrisin sonucu;
- D-BADE'nin karar gerekçesi;
- kaynaklı kanıt ve "kanıt yok" işareti.

**Dürüstlük notu:**
- Ana sonuç belirsizdir.
- Sayılar `dev_search` geliştirme ölçümüdür; final test kapalıdır.
- LLM kullanılmaz.

## Adımlar

1. **Protokol:** `uv run adapt protocol status` komutu "frozen · Bütünlük: sağlam" yazar. Protokol dosyasında tek bir sayı değiştirilirse durum "BOZUK" olur ve matris çalışmaz.
2. **Deneyler sekmesi:** http://127.0.0.1:8000/deneyler/
   - "Ön kayıtlı deney matrisi" kartında 72/72 kampanya ve seçici özeti görünür.
   - Güven aralığı grafiğinde üç çizginin de sıfırı kestiği görülür. Sarı kutu sonucu sade dille söyler: "Ana karşılaştırma belirsiz…"
3. **Hata modunu göster:** Kampanyalar listesinde filtreyi "Ön kayıtlı matris" yap. "B5 D-BADE · Aydınlatma kayması · seed 12" satırını aç.
   - Karar gerekçesi tablosu, ışık normalizasyonunun beklenen kazancı en yüksek olduğu (μ = +0,235) hâlde pahalı olduğu için seçilmediğini gösterir.
   - Aynı hücrede "D-BADE (maliyet terimsiz)" satırını aç: aynı eylemi seçip +0,158 kazanır.
4. **Kanıt:** Muayene sekmesinde "S5 kanit: karo catlak (karanlik kopya)" vakasını aç. "Kanıt ve öneri" bölümünde iki iddia, kaynak başlığı ve lisansıyla pasaja bağlı. Bulanıklık iddiası kırmızı "kanıt yok" olarak işaretli.
5. **Ajanlar:** 2D listede D-BADE Karar Uzmanı, Kanıt Araştırmacısı ve Bakım Danışmanı'nın gerçek son işleri görünür. 30/30 ajan gerçek işte.
6. **Tek seferlik doğrulama:** `uv run adapt experiment confirm` ikinci kez çalıştırılınca "zaten kullanıldı" diye reddeder.

## Beklenen ekranlar

`releases/sprint-05/screenshots/` içindeki 01–03.
