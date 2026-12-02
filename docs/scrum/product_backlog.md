# Product Backlog

Öncelik: **MUST** (tez için zorunlu) · **SHOULD** · **COULD** (needs §2). SP = story point (göreli iş büyüklüğü).

## Sprint 1 — Ofis ve vaka kayıt ürün iskeleti ✅

| ID | Madde | Öncelik | SP | Durum |
|---|---|---|---|---|
| PB-01 | Proje iskeleti, ayarlar, `.env.example` | MUST | 1 | ✅ |
| PB-02 | MVTec AD'nin projeye alınması, SHA-256 manifesti, doğrulama komutu, veri kartı | MUST | 3 | ✅ |
| PB-03 | Hedef kusur kapsam matrisi (çatlak/korozyon/deformasyon) | MUST | 2 | ✅ |
| PB-04 | Lisanslı demo fixture'ı ve grup bazlı split taslağı | MUST | 3 | ✅ |
| PB-05 | Docker Compose PostgreSQL, migration 0001, gerçek DB test düzeneği | MUST | 3 | ✅ |
| PB-06 | Seed, vaka (idempotent) ve olay kayıtları (aynı transaction) | MUST | 3 | ✅ |
| PB-07 | FastAPI: sağlık, görüntü, vaka, ofis durumu, olay imleci | MUST | 5 | ✅ |
| PB-08 | 3D ofis: oda, 4 avatar, paneller, 2D liste, bağlantı rozeti | MUST | 8 | ✅ |
| PB-09 | CPU kaynak pilotu (20 görüntü) | MUST | 2 | ✅ |
| PB-10 | Sprint 1 kabulü, belgeler, ekran görüntüleri | MUST | 2 | ✅ |

## Sprint 2 — Ajanlar bölümü + gerçek ajan zinciri + CPU görsel muayene (DEC-002) ✅

| ID | Madde | Öncelik | SP | Durum |
|---|---|---|---|---|
| PB-40 | Şema 0002/0003: adım sonuçları, tahminler, NOTIFY, worker kalp atışı | MUST | 3 | ✅ |
| PB-15 | Kalıcı iş kuyruğu: lease, uzlaştırma, düzgün kapanış, tamamlanan adımı tekrar etmeme | MUST | 5 | ✅ |
| PB-41 | Veri Uzmanı (bütünlük/kalite) ve Denetçi (iddia sınırı) araçları | MUST | 3 | ✅ |
| PB-12 | MobileNetV3-Small özellik çıkarıcı + hash anahtarlı disk önbelleği | MUST | 5 | ✅ |
| PB-13 | Yerel patch-NN, normal referans aralığı, ısı haritası (orijinal koordinatlarda) | MUST | 5 | ✅ |
| PB-42 | Koordinatör zinciri ve `adapt worker` | MUST | 5 | ✅ |
| PB-43 | API: SSE canlı akış, analiz başlatma, ısı haritası, ajan izi | MUST | 5 | ✅ |
| PB-16 | Muayene sekmesi: ısı haritası, skor/referans, kalite, ajan izi | MUST | 3 | ✅ |
| PB-44 | Ajanlar sekmesi: 5 departman, 9 ajan, yürüyerek görev devri, canlı/kayıt/sentetik | MUST | 8 | ✅ |
| PB-11 | Ana kategori kararı ve split kilidi; final test ayrı köke | MUST | 3 | ✅ |
| PB-14 | Klasik özellik referansı (renk/doku/HOG + en yakın komşu) | MUST | 3 | ✅ |
| PB-17 | `demo` Compose profili: db + api + worker container'ları | MUST | 3 | ✅ |
| PB-18 | AUROC, AUPRC, pixel-AUROC; elle doğrulanmış küçük test | MUST | 3 | ✅ |

## Sprint 3 — Veri sağlığı ve deney masası ✅

