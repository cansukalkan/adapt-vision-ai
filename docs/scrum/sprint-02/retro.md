# Sprint 2 Retrospektif

## İyi gidenler

- **Gerçek ekran görüntüleri sorun yakaladı.** Etiketlerin avatarları örtmesi, yanlış departman sayaçları ve dosya taşıyan ajanın "Tamamladı" görünmesi, yalnız görüntülere bakınca fark edildi ve düzeltildi.
- **Kararı ölçümden önce kaydetmek.** Kategori kararı (DEC-003), herhangi bir AUROC hesaplanmadan commit'lendi. Git geçmişi bunu kanıtlıyor.
- **Önce test yazmak.** Sızıntı testleri, maske yoluyla final teste erişilebilecek bir açığı tasarım sırasında gösterdi; kapı maskeleri de kapsayacak şekilde yazıldı.
- **Docker'da salt-okunur bağlama.** "Ham veri değiştirilmez" kuralı işletim sistemi düzeyinde de zorunlu hâle geldi.

## Zorlananlar

- **Windows'a özgü sorunlar:**
  - Psycopg'nin async modu varsayılan olay döngüsüyle çalışmıyor. SSE dinleyicisi senkron yazıldı.
  - PowerShell `-File` ile verilen dizi parametreleri Türkçe ondalık virgülüyle yanlış çözüldü (`6,14,24` → 6,14).
  - JSON gövdeleri tırnaklarını kaybetti; dosyadan okumaya geçildi.
- **Headless Edge:**
  - Açık bir SSE akışı varken sanal zamanlı ekran görüntüsü hiç bitmiyor.
  - Sanal zamanda animasyon kareleri ilerlemiyor.
  - Çözüm: `?yoklama=1` ve DevTools protokolüyle gerçek zamanlı yakalama.
- **Docker imajı büyük (3,47 GB).** Yalnız CPU torch kullanılmasına rağmen; boyutun çoğu Python ortamından (1,3 GB) ve katmanlardan geliyor.

## Aksiyonlar (Sprint 3)

1. Ekran görüntüleri her iki betikle (durağan / gerçek zamanlı) alınmaya devam edecek.
2. İmaj boyutu ölçülecek; gerekirse ayrı API (torch'suz) ve worker imajlarına bölünecek.
3. Çözünürlük ve normalizasyon deneyleri S3'teki deney masasında (fixed/random/rule) yapılacak. capsule çatlağındaki zayıflık bunun ilk adayı.
