# Sprint 1 Retrospektif

## İyi gidenler

- Önce test yazmak, iki hatayı erkenden yakaladı:
  - Aynı transaction içindeki kayıtlarda `now()` aynı zamanı veriyordu ve sıralama belirsizdi; `clock_timestamp()` ile düzeltildi.
  - Test verisindeki sahte SHA'lar grup kimliklerinde çakışma yaratıyordu.
- ORM modelleri ile migration şemasının otomatik karşılaştırılması (`test_orm_models_match_migrated_schema`), ileride şema kaymasını önleyecek.
- Ekran görüntülerine bakmak, gözden kaçabilecek iki arayüz sorununu gösterdi: panodaki etiket çakışması ve sunucu yokken açıklamasız boş paneller.

## Zorlananlar

- Headless Edge, yazılımsal GPU (swiftshader) ile WebGL çıktısını yakalayamadı; gerçek GPU (`d3d11`) bayrağıyla çözüldü.
- Canlı bağlantının koptuğu anın headless tarayıcıda görüntülenmesi başarılamadı.
- Windows'ta Bash terminali Türkçe karakterleri bozuk gösteriyor. PowerShell'de sorun yok; komutlar belgelerde PowerShell ile verildi.
- Doğrulanmamış yeni bir paket (`httpx2`) eklenmesi güvenlik denetiminde reddedildi; `httpx` ile devam edildi. Kullanımdan kaldırma uyarısı testleri etkilemiyor.

## Aksiyonlar (Sprint 2)

1. Tarayıcı davranışları (yeniden bağlanma, kopma) için betikli bir tarayıcı testi araştırılacak (PB-28 öncesi).
2. Her arayüz değişikliğinden sonra `scripts/screenshot.ps1` ile görüntü alınıp kontrol edilecek.
3. Ana kategori kararı sonuçlara bakılmadan, etiket sayılarına göre verilecek ve karar kaydına yazılacak.
