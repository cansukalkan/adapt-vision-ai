# Sprint 3 Kabul Kaydı

- **Tarih:** 15 Kasım 2026
- **Ortam:** Intel Core Ultra 7 155H, 31,4 GB RAM, Windows 11, Docker Desktop (WSL2), PostgreSQL 16.6, Python 3.12, torch 2.15.0+cpu
- **Kapsam:** [Sprint 3 planı](../../docs/superpowers/plans/2026-11-15-sprint-03-data-health-experiment-desk.md) · [DEC-004](../../docs/decisions/DEC-004-action-catalog-and-guardrails.md)
- **Bulgular:** [docs/results/s3_findings.md](../../docs/results/s3_findings.md) · Ham pilot tablosu: [pilot_s3_capsule.md](../../docs/results/pilot_s3_capsule.md)

## Çıkış kapısı (needs §22 S3, §29.2)

| Ölçüt | Durum | Kanıt |
|---|---|---|
| Kontrollü bozuk/düşük kalite/tekrarlı örnek → kalite bayrağı ve karantina | ✅ | Hata enjeksiyonu: 5 türde recall 1,00, temiz kopyada 0 yanlış alarm (bulanıklık precision 0,50, bilinen sınır) |
| Yakın tekrar ve split çakışması | ✅ | Kalibre ölçü + güvenilirlik kontrolü; capsule'da "güvenilir değil" açıkça raporlanıyor |
| Kontrollü bozulmalar ve veri sürümü / lineage | ✅ | `conditions-v1`; `dataset_versions` (kök split → kategori/koşul), test |
| İzinli veri/model adayı seçimi; sonuç ve maliyet karşılaştırması | ✅ | B0/B1/B6 × 3 koşul pilotu (9 kampanya, 35 aday, 0 hata) |
| Kurallar sonuçtan önce | ✅ | DEC-004 commit'i (`5ad1302`) ilk aday ölçümünden önce |
| Aday başına iş parçası; bitmiş adım tekrarlanmaz | ✅ | Duraklayıp yeni oturumda süren kampanyada her ajan adımı 1 kez |
| 60 dakikalık oturum kapısı (FR-22, NFR-13) | ✅ | Gerçek süreli test (aşağıda) |
| Yedek → boş veri tabanına geri yükleme (FR-31, AC-33) | ✅ | Gerçek PostgreSQL testi + gerçek veri tabanında doğrulama (aşağıda) |
| Ürün sahibi isteği: her bölüm görünür ve anlaşılır | ✅ | Deneyler sekmesi, ekran görüntüleri |

## Gerçek 60 dakikalık oturum testi

Senaryo: [scripts/session_60min_test.sh](../../scripts/session_60min_test.sh) · Kayıt: [session_60min.log](session_60min.log)

| # | Beklenen | Sonuç | Ekran |
|---|---|---|---|
| 1 | Oturum `session_b603717087` gerçek saatle açık (16:08:32) | ✅ Pilot kampanyaları bu oturumda koştu | [01](screenshots/01-deneyler.png) |
| 2 | 54,5. dakikada açılan kampanya, adayı 55. dakikayı aşacağı için duraklar | ✅ 17:03:10 · "Tahmini 90 sn'lik iş 55. dakikayı aşar; bir sonraki oturuma bırakıldı." | [03](screenshots/03-oturum-55dk-kampanya-duraklar.png) |
| 3 | 55. dakikadan sonra yeni kampanya açılamaz | ✅ 17:03:39 · HTTP 409 `SESSION_REQUIRED`; oturumda `can_start_new_work: false` | [04](screenshots/04-oturum-55dk-yeni-is-yok.png) |
| 4 | 60. dakikada oturum kapanır | ✅ Bitiş zamanı 17:08:32 (tam 3.600 sn); `session_closed` olayı | [05](screenshots/05-oturum-60dk-kapandi.png) |
| 5 | Oturum yokken kampanya işi alınmaz | ✅ İş `queued` kaldı | — |
| 6 | Yeni oturumda kampanya kaldığı yerden sürer | ✅ (düzeltmeden sonra) 4 aday, 3 kabul, 0,812 → 0,919; ajan adımlarının her biri 1 kez | [06](screenshots/06-yeni-oturumda-kaldigi-yerden.png) |

**Test sırasında bulunan ve düzeltilen hatalar:**

1. **Duraklat-al döngüsü.** Oturum kapısının reddettiği iş kuyruğa dönüyor ve worker onu hemen tekrar alıyordu.
   - 55. dakikadan önceki son 22 saniyede 575 `campaign_paused` olayı oluştu.
   - Yeni oturumda kampanya eski (kapalı) oturumun kapısına baktığı için 5 dakikada 7.211 olay daha oluştu.
   - Veri kaybı olmadı. Olaylar ekleme-yalnız kuralı gereği silinmedi.
   - **Düzeltme:**
     - kapı şu an açık oturuma bakar;
     - kapının reddettiği iş o oturuma ertelenmiş olarak işaretlenir ve aynı oturumda tekrar alınmaz.
   - Regresyon testi: `test_gate_deferred_campaign_is_not_reclaimed_in_the_same_session_and_resumes_in_the_next`. Düzeltmeden sonra 0 döngü olayı.
2. **Geç okunan oturumun bitiş zamanı.** Test terminali 60. dakikadan önce kapandı; oturum 18:51'de okunduğunda bitişi "okunma anı" olarak yazılacaktı. Düzeltme: oturum, süre dolduğu anda kapanmış sayılır (test eklendi). Bu nedenle 4–6. adımlar 18:51–19:01 arasında, aynı veri tabanı üzerinde tamamlandı.

## Yedek ve geri yükleme

| Kontrol | Sonuç |
|---|---|
| Gerçek PostgreSQL entegrasyon testi (`test_backup_restore.py`) | ✅ 2 test: geri yükleme eşit; çalışan iş varken yedek reddedilir |
| Gerçek veri tabanı yedeği `20261115T160154Z` (2,4 MB dump) | ✅ Geçici boş veri tabanına yüklendi: 14 tablo, 123.954 satır, son olay 16.272, şema 0004 |
| Tablo sayıları · son olay imleci · şema · yetim kayıt · dosya özetleri · örnek vaka | ✅ 6/6 |
| Geçici veri tabanı silindi | ✅ |

## Testler

- Python: **155 geçti** (unit + gerçek PostgreSQL entegrasyon), `ruff` temiz
- Arayüz: **25 geçti** (vitest), `tsc` temiz, `vite build` başarılı

## Bilinen sınırlar

- Pilot tek seed ve tek kategori; seçiciler arasında üstünlük iddiası yok.
- Pilot süreleri paylaşılan önbellekten etkileniyor (PB-46, S5).
- Bulanıklık kuralı karanlık görüntüyü de bulanık sayıyor (PB-48).
- Docker demo profili bu sprintte yeniden kabul testinden geçirilmedi. Değişen kod imaja `docker compose --profile demo up -d --build` ile girer.
