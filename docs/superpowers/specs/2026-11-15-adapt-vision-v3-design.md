# ADAPT-Vision AI v3 — Tasarım (sıfırdan yeniden yazım)

- **Tarih:** 15 Kasım 2026
- **Dayanak:** [`needs.md`](../../../needs.md) v3.0 (gereksinimlerin tek kaynağı)
- **Durum:** Kabul edildi (ürün sahibi, 15 Kasım 2026)

Bu belge, `needs.md`'deki isteklerin **nasıl** kurulacağını özetler. Gereksinimleri tekrar etmez; çelişki olursa `needs.md` geçerlidir.

## 1. Kısaca ne yapıyoruz?

Fabrika parçalarının fotoğraflarında **olağan dışı izleri (anomali)** bulan bir sistem kuruyoruz. Sistem bulduğu izi ısı haritasıyla gösterir ve kararı insana bırakır. Sistemin içinde birkaç "ajan" (görevi belli yazılım rolleri) çalışır. Bu ajanların ne yaptığı, tarayıcıda açılan küçük bir **3D ofiste** izlenir.

Tezin araştırma sorusu, sınırlı bir bilgisayar bütçesinde bir sonraki deneyin nasıl seçileceğidir. Deney ya verinin iyileştirilmesi ya da modelin ayarlanması olabilir. Seçimi yapan yöntemin adı **D-BADE**'dir.

## 2. Temel kararlar

