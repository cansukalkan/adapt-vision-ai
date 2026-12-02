# Sprint 6 Kabul Kaydı ve Proje Kabul Tablosu (AC-01…AC-34)

- **Tarih:** 16 Kasım 2026
- **Ortam:** Intel Core Ultra 7 155H, Intel Arc grafik, 31,4 GB RAM, Windows 11, Docker Desktop (PostgreSQL 16.6), Python 3.12, torch 2.15.0+cpu
- **Kapsam:** [Sprint 6 planı](../../docs/superpowers/plans/2026-11-16-sprint-06-integrated-product.md) · [DEC-008](../../docs/decisions/DEC-008-final-evaluation-protocol.md)
- **Sonuçlar:**
  - [final_findings.md](../../docs/results/final_findings.md) · [final_v1.md](../../docs/results/final_v1.md)
  - [s5_findings.md](../../docs/results/s5_findings.md)
  - [literatür matrisi](../../docs/literature_matrix.md) · [teslim paketi](../../docs/delivery_package.md)

## Sprint 6 çıkış kapısı (needs §22 S6, §29.2)

| Ölçüt | Durum | Kanıt |
|---|---|---|
| Kısa gerçek canlı vaka | ✅ | demo/sprint-06.md adım 1; Docker temiz kurulumda gerçek vaka (skor 16,2505) |
| Kayıtlı gerçek deney oynatma | ✅ | Kayıt oynatma 1× / 4× / anında (PB-52); ekran 01 |
| Sonuç / ablation raporu | ✅ | s5_matrix.md, final_v1.md, final_findings.md |
| İnsan incelemesi | ✅ | Muayene karar düğmeleri (S4); `human_reviews` |
| Sürüm geri dönüşü | ✅ | rollback.log: v1 → v2 → v1, banka özetleri doğrulandı, skor ve referans birebir geri geldi; şema 0006 → 0004 → 0006 testi |
| Dondurulmuş final değerlendirme, bir kez | ✅ | final_v1 paketi commit `d00911e`; çalışma `final_9483e5e964`; ikinci çağrı reddedildi |
| Güven aralıkları ve sınırlar | ✅ | final_v1.md §1–2, final_findings.md §6 |
| Yeniden üretim | ✅ | reproduce.json: 3/3 kampanya boş önbellekle, fark 0 |
| Paket demo | ✅ | Docker temiz kurulum 7/7 (docker_clean_install.log) |
| Performans raporu | ✅ | performance.json (boşta / ağır yük) |
| İmaj bölme (PB-49) | ✅ | split_images.log: torch'suz API imajı 1,14 GB + worker 3,46 GB; temiz kurulumda galeri vakası uçtan uca |

## Proje kabul tablosu (needs §24)

### Mühendislik

| AC | Durum | Kanıt / not |
|---|---|---|
| AC-01 Kaynak, lisans, etiket, grup ve split manifesti | ✅ | data_card.md, manifests/split_v1.json (S1–S2) |
| AC-02 Kritik decode/şema hataları engelleniyor, temiz örnek bloklanmıyor | ✅ | Hata enjeksiyonu: 5 türde recall 1,00, 0 yanlış alarm (S3) |
| AC-03 Birebir tekrarlar engelleniyor, yakın tekrar ölçülüp sınırı yazılıyor | ✅ | SHA-256 grup kimliği; kalibre yakın tekrar ölçüsü ve "güvenilir değil" raporu (S3) |
| AC-04 DL + klasik referans aynı protokolde; kusur türü uydurulmuyor | ✅ | final_v1.md §1; Denetçi kusur türü iddiasını reddeder |
| AC-05 En az 3 senaryoda farklı rol/araç yolu, karar gerekçesi | ✅ | standart / kalite / belirsiz → yetersiz kanıt (S4) |
| AC-06 D-BADE veri ve model eylemi seçiyor, bütünlük kapısını atlamıyor | ✅ | Matriste iki aileden de seçim; veri sağlığı kapısı bütün seçicilerde ortak |
| AC-07 Bütçe / timeout / hata maliyeti fixture'larında sınır dışı iş yok | ✅ | Nominal bütçe testleri; başarısız deney maliyeti öder; iş kirası (lease) zaman aşımı testleri |
| AC-08 Rapor iddiaları kaynağa veya açık eksik kanıt etiketine bağlı | ✅ | İddia–kaynak denetimi; "kanıt yok" (S5) |
| AC-09 Hash doğrulamalı geri dönüş | ✅ | rollback.log; özet uyuşmazsa geçiş reddi (test) |
| AC-10 Tam yeniden üretim metadata'sı; en az 3 run tolerans içinde | ✅ | reproduce.json (3/3, fark 0). Not: "temiz ortam" = aynı makinede boş önbellek; ayrıca Docker temiz kurulumu muayene skorunu birebir verdi |

