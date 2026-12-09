# Sürüm Notu: Sprint 6 (`sprint-06-demo`)

**Tez ve sunuma hazır bütünleşik ürün: final değerlendirme, geri dönüş, yeniden üretim, temiz kurulum** · 16 Kasım 2026

## Bu sürümde neler var?

- **Final değerlendirme (bir kez):**
  - Değerlendirilecek 87 madde final test açılmadan dondurulup commit edildi.
  - Final test, kendi ayrı alanından ve manifest doğrulamasıyla bir kez ölçüldü; ikinci çalıştırma reddediliyor.
  - Sonuç: D-BADE final testte de sabit sıradan iyi değil (−0,039, anlamlı değil). Bunu olduğu gibi raporladık.
- **Muayene modelinin final başarısı:**

  | Kategori | MobileNetV3 + patch-NN | Klasik referans |
  |---|---|---|
  | capsule | 0,842 | 0,770 |
  | tile | 0,909 | 0,952 (bu kez klasik daha iyi) |
  | zipper | 0,784 | 0,676 |

- **Sürüm geri dönüşü:** `adapt model promote / rollback`. Her geçişte normal bankanın dosya özeti doğrulanıyor; uyuşmazsa geçiş reddediliyor.
- **Yeniden üretim:** `adapt experiment reproduce`. 3 kampanya boş önbellekle sıfırdan hesaplandı ve sonuçlar birebir aynı çıktı.
- **Dayanıklılık:** Worker, veri tabanı bağlantısı koparsa artık kapanmıyor, yeniden bağlanıyor.
- **Kayıt oynatma hızı:** 1× / 4× / anında.
- **Temiz kurulum:** Boş bir veri tabanıyla tek komutluk Docker kurulumu, durdur/başlat ve `down`/`up` testleri geçti.
- **Performans:** Ağır hesaplama sürerken ofisin FPS'i değişmiyor; düşük güç ve 2D modları çalışıyor.
- **Vaka galerisi (kapanış rötuşu):** Muayene'de 6 yerine 35 görüntü: kapsül, metal somun, fayans, fermuar ve her kusur türünden örnek. Ürün/durum filtresi ve Türkçe kusur adları var. Galeri yalnız geliştirme bölümündeki test görüntülerinden seçildi; deneyler ve final etkilenmedi (DEC-009).
- **Proje sekmesi:** Bütün çalışma tek sayfada: veri, 30 ajan, final sonuçları, D-BADE cevabı, model sürümleri, kararlar.
- **İki imaj (PB-49):** API imajı torch'suz, 3,47 GB'tan 1,14 GB'a indi; ajan süreci kendi imajında.

- **Muayene modeli v3 (DEC-010):**
  - Model: PatchCore 256 (WideResNet-50). Eşik geliştirme verisinde kalibre edildi; vaka ekranında artık "Model kararı: KUSURLU / SAĞLAM" ve ölçülmüş başarı görünüyor.
  - Vida, hap ve ahşap final testinde bir kez ölçüldü. Dengeli doğruluk v3'te %91,7 / %90,6 / %97,8; v1'de %59,4 / %71,0 / %100.

- **Sunum demosu:** `scripts/demo_start.ps1` tek komutla başlatır; ayrı demo veri tabanı (`adapt_demo`), senaryo `demo/final_demo.md`, bağlantılar `demo/demo_links.md`.
- **Bulanıklık kuralı v2 (PB-48):** karanlık ama keskin görüntüye artık "bulanık" denmiyor (yanlış uyarı %93 → %0).
- **Kayıt oynatma 2×:** yürüyüşlü hızlı oynatma.

## Ekran görüntüleri ve kayıtlar

