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

## Sprint 2 — Yerel görsel muayene MVP

| ID | Madde | Öncelik | SP |
|---|---|---|---|
| PB-11 | Ana kategori kararı (etiket yeterliliğine göre, sonuç görülmeden) ve split kilidi; final test ayrı köke | MUST | 3 |
| PB-12 | MobileNetV3-Small özellik çıkarıcı + hash anahtarlı, parçalı disk önbelleği | MUST | 5 |
| PB-13 | Yerel patch-NN anomali modeli, ısı haritası, orijinal koordinatlara geri eşleme | MUST | 5 |
| PB-14 | Klasik özellik referansı (renk/doku/HOG + en yakın komşu) | MUST | 3 |
| PB-15 | Kalıcı iş kuyruğu (`jobs`), lease ile tek worker, shard checkpoint, duraklat/devam | MUST | 8 |
| PB-16 | Arayüzde analiz başlatma, skor/ısı haritası görüntüleme, vaka geçmişi | MUST | 5 |
| PB-17 | `demo` Compose profili: db + api + worker container'ları | MUST | 3 |
| PB-18 | Görüntü ve piksel metrikleri (AUROC, AUPRC, pixel-AUROC) ve elle doğrulanmış küçük test | MUST | 3 |

## Sprint 3 — Veri sağlığı ve deney masası

| ID | Madde | Öncelik | SP |
|---|---|---|---|
| PB-19 | Görüntü kalite kontrolleri (decode, bulanıklık, pozlama), karantina | MUST | 5 |
| PB-20 | Yakın tekrar tespiti (algısal hash), split çakışma engeli | MUST | 3 |
| PB-21 | Kontrollü bozulmalar (aydınlatma, bulanıklık) ve veri sürümü/lineage | MUST | 5 |
| PB-22 | Eylem kataloğu ve fixed/random/rule seçicileri, 1–5 dk iş parçaları | MUST | 5 |
| PB-23 | 60 dakikalık oturum kapısı (55. dakikada yeni iş yok) | MUST | 3 |
| PB-24 | `pg_dump` yedeği + dosya manifesti, boş DB'ye geri yükleme testi | MUST | 3 |

## Sprint 4 — Gerçek ajanlarla çalışan 3D ofis

| ID | Madde | Öncelik | SP |
|---|---|---|---|
| PB-25 | Supervisor durum makinesi ve koşullu uzman çağırma (en az 3 yönlendirme izi) | MUST | 8 |
| PB-26 | Şemalı ajan mesajları, izin/şema kapısı, katalog dışı eylem reddi | MUST | 5 |
| PB-27 | Avatar durumlarının gerçek olaylardan gelmesi, görev aktarım çizgisi | MUST | 5 |
| PB-28 | Yeniden bağlanma ve imleç, canlı/kayıt/sentetik mod rozetleri, replay | MUST | 5 |
| PB-29 | Düşük güç / 2D modu ve FPS ölçümü | MUST | 2 |
| PB-30 | Bekleyen insan kararı ve inceleme kaydı | MUST | 3 |

## Sprint 5 — D-BADE araştırma konsolu

| ID | Madde | Öncelik | SP |
|---|---|---|---|
| PB-31 | D-BADE skorlayıcı, bütçe vektörü, kabul/durma kuralları | MUST | 8 |
| PB-32 | E0–E4 ve B0/B1/B5/B6 deney matrisi; ön kayıt ve protokol dondurma | MUST | 5 |
| PB-33 | Kalite–maliyet grafiği ve karar gerekçesi paneli | MUST | 3 |
| PB-34 | Kanıt koleksiyonu ve iddia–kaynak doğrulayıcı | MUST | 5 |
| PB-35 | TPE (B2), tek LLM (B3), statik çok ajan (B4) ikincil koşulları | SHOULD | 5 |

## Sprint 6 — Bütünleşik ürün

| ID | Madde | Öncelik | SP |
|---|---|---|---|
| PB-36 | Dondurulmuş final değerlendirme paketi, güven aralıkları | MUST | 5 |
| PB-37 | Ablation ve sonuç raporu | MUST | 5 |
| PB-38 | Model/veri sürümü geri alma (rollback) | MUST | 3 |
| PB-39 | Temiz kurulumla yeniden üretim, performans ve kabul raporu | MUST | 3 |

## Sonraya kalanlar (COULD)

- İkinci veri seti (VisA)
- Yönetilen Supabase bağlantısı
- Sensör füzyonu ve risk modeli (gerçek eşleşmiş veri yoksa açılmaz)