### Bilimsel

| AC | Durum | Kanıt / not |
|---|---|---|
| AC-11 E0–E4 ve fixed/random/rule/D-BADE; ikincil koşulların durumu açık | ✅ | B2/B3/B4 çalıştırılmadı ve üstünlük iddiası yok |
| AC-12 ≥3 tekrar; bütçe, aday uzayı, başlangıç eşitliği | ✅ | 3 seed; aynı katalog, nominal bütçe ve E0 |
| AC-13 Ablation, alt grup hata analizi, başarısız denemeler, toplam maliyet | ✅ | 2 ablation; kusur türü profili (Hata Analisti); 0 başarısız; nominal + gerçek maliyet |
| AC-14 Final öncesi dondurma kaydı; test erişimi ajanlardan ayrık | ✅ | protocol_v1 + final_v1 özetleri; final modülü yalnız CLI'dan, final alanı proje dışında |
| AC-15 Ortalama, varyasyon, eşleştirilmiş fark, GA; sınırlar | ✅ | s5_matrix.md, final_v1.md |
| AC-16 Üstünlük çıkmasa da hipotez durumu açık; seçici sunum yok | ✅ | Ana sonuç geliştirmede belirsiz, finalde D-BADE aleyhine (anlamlı değil); olduğu gibi raporlandı |
| AC-17 Özgünlük literatür matrisiyle sınırlı; D-BADE "önerilen yöntem" | ✅ | literature_matrix.md (5 doğrulanmış kaynakla sınırlı; tam tarama tez metninde) |

### Koşullu

| AC | Durum | Not |
|---|---|---|
| AC-18 Sensör modülü | — | Açılmadı; iddia yok |
| AC-19 Risk modülü | — | Açılmadı; iddia yok |
| AC-20 İkinci veri seti yoksa genelleme iddiası yok | ✅ | Tek veri seti; metinlerde çoklu veri seti iddiası yok |

### Yerel çalışma ve 3D ofis

