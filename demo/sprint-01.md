# Sprint 1 Demo Senaryosu (yaklaşık 7 dakika)

**Gösterilen:** 3D ofis açılır, örnek görüntüden vaka oluşturulur, vaka kalıcı olarak saklanır.
**Gösterilmeyen:** Görsel analiz (Sprint 2) ve çalışan ajanlar (Sprint 4). Ekran bunları açıkça "henüz yok" olarak gösterir.

## Ön koşul (demodan önce, bir kez)

Kurulum adımları [README](../README.md#kurulum-ilk-sefer) dosyasındadır. Docker Desktop açık olmalı. Ayrıca:

```powershell
$env:UV_PROJECT_ENVIRONMENT = "$env:USERPROFILE\.venvs\adapt-vision-v3"
```

## Adımlar

| # | Ne yapılır | Ne görülür | Ne kanıtlanır |
|---|---|---|---|
| 1 | `docker compose up -d db` | `docker compose ps` çıktısında `db` servisi `healthy` | Veri tabanı çalışıyor |
| 2 | `uv run adapt db upgrade` ve `uv run adapt db seed` (iki kez) | İlkinde "Eklenen: 6", ikincisinde "Eklenen: 0, zaten vardı: 6" | Seed tekrar edilince kayıt çoğalmıyor |
| 3 | `uv run adapt serve`, tarayıcıda http://127.0.0.1:8000 | Sağ üstte yeşil **CANLI** rozeti; ofiste 4 avatar "Boşta" | Arayüz gerçek backend'e bağlı. Ajan çalışmadığı için "çalışıyor" animasyonu yok |
| 4 | Bir avatara tıkla (ör. Görsel analiz uzmanı) | Avatarın altında sarı halka; sağda rol açıklaması | Rol paneli ve seçim çalışıyor |
| 5 | "Yeni vaka" bölümünde kusurlu kapsül görüntüsünü seç, başlık yaz, **Vaka oluştur** | "Vaka kaydedildi". Vaka listesinde yeni kayıt ("Henüz analiz edilmedi"). Panoda "Vaka sayısı" arttı. Olay akışında yeni olay | Vaka ve olayı birlikte kaydedildi |
| 6 | Vakaya tıkla | Görüntü, durum, kaynak/lisans, SHA-256; "Görsel model Sprint 2'de eklenecek" notu | Sistem sonuç uydurmuyor |
| 7 | Sayfa açıkken terminalde `Ctrl+C` ile sunucuyu durdur | En geç 2 saniyede rozet kırmızı **BAĞLANTI YOK** olur, avatarlar soluklaşır, son bilinen durum görünmeye devam eder | Bağlantı durumu dürüstçe gösteriliyor |
| 8 | `docker compose restart db` | `db` yeniden `healthy` | Veri tabanı yeniden başladı |
| 9 | `uv run adapt serve`. Sayfa kendiliğinden yeniden bağlanır (ya da sayfayı yenile) | Rozet yeniden **CANLI**. Vaka listede, olay akışında aynı olay numarası | **Kalıcılık**: veri yeniden başlatmadan sonra korunuyor |

## Demo sonrası temizlik

```powershell
docker compose stop     # veriler korunur
```

## Bilinen sınırlar

- Ajanlar çalışmadığı için avatarlar her zaman "Boşta" görünür.
- "Kayıt oynatma" ve "sentetik demo" modları henüz yok. Şu an tek mod CANLI'dır (Sprint 4).
- Görüntü listesi yalnız 6 demo görüntüsünden oluşur.
