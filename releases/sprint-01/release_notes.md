# Sürüm Notu — Sprint 1 (`sprint-01-demo`)

**Ofis ve vaka kayıt ürün iskeleti** · 15 Kasım 2026

## Bu sürümde neler var?

Tarayıcıda açılan bir **3D ajan ofisi**: tek oda, dört rol (Koordinatör, Veri uzmanı, Görsel analiz uzmanı, Deney uzmanı) ve ortak pano. Kullanıcı demo görüntülerinden birini seçip **vaka** açabilir. Vaka veri tabanına kaydedilir; uygulama veya veri tabanı yeniden başlatıldığında kaybolmaz.

![Ofis](screenshots/01-ofis-genel-gorunum.png)

| Ekran | Ne gösteriyor? |
|---|---|
| [01 — Ofis genel görünümü](screenshots/01-ofis-genel-gorunum.png) | 4 avatar, masalar, ortak pano (vaka sayısı), CANLI rozeti |
| [02 — Vakalar ve olay akışı](screenshots/02-vakalar-ve-olay-akisi-yeniden-baslatma-sonrasi.png) | Yeniden başlatmadan sonra korunan vakalar ve backend olayları |
| [03 — Vaka ayrıntısı](screenshots/03-vaka-ayrintisi.png) | Görüntü, "henüz analiz edilmedi", kaynak/lisans, SHA-256 |
| [04 — Rol paneli](screenshots/04-rol-paneli-gorsel-analiz.png) | Seçili avatarın halkası ve rol açıklaması |
| [05 — Bağlantı yok](screenshots/05-baglanti-yok.png) | Sunucuya ulaşılamayınca ne olduğunun açıkça yazması |

## Yenilikler

- **Veri:**
  - MVTec AD'nin tamamı (15 kategori, 6.644 dosya, 4,9 GB) proje içinde; SHA-256 manifesti ve `adapt data verify` doğrulaması.
  - Kapsam matrisi: çatlak 84, deformasyon 113 görüntü; korozyon için veri yok.
  - Grup bazlı split taslağı.
  - 6 görüntülük atıflı demo seti.
- **Veri tabanı:**
  - PostgreSQL 16 (Docker Compose), Alembic migration `0001`.
  - Vaka ve olay aynı transaction'da yazılır.
  - Aynı istek tekrar gelirse vaka çoğalmaz (idempotency).
- **API:**
  - Sağlık, görüntü, vaka, ofis durumu ve olay imleci (`after_seq`) uçları.
  - Türkçe ve yapılandırılmış hata kodları.
  - Veri tabanı kapalıysa 503 döner.
- **3D ofis:**
  - Three.js ile hafif sahne: piksel oranı 1, gölge yok, yalnız değişince çizim, ≤ 30 FPS.
  - Erişilebilir 2D rol listesi.
  - 3D'yi kapatma düğmesi.
  - Paylaşılabilir bağlantılar: `#vaka=…`, `#rol=…`.
- **Pilot:** MobileNetV3-Small görüntü başına p95 80 ms, tepe bellek 435 MB (CPU).

## Sürüm kimlikleri

| | |
|---|---|
| Git etiketi | `sprint-01-demo` |
| Şema | Alembic `0001` |
| Veri | `manifests/mvtec_ad_raw.json` (arşiv SHA-256 `cf4313b1…cd3d`) |
| Split | `split_draft_v0` (taslak, kilitli değil) |
| Model ağırlığı (pilot) | `mobilenet_v3_small-047dcff4.pth` (SHA-256 `047dcff4…94f4e1f`) |
| DB imajı | `postgres:16.6-alpine` |
| Frontend | three 0.170.0, vite 6.0.7, typescript 5.6.3 |

## Nasıl çalıştırılır?

[README → Kurulum](../../README.md#kurulum-ilk-sefer) · [Demo senaryosu](../../demo/sprint-01.md)

## Bilinen eksikler

- Görsel analiz yok. Vakalar "Henüz analiz edilmedi" durumunda kalır (Sprint 2).
- Ajanlar çalışmıyor, avatarlar hep "Boşta" (Sprint 4).
- Kayıt oynatma ve sentetik demo modları yok (Sprint 4).
- 3D FPS ölçümü yapılmadı (Sprint 4).

Ayrıntılı kabul sonuçları: [acceptance.md](acceptance.md).