| AC | Durum | Kanıt / not |
|---|---|---|
| AC-21 CPU-only | ✅ | torch CPU; GPU gerekmiyor |
| AC-22 60 dakika, 55. dakika kuralı, gerçek süreyle test | ✅ | session_60min.log (S3) |
| AC-23 Duraklat / kapat / devam; ani sonlandırmada yalnız son parça | ✅ | S2–S3 testleri; S6'da veri tabanı kopunca yeniden bağlanma (PB-51) |
| AC-24 RAM / CPU / gecikme pilotu | ✅ | cpu_pilot_s1.md, performance.json |
| AC-25 Supervisor + ≥3 uzman avatarı, görev aktarımı, ayrıntı paneli | ✅ | 30 ajan, 30/30 gerçek işte |
| AC-26 Canlı / kayıt / sentetik ayrımı | ✅ | Rozetler; gerçek ajan yokken "çalışıyor" gösterilmiyor |
| AC-27 Tarayıcı kapanması worker'ı düşürmüyor; reconnect tutarlı; final sızmıyor | ✅ | Otomatik tarayıcı testi 8/8 (S4); final bilgisi arayüzde yok |
| AC-28 720p düşük kalite 30 FPS hedefi, worker açık/kapalı | ✅ | 1280×720'de 3D medyan 30 FPS (worker yükte ve boşta), düşük güç 12 FPS (fps_720p.json). Önceki 22–24 FPS'in nedeni kare sınırındaki kayma hatasıydı (frameCap.ts). Düzeltme sonrası ölçüm ekransız Edge'de (GPU açık). Not: ölçüm 2 Aralık ofis dekorundan önce; dekor sonrası yeniden ölçülmedi |
| AC-29 Kayıtlı akış yeniden açılışta oynatılıyor, yeni hesaplama yok | ✅ | Kayıtlar veri tabanında; oynatma yalnız olay okur |
| AC-30 S1–S6 demo, senaryo, sürüm notu, kabul | ✅ | releases/sprint-0{1…6}, demo/sprint-0{1…6}.md |
| AC-31 Gerçek PostgreSQL: migration, job/event, tekrar önleme, kalıcılık | ✅ | 240 entegrasyon ve birim testi gerçek PostgreSQL'de |
| AC-32 Compose: S6'da temiz kurulum / durdur / devam | ✅ | docker_clean_install.log 7/7 (ayrı test hacmiyle; asıl veri korunarak) |
| AC-33 Boş veri tabanına restore | ✅ | S3 |
| AC-34 Supabase | — | Seçilmedi; iddia yok |

## Bu sprintte bulunan ve düzeltilen sorunlar