| Dosya | Ne gösteriyor? |
|---|---|
| [screenshots/01-kayit-aninda-08s.png](screenshots/01-kayit-aninda-08s.png) | Kayıt "anında" hızla oynatıldı; Kanıt Araştırmacısı'nın gerçek sonucu |
| [final_run.log](final_run.log) | Final değerlendirmenin tek çalışması (87 madde, 98 sn) |
| [rollback.log](rollback.log) | v1 → v2 → v1 geri dönüş kanıtı |
| [reproduce.json](reproduce.json) | Boş önbellekle yeniden üretim (3/3) |
| [performance.json](performance.json) | FPS / CPU / bellek: boşta ve ağır yük altında |
| [docker_clean_install.log](docker_clean_install.log) | Temiz kurulum kabulü (7/7) |
| [screenshots/02-muayene-galeri-35.png](screenshots/02-muayene-galeri-35.png) | Muayene: 35 görüntülük galeri, filtreler |
| [screenshots/03-muayene-fermuar-kusurlu.png](screenshots/03-muayene-fermuar-kusurlu.png) | Fermuar + kusurlu filtresi; galeri vakasının ısı haritası |
| [screenshots/04-proje-sekmesi.png](screenshots/04-proje-sekmesi.png) | Yeni Proje sekmesi |
| [split_images.log](split_images.log) | İki imajla temiz kurulum ve galeri vakası (PB-49) |
| [screenshots/05-v3-fermuar-kusurlu-karar.png](screenshots/05-v3-fermuar-kusurlu-karar.png) | v3: model kararı KUSURLU, doğru; ölçülmüş başarı tablosu |
| [screenshots/06-v3-fayans-saglam-karar.png](screenshots/06-v3-fayans-saglam-karar.png) | v3: sağlam fayansa "sağlam" kararı |
| [screenshots/07-proje-v3.png](screenshots/07-proje-v3.png) | Proje sekmesi: v3 final sonuçları ve v1 karşılaştırması |
| [final_v3_run.log](final_v3_run.log) | v3 final değerlendirmesi (vida/hap/ahşap, bir kez, 48 sn) |
| [screenshots/10-yeni-arayuz-muayene.png](screenshots/10-yeni-arayuz-muayene.png) | Yeni arayüz (2 Aralık): Muayene; büyük görüntüler, karar paneli, İnsan Onay Masası |
| [screenshots/11-yeni-arayuz-ajanlar-ofis.png](screenshots/11-yeni-arayuz-ajanlar-ofis.png) | Yeni 3D ofis (beton zemin, pencereler, bitkiler, masada oturan ajanlar ve bilgisayarlar; görüntü 2 Aralık, bitkiler 9 Aralık'ta eklendi) |
| [screenshots/12-yeni-arayuz-deneyler.png](screenshots/12-yeni-arayuz-deneyler.png) | Deneyler: matris özeti bandı |
| [screenshots/13-yeni-arayuz-proje.png](screenshots/13-yeni-arayuz-proje.png) | Proje: ana sonuç kutuları ve 12 ürünlük doğruluk grafiği |

01–09 numaralı görüntüler arayüz yenilemesinden öncesine aittir; içerdikleri sayılar geçerlidir, görünüm eskidir.

## Yenilikler (Sprint 5'e göre)

| Alan | Yenilik |
|---|---|
| Final | `evaluation/final.py`, `final_report.py`; `adapt final freeze / run --once / report`; migration 0007 (`final_runs`); `configs/protocol/final_v1.json` |
| Model | `vision/registry.py`; `adapt model list / register / promote / rollback`; `configs/models/registry.json` |
| Deney | `experiments/reproduce.py`; `adapt experiment reproduce` |
| Worker | Veri tabanı bağlantısı koparsa yeniden bağlanma (1–30 sn artan bekleme) |
| Ofis | Kayıt oynatma hızı |
| Paket | `docker/compose.clean-test.yaml` (temiz kurulum testi için ayrı hacim); Dockerfile `api` / `worker` hedefleri |
| Arayüz | Proje sekmesi (`/proje/`, `/api/project/summary`); görüntü filtreleri; Türkçe etiketler |
| Veri | `adapt data gallery` → `demo/gallery/gallery.json` (DEC-009) |
| Betikler | `scripts/rollback_demo.sh`, `scripts/performance_report.ps1` |
| Belgeler | `docs/results/final_findings.md`, `docs/literature_matrix.md`, `docs/delivery_package.md` |
| Arayüz yenilemesi (2 Aralık) | Tema: siyah / powder blue / kırmızı, tek dosyada değişkenler (`frontend/src/shared/theme.css`), WCAG AA; Poppins yazı tipi (gömülü); Muayene pano düzeni ve sabit sol sütun; Proje ve Deneyler'de özet bandı, Proje'de 12 ürünlük doğruluk grafiği; başlık ikonları |
| 3D ofis (2–9 Aralık) | Modern açık ofis: cilalı beton zemin, beyaz duvar, şehir manzaralı pencereler, saksı bitkileri (paşa kılıcı, kauçuk ağacı, monstera, masa üstü sukulent), siyah metal raflar, oturma köşesi, yazıcı, su sebili, saat (`src/agents/decor.ts`); siyah metal ayaklı ahşap masalar, siyah ofis sandalyeleri, beyaz ekranlar, masa altı çöp kutuları; her masada bilgisayar seti; ajanlar masada oturur, görev devrinde kalkar; masalar arası 3,5 m, sıralar arası 4 m (`configs/office/layout.json`); kontroller sahne dışında |

## Sürüm kimlikleri

| | |
|---|---|
| Git etiketi | `sprint-06-demo` |
| Şema | Alembic `0007` |
| Protokol | `protocol_v1` (`6f148b61…`) |
| Final paketi | `final_v1` (`f880d9cb…`), çalışma `final_9483e5e964` |
| Etkin muayene modeli | `v3` (PatchCore 256, DEC-010); `v1` kayıtta, geri dönülebilir |
| v3 final | `final_v3` (`61c1453e…`), çalışma `final_3460bce710` |

## Bilinen sınırlar

- Worker imajı hâlâ 3,46 GB (CPU torch). API imajı 1,14 GB.
- Bulanıklık kuralı v2 (PB-48, DEC-012) yalnız vaka zincirinde. Hafif bulanıklığı her üründe yakalamıyor (toplam %60); ızgarada bulanıklık denetimi yok.
- 3D ofis gerçek ekranda, kayıt oynatılırken ilk ölçümde 22–24 FPS idi. Kare sınırındaki kayma hatası düzeltildikten sonra 720p'de medyan 30 FPS (fps_720p.json). Boşta sahne çizilmez (güç tasarrufu); düşük güç ve 2D modları çalışıyor.
- 30 FPS ölçümü 3D ofis dekorundan (bilgisayar setleri, pencereler, kitaplık) önce yapıldı; dekordan sonra yeniden ölçülmedi.
- 2× kayıt oynatmanın süresi gerçek ekranda ölçülmedi (tahmin ~1,3 dk; 1× ölçüldü: ~2,7 dk).
- Tek kategori, tek veri seti; LLM yok.
