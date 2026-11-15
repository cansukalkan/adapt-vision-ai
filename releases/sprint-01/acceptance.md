# Sprint 1 Kabul Kaydı

- **Tarih:** 15 Kasım 2026
- **Ortam:** Intel Core Ultra 7 155H, 31,4 GB RAM, Windows 11, Docker Desktop 29.7 (WSL2), PostgreSQL 16.6 (container), Python 3.12, Node 24, Microsoft Edge

## Uçtan uca kabul senaryosu (needs §29.2 S1)

> "Ofisi aç → örnek vaka oluştur → listeden seç → API/DB yeniden başlat → vaka duruyor"

Saat damgalı kayıt:

| Saat | Adım | Sonuç |
|---|---|---|
| 10:07:25 | Vaka oluşturuldu: "Kapsülde çatlak şüphesi" | `case_6dafa792dcd2`, durum `created` ("Henüz analiz edilmedi"). Aynı transaction'da olay `#1 case_created` yazıldı |
| 10:10:47 | Yeniden başlatma öncesi | 1 vaka, `case_6dafa792dcd2` |
| 10:10:53 | API süreci durduruldu | `/api/health` bağlantıyı reddetti |
| 10:10:53 | `docker compose restart db` | Yapıldı |
| 10:10:54 | `docker compose down` (volume korunarak) | Container silindi |
| 10:11:00 | `docker compose up -d db` | Yeni container (oluşturulma 07:10:54Z UTC), `healthy` |
| 10:11:22 | API yeniden açıldı | `{"status":"ok","database":"ok","schema_revision":"0001"}` |
| 10:11:22 | Yeniden başlatma sonrası | 1 vaka, aynı kimlik, durum `created`. Olay `#1` aynı `event_id` ile duruyor |
| 10:11:23 | `adapt db seed` tekrar | "Eklenen: 0, zaten vardı: 6" (çoğaltma yok) |

**Sonuç: GEÇTİ.** Veri yalnız uygulamanın yeniden başlatılmasından değil, **veri tabanı container'ının silinip yeniden oluşturulmasından** sonra da korundu. Veri named volume (`adapt_pgdata`) içinde duruyor.

## Kabul ölçütleri

| Ölçüt | Durum | Kanıt |
|---|---|---|
| Compose ile PostgreSQL + migration + seed (S1 çıkış kapısı, AC-32 hafif profil) | ✅ | `compose.yaml`, `migrations/versions/0001_initial.py`, yukarıdaki kayıt |
| Yerel API ve arayüz | ✅ | Ekran görüntüleri 01–05 |
| Model sonucu yokken "henüz analiz edilmedi" | ✅ | Ekran görüntüsü 03 |
| CPU 20 görüntü pilotu | ✅ | [docs/pilot/cpu_pilot_s1.md](../../docs/pilot/cpu_pilot_s1.md): p95 80 ms/görüntü, tepe 435 MB |
| Split taslağı | ✅ | [docs/split_draft.md](../../docs/split_draft.md), grup çakışması 0 |
| Gerçek PostgreSQL'de migration, olay transaction'ı, tekrar önleme, restart kalıcılığı (AC-31, kısmen) | ✅ | `tests/integration/*` (25 test) + kabul kaydı. İş (`jobs`) transaction'ları S2'de |
| 3D ofis: koordinatör + 3 uzman avatarı, masa, seçilebilir ayrıntı paneli (AC-25, kısmen) | ✅ | Ekran görüntüleri 01, 04. Görev aktarımı (handoff) S4'te |
| Ajan yokken sürekli "çalışıyor" animasyonu yok (AC-26) | ✅ | Bütün roller "Boşta"; durum yalnız backend olaylarından türetiliyor (`tests/unit/test_roles.py`) |
| Final test bilgisi sızmıyor | ✅ | Demo görüntüleri split'te `dev_search`'e zorlandı (`test_forced_demo_images_never_reach_final_test`) |
| Gizli değer git'te yok (NFR-20) | ✅ | Yalnız `.env.example` (yerel geliştirme parolası); `.env` git dışında |

## Testler

| Paket | Sonuç |
|---|---|
| `uv run pytest` | 48 geçti (23 unit + 25 integration, gerçek PostgreSQL) |
| `npm test` (vitest) | 6 geçti (olay deposu: tekrar, sıra, boşluk, sayfalama) |
| `uv run ruff check .` | Temiz |
| `npm run build` (TypeScript strict) | Temiz |
| `uv run adapt data verify` | 6.644 dosya manifestle birebir aynı |

## Kaynak kullanımı (ölçülen)

Toplam ~3,4 GB (Docker/WSL ~1,8 GB, Docker Desktop ~0,8 GB, pilot 0,4 GB, tarayıcı 0,24 GB, API 0,1 GB). Hedef ≤ 8 GB (NFR-14/19). Ayrıntı: [CPU pilot raporu](../../docs/pilot/cpu_pilot_s1.md).

## Doğrulanamayanlar ve eksikler (dürüstlük notu)

- **Canlı bağlantı koptuğunda avatarların soluklaşması** kodda var (`frontend/src/main.ts` → `markContact`), ama görsel olarak doğrulanamadı: headless Edge, sunucu sayfa açıkken kapatılınca ekran görüntüsü almadan çıktı. Sayfa hiç bağlanamadan açıldığındaki "BAĞLANTI YOK" ekranı doğrulandı (görüntü 05). Canlıdan kopmaya geçişin otomatik testi S4'teki PB-28'e (yeniden bağlanma) eklendi.
- **3D FPS ölçümü** yapılmadı (AC-28). Sahne yalnız değişiklikte çiziliyor ve 30 FPS tavanı var; sayısal ölçüm S4'te (PB-29).
- **Kayıt oynatma / sentetik demo modları** yok (FR-24). Şu an tek mod CANLI (S4, PB-28).
- **Oturum (60 dakika) ve iş kuyruğu** tabloları şemada var ama henüz kullanılmıyor (S2–S3).
- Sprint takvimi 16–29 Kasım olarak planlandı; Sprint 1 kapsamı 15 Kasım'da, takvimin önünde tamamlandı.