| ID | Madde | Öncelik | SP | Durum |
|---|---|---|---|---|
| PB-19 | Görüntü kalite kontrolleri (decode, bulanıklık, pozlama), karantina | MUST | 5 | ✅ |
| PB-20 | Yakın tekrar tespiti (kalibre ölçü + güvenilirlik kontrolü), split çakışma engeli | MUST | 3 | ✅ |
| PB-21 | Kontrollü bozulmalar (aydınlatma, bulanıklık) ve veri sürümü/lineage | MUST | 5 | ✅ |
| PB-22 | Eylem kataloğu ve fixed/random/rule seçicileri, aday başına iş parçaları | MUST | 5 | ✅ |
| PB-23 | 60 dakikalık oturum kapısı (55. dakikada yeni iş yok) | MUST | 3 | ✅ |
| PB-24 | `pg_dump` yedeği + dosya manifesti, boş DB'ye geri yükleme testi | MUST | 3 | ✅ |
| PB-45 | Deneyler sekmesi: veri sağlığı, oturum, kampanya, aday tablosu, kalite–maliyet eğrisi | MUST | 5 | ✅ |

**Sprint 3 pilotundan çıkan yeni maddeler** ([s3_findings.md](../results/s3_findings.md)):

| ID | Madde | Öncelik | SP | Hedef |
|---|---|---|---|---|
| PB-46 | Deney maliyetini önbellekten bağımsız ölçme (soğuk önbellek veya nominal maliyet); ön kayda yazılacak | MUST | 3 | S5 |
| PB-47 | Kabul edilen yapılandırmaların `dev_confirm` üzerinde doğrulanması (seçim yanlılığı kontrolü) | MUST | 2 | S5 |
| PB-48 | Bulanıklık kuralının karanlık görüntüleri de yakalaması: parlaklığa göre normalize keskinlik ölçüsü | COULD | 2 | S6 |
| PB-49 | Docker imaj boyutu: torch'suz API imajı ile worker imajını ayırma (S2 retro aksiyonu) | SHOULD | 2 | S6 |

## Sprint 4 — Gerçek ajanlarla çalışan 3D ofis ✅

| ID | Madde | Öncelik | SP | Durum |
|---|---|---|---|---|
| PB-50 | 30 ajanlık kadro: departman başına 6 ajan, hepsi gerçek alt adıma bağlı (DEC-006, ürün sahibi isteği) | MUST | 8 | ✅ 27/30 gerçek işte, 3'ü S5 |
| PB-25 | Koşullu uzman çağırma: kalite sorunu, çelişki, belirsizlik; en az 3 iz | MUST | 8 | ✅ |
| PB-26 | Şemalı ajan mesajları, izin/şema kapısı, katalog dışı eylem reddi | MUST | 5 | ✅ |
| PB-28 | Yeniden bağlanma ve yenileme için otomatik tarayıcı testi | MUST | 3 | ✅ |
| PB-29 | Düşük güç / 2D modu ve FPS ölçümü | MUST | 2 | ✅ (ağır yük ölçümü S6) |
| PB-30 | Bekleyen insan kararı ve inceleme kaydı | MUST | 3 | ✅ |
| PB-49 | Docker imajını torch'suz API + worker olarak bölmek | SHOULD | 2 | ⏳ S6'ya taşındı |

## Sprint 5 — D-BADE araştırma konsolu ✅

| ID | Madde | Öncelik | SP | Durum |
|---|---|---|---|---|
| PB-31 | D-BADE skorlayıcı, bütçe, kabul/durma kuralları | MUST | 8 | ✅ |
| PB-32 | E0–E4 ve B0/B1/B5/B6 deney matrisi; ön kayıt ve protokol dondurma | MUST | 5 | ✅ 72/72 |
| PB-33 | Kalite–maliyet grafiği ve karar gerekçesi paneli | MUST | 3 | ✅ |
| PB-34 | Kanıt koleksiyonu ve iddia–kaynak doğrulayıcı | MUST | 5 | ✅ |
| PB-46 | Nominal maliyet | MUST | 3 | ✅ |
| PB-47 | `dev_confirm` tek seferlik doğrulama | MUST | 2 | ✅ |
| PB-35 | TPE (B2), tek LLM (B3), statik çok ajan (B4) | SHOULD | 5 | ✕ kapsam dışı (DEC-005, DEC-007) |

**Sprint 5'ten çıkan yeni maddeler:**