| Konu | Karar | Neden |
|---|---|---|
| Kod | Sıfırdan yazılır. Eski v2 deposu yalnız arşivdir | Ürün sahibi kararı. v3.0 kapsamı köklü biçimde değişti |
| Depo | Yeni, ayrı GitHub deposu (ürün sahibi açar) | Eski geçmiş bozulmaz |
| Dil/araçlar | Python 3.12 + uv; sanal ortam `C:/Users/cansu/.venvs/adapt-vision-v3` | OneDrive, sanal ortam dosyalarını eşitlemeye çalışıp bozar |
| API | FastAPI, Pydantic v2 | needs §17, §19 |
| Veri tabanı | PostgreSQL 16, SQLAlchemy 2 + psycopg 3, Alembic migration | needs §30 |
| Kurulum | Docker Compose. `local-light` profilinde yalnız DB çalışır; `demo` profili S2'de eklenir | needs §30.1 |
| 3D ofis | TypeScript + Vite + Three.js. Build çıktısı FastAPI'den statik olarak sunulur | needs §19.1, §30.1 |
| Görsel model | CPU, dondurulmuş MobileNetV3-Small ve yerel patch-NN (S2'den itibaren) | needs §7.1 |
| Test | pytest. Veri tabanı testleri gerçek PostgreSQL'de (`adapt_test` veri tabanı) koşar | needs §30.2 |

## 3. Veri seti

- MVTec AD'nin tamamı (15 kategori, 6.644 dosya, 4,9 GB) `data/raw/mvtec_ad/` klasöründedir. Bu klasör **git'e girmez**. OneDrive onu buluta eşitler.
- Raw (ham) alan salt-okunurdur: hiçbir kod bu dosyaların üzerine yazmaz.
- Git'e girenler:
  - `data/LICENSE-mvtec_ad.txt` ve `docs/data_card.md` (lisans: CC BY-NC-SA 4.0, ticari olmayan kullanım);
  - `manifests/mvtec_ad_raw.json`: her dosyanın SHA-256 özeti ve kaynak arşivin hash'i;
  - `scripts/verify_dataset.py`: klasör manifestle birebir aynı mı, kontrol eder;
  - `demo/fixtures/`: atıflı birkaç küçük örnek görüntü. Testler ve demo, büyük veri olmadan da çalışabilir.
- Final test verisi, ajanların ve geliştirme sürecinin eriştiği köke bağlanmaz. Split S1'de taslak olarak çıkar, S2'de kilitlenir.

## 4. Mimari (S1'de kurulan parçalar koyu)

```text
Tarayıcı (3D ofis + paneller)  ──HTTP──▶  **FastAPI**  ──▶  **PostgreSQL** (vaka, olay, oturum, iş)
                                              │
                                              └──▶ dosyalar: data/, artifacts/, cache/, checkpoints/
                                              └──▶ CPU worker (S2) ─▶ MobileNetV3 + patch-NN
```

- Tarayıcı veri tabanına doğrudan bağlanmaz. Her şey API üzerinden geçer.
- Ofisteki avatar durumu yalnız backend'deki **olay** kayıtlarından gelir. Animasyon tek başına "iş yapıldı" anlamına gelmez.
- Olaylar `events` tablosunda yalnız eklenerek tutulur ve sıra numarası (`seq`) taşır. Tarayıcı `after_seq` imleciyle yeni olayları çeker.

## 5. Sprint takvimi

| Sprint | Tarih | Demo ürün |
|---|---|---|
| S1 | 16–29 Kasım 2026 | 3D ofis iskeleti + vaka kaydı (PostgreSQL) |
| S2 | 30 Kasım–13 Aralık | CPU görsel muayene MVP, checkpoint/devam, `demo` Compose profili |
| S3 | 14–27 Aralık | Veri sağlığı ve deney masası, 60 dakikalık oturum kapısı, yedekleme/geri yükleme |
| S4 | 28 Aralık–10 Ocak 2027 | Gerçek ajan olaylarıyla çalışan 3D ofis, yeniden bağlanma, replay |
| S5 | 11–24 Ocak | D-BADE araştırma konsolu, E0–E4, protokol dondurma |
| S6 | 25 Ocak–7 Şubat | Bütünleşik ürün: final değerlendirme, ablation, review, rollback |

Her sprint sonunda çalışan bir demo, `sprint-0N-demo` git etiketi, 5–10 dakikalık demo senaryosu, sürüm notu ve ekran görüntüleri teslim edilir (needs §29).

## 6. Sprint 1 kapsamı

1. **Altyapı:**
   - `compose.yaml`: PostgreSQL 16, healthcheck, named volume, yalnız localhost portu.
   - `.env.example`.
   - Ayrıca test veri tabanı.
2. **Şema (migration 0001):**
   - `sources`, `assets`, `cases`, `sessions`, `jobs` tabloları.
   - `events` tablosu: yalnız ekleme yapılır, `seq` taşır.
   - Kurallar: unique, FK ve check kısıtları.
3. **Seed:** demo fixture'ını `sources` ve `assets` tablolarına yazar. İki kez çalıştırılınca kayıt çoğalmaz.
4. **API:**
   - `GET /api/health`: DB bağlantısı ve şema sürümü.
   - `GET /api/assets`.
   - `POST /api/cases`: vaka oluşturur ve aynı transaction'da `case_created` olayını yazar. `idempotency_key` desteklenir.
   - `GET /api/cases`, `GET /api/cases/{id}`.
   - `GET /api/office/state` ve `GET /api/office/events?after_seq=N`.
   - `GET /api/assets/{id}/image`.
5. **Ofis arayüzü:**
   - Tek oda, 4 masa, 4 boşta avatar, ortak pano.
   - Kalıcı mod rozeti. S1'de ajan çalışmadığı için avatarlar yalnız "boşta" görünür.
   - Avatara tıklayınca rol paneli açılır.
   - 2D görev listesi.
   - Vaka ekleme paneli: görüntü seç → vaka oluştur. Durum "henüz analiz edilmedi" olarak görünür.
   - Görünmeyen sekmede render durur, 30 FPS tavanı, DPR=1.
6. **Veri:**
   - SHA-256 manifesti ve doğrulama betiği.
   - Kapsam matrisi (çatlak/korozyon/deformasyon → MVTec kusur türleri).
   - Grup bazlı split taslağı.
7. **CPU pilotu:** MobileNetV3-Small ile 5 görüntü ısınma + 20 görüntüde süre ve RAM ölçümü. Sonuç `docs/pilot/cpu_pilot_s1.md` dosyasına yazılır.
8. **Belgeler:**
   - Herkesin anlayacağı bir README.
   - Scrum belgeleri: backlog, DoD, planning, review, retro.
   - Sürüm notu ve demo senaryosu.

**Kabul (S1):** Ofisi aç → örnek vaka oluştur → listeden seç → API'yi ve DB container'ını yeniden başlat → vaka hâlâ duruyor. Gerçek PostgreSQL testleri geçiyor. Ekran görüntüleri `releases/sprint-01/` altında.

## 7. Hata davranışı

- DB'ye ulaşılamazsa API `503` döner ve arayüz bunu açıkça yazar. Sessizce SQLite'a geçilmez.
- Hatalar yapılandırılmış kodlarla döner (needs §17): `INVALID_SCHEMA`, `NOT_FOUND`, `IDEMPOTENCY_CONFLICT` vb.
- Aynı `idempotency_key` aynı içerikle tekrar gelirse aynı vaka döner. Farklı içerikle gelirse `409` döner.

## 8. Anlaşılırlık ilkesi

README, arayüz metinleri ve demo senaryoları sade Türkçeyle yazılır. Teknik terim ilk geçtiği yerde tek cümleyle açıklanır. Her sprintte gerçek ekran görüntüleri alınır ve sürüm notuna eklenir.
