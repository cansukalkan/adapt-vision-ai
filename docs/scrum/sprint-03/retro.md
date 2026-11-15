# Sprint 3 Retrospektif

## İyi gidenler

- **Kuralları sonuçtan önce yazmak.** Eylem kataloğu, kabul kapısı ve bütçe (DEC-004) ilk aday ölçülmeden commit edildi. B6 kuralı temiz koşulda kötü sonuç verdi; kural buna rağmen değiştirilmedi ve sonuç olduğu gibi raporlandı.
- **Ölçünün kendisini sınamak.** Hata enjeksiyonu, kontrollerin gerçekten yakaladığını sayıyla gösterdi. Karanlık ve bulanık görüntülerin karışmasını (precision 0,50) da ortaya çıkardı.
- **"Bilmiyorum" diyebilen ölçü.** Yakın tekrar ölçüsü capsule'da her şeyi kopya sayıyordu. Sessizce yanlış alarm vermek yerine "bu kategoride güvenilir değilim" diyecek şekilde düzeltildi ve arayüzde gösterildi.
- **Gerçek ekran görüntüleri yine hata yakaladı.** Uzun bir deney adımı sırasında "Ajan süreci kapalı" uyarısı yanlışlıkla çıkıyordu (süreç adım sürerken kalp atışı yazamıyordu). Yalnız canlı görüntüde görüldü; iş kirasına bakılarak düzeltildi ve test eklendi.
- **Gerçek süreli test.** 60 dakika kuralı sahte saatle değil, gerçek bir oturumla, diğer işler sürerken doğrulandı.

## Zorlananlar

- **Önbellek paylaşımı maliyeti bozuyor.** Sonraki kampanyalar öncekilerin hesapladığı özellikleri bedavaya kullanıyor. Pilot süreleri seçici karşılaştırması için geçersiz; bu, sonuçlara bakmadan önce fark edilmeliydi.
- **Seri üretim görüntülerinde benzerlik ölçmek.** dHash ile ilk deneme capsule ve zipper'da kullanılamaz sonuç verdi. Eşik kalibrasyonu ve güvenilirlik kontrolü gerekti.
- **Küçük geliştirme bölümü.** 54 görüntüyle 0,005'lik kabul eşiği gürültüye yakın. Kabul edilen adayların `dev_confirm` üzerinde doğrulanması şart.

## Aksiyonlar (Sprint 4–5)

1. Sprint 5 ön kaydında maliyet tanımı sabitlenecek: soğuk önbellek veya nominal maliyet (PB-46).
2. Kabul edilen yapılandırmalar `dev_confirm` üzerinde doğrulanacak (PB-47).
3. S2 retrosundaki "imaj boyutu" aksiyonu yapılmadı; PB-49 olarak backlog'a alındı.
4. Ekran görüntüleri yine her iki betikle alınacak. 60 dakika testi senaryosu (`scripts/session_60min_test.sh`) sonraki sürümlerde tekrar koşulacak.