- **Eski imajın migrate servisi:** Docker Desktop yeniden başlayınca eski imaj (şema 0005'e kadar) yeni veri tabanında çalıştı ve hata verdi. Sprint 5'teki açıklanamayan veri tabanı yeniden başlatmasının nedeni büyük olasılıkla buydu. İmaj yeniden derlendi; worker artık bağlantı kopunca yeniden bağlanıyor (PB-51, gerçek ortamda doğrulandı).
- **Compose hacim adı sabit:** Ayrı bir proje aynı veri hacmini kullanırdı. Temiz kurulum testi bu yüzden ayrı bir ek dosyayla (`docker/compose.clean-test.yaml`) yapıldı.
- **Performans betiği:** İlk iki denemede yük, bazı ölçümler bitmeden sona erdi. Ölçüm sırası ve yük süresi düzeltildi; geçersiz bir satır raporda işaretli.

## Yapılmayanlar

- **PB-53:** D-BADE iyileştirmesi yeni ön kayıtla yapılmadı. Final, iyileştirilmemiş D-BADE ile yapıldı.
- **PB-48:** 2 Aralık'ta vaka zinciri için yapıldı ([DEC-012](../../docs/decisions/DEC-012-quality-rules-v2.md)). Deneyler ve veri sağlığı v1 kuralında kaldı; dondurulmuş sonuçlar etkilenmedi.
- **FPS ölçümü:** 2 Aralık'ta gerçek ekranda ilk ölçüm 22–24 FPS idi. Kare sınırındaki kayma hatası düzeltildikten sonra 720p'de medyan 30 FPS (fps_720p.json). (yukarıda AC-28)

## Testler

- Python: **240 geçti** (unit + gerçek PostgreSQL), `ruff` temiz
- Arayüz: **29 geçti**, `tsc` temiz

## Kapanış rötuşu (17 Kasım 2026, ürün sahibi isteği)

Ürün sahibi: "vakaları incele derken sadece 6 fotoğraf çıkmamalı; projeye dair daha fazla şey arayüzde görünmeli." Kural: [DEC-009](../../docs/decisions/DEC-009-case-gallery-and-image-split.md).

| Ne | Kanıt |
|---|---|
| Vaka galerisi: 6 → 35 görüntü, 4 ürün, 21 kusur türünün hepsi; yalnız dev_search test görüntüleri | `demo/gallery/gallery.json`; ekran 02, 03 |
| Görüntü seçiminde ürün / durum filtresi, Türkçe kusur adları, sayaçlar, bağlantıyla filtre (`#urun=zipper&durum=kusurlu`) | ekran 03 |
| Yeni **Proje** sekmesi: veri bölümleri, galeri, 30 ajan, final AUROC, D-BADE sonucu, model sürümleri, kararlar (yalnız kayıtlı dosyalardan) | ekran 04 |
| Galeri vakası gerçek zincirde: fermuar · ayrık diş, skor 4,4111, 25 adım, rota "belirsiz", Split Bekçisi "dev_search (demo kopyası, kaynağı denetlendi)"; Docker'da aynı skor | split_images.log adım 6 |
| Deneyler etkilenmedi: `fixtures.json` (deney hariç tutma listesi) değişmedi; kilit dosyasında paket sürümü değişmedi | git diff |

## Muayene modeli v3 ve doğruluk metrikleri (17 Kasım 2026, ürün sahibi isteği)

Ürün sahibi: "doğruluğun kaç olduğu metriklere dikkat etmemiz ve bunları yüksek tutmamız gerekiyor." Kural: [DEC-010](../../docs/decisions/DEC-010-inspection-model-v3-preregistration.md).

| Ne | Kanıt |
|---|---|
| Sıra: ön kayıt → geliştirme araması → paket donduruldu → final bir kez | git `50bfe58` → `56b475b` → `d76a1dd` → `10f6716` |
| Aday seçimi (dev_search, 6 ürün): PatchCore 256 seçildi; ortalama AUROC 0,982 (v1 0,860) | [model_v3_dev.md](../../docs/results/model_v3_dev.md) |
| Vida / hap / ahşap final (bir kez, `final_3460bce710`): v3 AUROC 0,973 / 0,949 / 0,995, dengeli doğruluk %91,7 / %90,6 / %97,8. v1 ile karşılaştırma: ahşapta v1 1,000 | [final_v3.md](../../docs/results/final_v3.md), final_v3_run.log |
| Eşikli metrikler: doğruluk, dengeli doğruluk, kesinlik, duyarlılık, özgüllük, F1, karışıklık matrisi, "hep kusurlu" taban değeri, bootstrap güven aralığı | `evaluation/thresholds.py` |
| Boş önbellekle yeniden kurulum birebir aynı skorlar | model_v3_dev.md §5 |
| v3 etkin (kayıt `v3`, içerik özeti doğrulandı); vaka ekranında model kararı, karar eşiği ve ölçülmüş metrikler; v1'e geri dönüş: `adapt model rollback` | ekran 05, 06, 07 |
| Metal somun: işletim eşiği (ön kayıt dışı, final yok), arayüzde ve notlarda öyle etiketli | `reports/model_search/v3_operational.json` |
| Testler: Python 259, arayüz 29 | — |

## Mimari bileşenler, LLM'siz (17 Kasım 2026, ürün sahibi isteği)

Kural: [DEC-011](../../docs/decisions/DEC-011-architecture-components-no-llm.md) · Rehber: [architecture_components.md](../../docs/architecture_components.md). LLM bileşeni ürün sahibi kararıyla kapsam dışı.

| # | Bileşen | Kanıt |
|---|---|---|
| 1 | MCP | `adapt mcp`, 8 araç. Uçtan uca stdio: vaka açıldı, 24 adım, Hakem 9/9 (mcp_smoke.log) |
| 2 | A2A | 30 ajan kartı. Gerçek 10 vakada 239 görev, kuraldışı geçiş 0 |
| 4 | RAG | Karma getirme. Gerçek iddia sorgularında BM25 ile aynı pasajlar; konu kuralı korunur |
| 5 | CAG | LRU + `context_cache` (migration 0008). İsabet = ıska sonucu (testli) |
| 6 | Sözleşmeler | 8 JSON Schema. Gerçek mesajlar ve API yanıtları doğrulandı; sürüm kuralı testli |
| 7 | Güvenlik | 30/30 rol Ed25519. Kurcalanmış, imzasız ve yanlış rol adına mesaj reddedilir |
| 8 | TAG | Vaka 29, kampanya 12 adım. Vaka zinciri rol atamasını graftan yapar |
| 9 | Bağlantı | WebSocket: kopup yeniden bağlanınca tekrar ve kayıp yok (testli) |
| 10 | Judge | 9 kriter. Değiştirilmiş mesaj ve dosya yakalanır (testli) |
| — | Temiz Docker kurulumu | Bütün bileşenler ✓ (architecture_clean_install.log); v3 vakası Docker'da yerelle aynı skor (0,8286) |
| — | Testler | Python 289, arayüz 29 |

Bu iş sırasında bulunan ve düzeltilen iki hata:
- **Saklanan mesaj ile imzalanan mesaj farklıydı.** Hakem ilk çalışmada yakaladı; mesaj artık normalize edilmiş haliyle imzalanıyor ve imzalı hali saklanıyor.
- **API imajında `httpx` eksikti.** Temiz kurulum testi yakaladı; paket ana bağımlılığa taşındı ve derlemeye içe aktarma kontrolü eklendi.

## Kapanış düzeltmeleri (2 Aralık 2026, ürün sahibi: "eksikleri giderelim")

| Ne | Kanıt |
|---|---|
| PB-48 bulanıklık kuralı v2 (vaka zinciri): karanlık ama keskin görüntüde yanlış uyarı %93 → %0; güçlü bulanıklık %100 yakalanır (14 ürün, kalibrasyondan ayrı örneklem) | DEC-012, `configs/quality/blur_v2.json`, test_blur_v2.py |
| Gerçek ekran: kayıt oynatma sırasında 22–24 FPS (düzeltme öncesi; sonra 30 FPS, fps_720p.json); canlı akış WebSocket ile; 1× oynatma ~2,7 dk → 2× hız eklendi | real_screen.json |
| Yazma uçlarında commit yanıttan önce (FastAPI `scope="function"`): yeni açılan vakanın hemen okunamaması bir kez gözlendi | deps.py |
| Ayrı demo veri tabanı ve tek komutluk başlatma (Docker Desktop → db → sunucu + worker → kontrol) | scripts/demo_start.ps1, demo_db.py |
| Docker Desktop yeniden başlayınca kaybolan port yönlendirmesi için onarım adımı | demo/final_demo.md "Hazırlık" |
| 3D ofiste uzun ajan isimleri iki satıra kırılır | agents/style.css |

**Açık kalanlar:**
- PB-53 (D-BADE iyileştirmesi, yeni ön kayıt ve yeni veri gerektirir);
- 2× oynatma süresinin gerçek ekranda ölçümü;
- GitHub'a gönderim (depo adresi bekleniyor).

## Doğruluk ve teslim paketi tamamlama (2 Aralık 2026, ürün sahibi: "tüm eksikleri plana uygun yapalım")

| Ne | Kanıt |
|---|---|
| v3'ün final testi hiç açılmamış 9 üründe ölçümü: ön kayıt `93ea4ea` → geliştirme `25e7eed` → paket `0452c3f` → final bir kez (`final_d40cb876c2`); ikinci çalıştırma reddedildi | DEC-013, final_v4.md, final_v4_run.log |
| 12 ürünlük v3 final özeti: ortalama AUROC 0,976, dengeli doğruluk %93,3, doğruluk %92,6. 10 üründe dengeli doğruluk %90'ın üstünde; diş fırçası %60,8 (raporda olduğu gibi duruyor) | final_v3_all.md |
| v3.1 etkin: aynı model; 15 ürünün eşiği ve ölçülmüş başarısı vaka ekranında | registry.json |
| AC-28 karşılandı: 720p'de 30 FPS | fps_720p.json |
| Teslim paketi 4: model kartı | docs/model_card.md |
| Teslim paketi 7: değerlendirme rubriği, 18 vakalık insan inceleme seti ve rapor betiği | report_rubric.md, human_review.py |
