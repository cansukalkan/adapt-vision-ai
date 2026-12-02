# Sprint 6 Retrospektif (ve proje kapanışı)

## İyi gidenler

- **Final test gerçekten bir kez açıldı.** Paket, sonuçtan önce commit edildi; ikinci çalıştırma kodla ve veri tabanı kısıtıyla reddediliyor. Final modülü önce tamamen sentetik bir final alanıyla test edildi.
- **Asıl veriyi korumak.** Compose hacim adı sabit olduğu için temiz kurulum testi asıl veritabanını kullanabilirdi. Fark edilip ayrı hacimle yapıldı.
- **Gerçek ortamda doğrulama.** Yeniden bağlanma, gerçek veri tabanı yeniden başlatılarak; geri dönüş, gerçek worker ve gerçek vaka ile doğrulandı.

## Zorlananlar

- **Geri dönüş kanıtı ilk bakışta yanıltıcıydı.** v2 aynı skoru verdi. Kayıtlara bakılınca v2'nin gerçekten 10.000 patch'lik bankayı kullandığı ve normal referansın değiştiği görüldü. "Aynı sayı = çalışmadı" sonucuna atlamadan kontrol edildi.
- **Ölçüm betiklerinde zamanlama.** Performans ölçümünde yük iki kez ölçüm bitmeden sona erdi.
- **Türkçe Windows.** Performans sayaçlarının adları yerelleştirilmiş; dil bağımsız CIM sorgusuna geçildi.

## Proje boyunca öğrenilenler

1. Kuralları sonuçtan önce yazmak (DEC-003, DEC-004, DEC-005, DEC-007, DEC-008), olumsuz sonucu savunulabilir kılıyor.
2. Gerçek ekran görüntüleri ve gerçek süreli testler, birim testlerin kaçırdığı hataları defalarca yakaladı:
   - duraklat-al döngüsü;
   - yanlış "ajan kapalı" uyarısı;
   - gizli panonun 3D sahneyi örtmesi.
3. Bir yöntemin "ucuz olması" ile "iyi sonuç bulması" farklı sorular; ölçüt seçimi sonucu belirliyor.

## Açık kalanlar

- PB-53 D-BADE iyileştirmesi (yeni ön kayıtla, yeni veride). PB-49 ve PB-48 (vaka zinciri, DEC-012) kapanışta yapıldı.
- Not: demo görüntü listesi deneylerin hariç tutma listesiyle aynı dosyaydı. Galeriyi büyütürken bu bağ fark edildi ve galeri ayrı dosyaya alındı. Ders: "gösterim" verisi ile "deney" verisi baştan ayrı tutulmalı.
- ~~Gerçek ekranda FPS ölçümü~~ → 2 Aralık'ta yapıldı: önce 22–24 FPS; kare sınırı hatası düzeltilince 30 FPS.
- Ders: ekransız ölçüm 3D sahneyi saniyede ~1 kare çizdiği için yanıltıcıydı; görünür pencere gerekti. Ölçüm pencereleri kullanıcının ekranını meşgul etti; bir sonraki sefer önceden haber verilmeli.