| ID | Madde | Öncelik | SP | Hedef |
|---|---|---|---|---|
| PB-51 | Worker, veri tabanı bağlantısı koparsa yeniden bağlansın | SHOULD | 2 | S6 |
| PB-52 | Kayıt oynatmada hız seçeneği | COULD | 1 | S6 |
| PB-53 | D-BADE iyileştirme hipotezleri: yeni ön kayıt, yeni kategori | COULD | 5 | S6 (kapsam izin verirse) |

## Sprint 6 — Bütünleşik ürün ✅

| ID | Madde | Öncelik | SP | Durum |
|---|---|---|---|---|
| PB-51 | Worker, veri tabanı bağlantısı koparsa yeniden bağlansın | SHOULD | 2 | ✅ |
| PB-52 | Kayıt oynatmada hız seçeneği | COULD | 1 | ✅ |
| PB-54 | Sürüm geri dönüşü: model (hash doğrulamalı) ve şema | MUST | 3 | ✅ |
| PB-55 | Yeniden üretim testi (boş önbellek, ≥3 run) | MUST | 2 | ✅ 3/3 |
| PB-56 | Ağır yük altında ofis performansı | MUST | 2 | ✅ |
| PB-57 | Docker temiz kurulum / durdur / devam | MUST | 2 | ✅ |
| PB-58 | Final değerlendirme (dondurulmuş paket, bir kez) | MUST | 5 | ✅ |
| PB-59 | Teslim paketi, literatür matrisi, AC tablosu | MUST | 3 | ✅ |
| PB-49 | Docker imajını torch'suz API + worker olarak bölmek | SHOULD | 2 | ✅ API 1,14 GB |
| PB-60 | Vaka galerisi (35 görüntü, her kusur türü) ve görüntü filtreleri | MUST | 2 | ✅ (ürün sahibi isteği, DEC-009) |
| PB-61 | Proje sekmesi: bütün çalışma tek sayfada | MUST | 2 | ✅ |
| PB-62 | Eşik kalibrasyonu ve doğruluk metrikleri (dengeli doğruluk, F1, karışıklık matrisi) | MUST | 2 | ✅ DEC-010 |
| PB-63 | Muayene modeli v3 (PatchCore 256), ön kayıtlı seçim, vida/hap/ahşap final bir kez | MUST | 5 | ✅ final_3460bce710 |
| PB-64 | v3'ü vaka zincirinde etkinleştirme: model kararı ve ölçülmüş başarı arayüzde | MUST | 3 | ✅ |
| PB-65 | Mimari bileşenler (LLM'siz): MCP, A2A, RAG, önbellek, sözleşmeler, imzalı mesaj, görev grafı, bağlantı, Judge | MUST | 13 | ✅ DEC-011, temiz kurulumda 9/9 (LLM kapsam dışı) |
| PB-48 | Bulanıklık kuralı karanlık görüntüyü ayırsın | COULD | 2 | ✅ vaka zincirinde quality_rules_v2 (DEC-012); deneyler v1'de |
| PB-66 | Sunum demosu: senaryo, ayrı demo veri tabanı, tek komutla başlatma, kurcalama demosu | MUST | 3 | ✅ |
| PB-67 | Gerçek ekranda FPS ve kayıt oynatma ölçümü; 2× oynatma hızı | SHOULD | 1 | ✅ |
| PB-68 | AC-28: 30 FPS sınırındaki kayma hatası | MUST | 1 | ✅ 720p 30 FPS |
| PB-69 | v3'ün 9 yeni üründe final ölçümü (DEC-013) | MUST | 3 | ✅ 12 ürün ort. AUROC 0,976 |
| PB-70 | Model kartı, değerlendirme rubriği, insan inceleme seti | MUST | 2 | ✅ (inceleme kararları ürün sahibinde) |
| PB-53 | D-BADE iyileştirmesi (yeni ön kayıt, yeni kategori) | COULD | 5 | ✖ kapsam dışı bırakıldı (2 Aralık): yeni bir final açmadan iddia değişmez; gelecek çalışma olarak tezde |

## Sonraya kalanlar (COULD)

- İkinci veri seti (VisA)
- Yönetilen Supabase bağlantısı
- Sensör füzyonu ve risk modeli (gerçek eşleşmiş veri yoksa açılmaz)
