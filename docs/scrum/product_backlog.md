# Product Backlog — ADAPT-Vision AI

**Product Owner:** Tez öğrencisi · **Uygulayıcı/Scrum Master:** Claude · **Paydaş:** Tez danışmanı
**Kaynak:** [`needs.md`](../../needs.md) · [Tasarım spec'i](../superpowers/specs/2026-11-10-adapt-vision-design.md)
**Ölçek:** Story point (SP) Fibonacci 1-2-3-5-8-13 · **Öncelik:** MUST / SHOULD / COULD (needs §2)

Durum: `todo` · `in_progress` · `done` · `blocked` · `dropped` (kapsam düşürme kaydıyla)

| ID | Backlog maddesi | Gereksinim | Öncelik | SP | Sprint | Durum |
|---|---|---|---|---|---|---|
| PB-01 | Proje iskeleti, kilitli bağımlılıklar, çalışma zamanı ayarları, veri kökü koruması | NFR-11, ADR-004/007 | MUST | 3 | S1 | done |
| PB-02 | Domain sözleşmeleri: enum, hata kodları, UTC zaman, hash tipleri | §16, §17, NFR-01 | MUST | 3 | S1 | done |
| PB-03 | Veri varlıkları (Source, Asset, Annotation, SplitVersion, DatasetVersion, QualityIssue, TransformRun) + JSON Schema sözleşmeleri | §16.1, §5.2, FR-04 | MUST | 5 | S1 | done |
| PB-04 | İçerik hash'leme, atomik manifest yazımı ve dosya bütünlük doğrulaması | §6.2, FR-04, NFR-01 | MUST | 5 | S1 | done |
| PB-05 | Append-only olay günlüğü ve SQLite metadata deposu (idempotent) | §6.2, §17, NFR-04 | MUST | 5 | S1 | done |
| PB-06 | SplitGuard: final test erişim engeli + modül import sınırı testi | FR-14, §5.3, AC-14 | MUST | 3 | S1 | done |
| PB-07 | MVTec AD dizin tarayıcısı ve kategori/kusur kapsam raporu (kategori seçimi için) | §5.1, §12.2, AC-01 | MUST | 5 | S1 | done |
| PB-08 | Ortam yakalama + Colab pilot notebook'u (GPU, backbone ileri geçiş süresi) | NFR-01, NFR-07, §25 | MUST | 3 | S1 | done |
| PB-09 | Protokol v0, literatür matrisi, veri kartı, risk kaydı, ADR'ler | §12.4, §26, AC-17 | MUST | 5 | S1 | done |
| PB-10 | Veri alımı (ingest): lisans/kaynak kaydı, SHA-256, raw alanı, idempotency | FR-01 | MUST | 5 | S2 | done |
| PB-11 | Yapısal + görsel doğrulama, karantina | FR-02, AC-02 | MUST | 5 | S2 | done |
| PB-12 | Exact/algısal tekrar tespiti ve grup oluşturma | FR-03, AC-03 | MUST | 5 | S2 | done |
| PB-13 | Grup bazlı split üretimi, split kilidi ve hash'i | §5.3, FR-14 | MUST | 5 | S2 | done |
| PB-14 | Sürümlü dönüşümler ve lineage zinciri | FR-04, §6.2 | MUST | 5 | S2 | done |
| PB-15 | `AnomalyModel` adapter arayüzü + PatchCore (Anomalib) + koordinat geri eşleme | FR-05, FR-06 | MUST | 8 | S2 | done |
| PB-16 | PatchCore baseline run'ı ve hata profili (FP/FN alt grupları) | §7.3, FR-07 | MUST | 5 | S2 | done |
| PB-17 | LLM sağlayıcı kararı ve veri paylaşım profili (ADR) | §25, NFR-09 | MUST | 2 | S2 | done |
| PB-18 | EfficientAD adapter'ı | FR-05, AC-04 | MUST | 5 | S3 | done |
| PB-19 | Metrikler: AUROC, AUPRC, pixel-AUROC, AUPRO, eşikli metrikler; grup bootstrap | §13 | MUST | 8 | S3 | done |
| PB-20 | Kaynak ölçer (GPU/CPU/duvar süresi/VRAM/token) | §11.2, FR-12 | MUST | 3 | S3 | done |
| PB-21 | Kontrollü bozulma düzeneği (ışık, blur, çözünürlük; 2 şiddet + görülmemiş) | §12.2, RQ5 | MUST | 5 | S3 | done |
| PB-22 | Kalite profili ve drift özeti | FR-07, §6.2 | MUST | 5 | S3 | done |
| PB-23 | Dondurulabilir eylem kataloğu (D/M/A/Stop) + pilot maliyet ölçümü | §11.1, FR-10 | MUST | 5 | S3 | done |
| PB-24 | Job kaydı, worker, timeout, checkpoint, bütçe defteri (rezerv/uzlaştırma) | FR-12, NFR-03/04, AC-07 | MUST | 8 | S4 | done |
| PB-25 | Politika arayüzü + B0 sabit, B1 random, B2 Optuna/TPE, B6 kural | FR-13, AC-11 | MUST | 8 | S4 | done |
| PB-26 | Mesaj sözleşmesi, LLM adapter'ı, ModelRouter (model zinciri), prompt registry, token bütçe kapısı, kural tabanlı fallback | §10.2, ADR-005/011 | MUST | 8 | S4 | done |
| PB-27 | Supervisor durum makinesi + koşullu roller + karar izi kaydı | FR-08/09, AC-05 | MUST | 8 | S4 | done |
| PB-28 | Kanıt koleksiyonu, RAG (FTS5 + yoğun vektör, hibrit erişim), claim–evidence doğrulayıcı, çekimserlik | FR-15/16, AC-08, ADR-011 | MUST | 8 | S4 | done |
| PB-29 | Streamlit: Ajan Karar İzi + Deney Konsolu ekranları | §18, FR-11 | MUST | 5 | S4 | done |
| PB-30 | D-BADE skorlayıcı, kabul/durma kapıları, ampirik fayda/maliyet güncellemesi | §11, FR-11, AC-06 | MUST | 8 | S5 | done |
| PB-31 | B3 tek ajan, B4 statik çok ajan, B5 dinamik çok ajan + D-BADE (arama ailesi PatchCore, DEC-003) | §12.1 | MUST | 5 | S5 | done |
| PB-32 | E0–E4 deney matrisi (EfficientAD E0 referansı, DEC-003 §4), ön kayıt (dondurma) dosyası | §12, AC-12/14 | MUST | 5 | S5 | done |
| PB-33 | Ana tekrarlı deneylerin Colab'da yürütülmesi (≥3 seed) | AC-12 | MUST | 8 | S5 | todo |
| PB-34 | İnsan incelemesi kaydı ve model terfi/rollback | FR-17, FR-18, AC-09 | MUST | 5 | S5 | todo |
| PB-35 | Ablation çalıştırmaları | §12.3, AC-13 | MUST | 5 | S6 | todo |
| PB-36 | dev_confirm + final değerlendirici (ayrı profil) | §12.4, AC-14 | MUST | 5 | S6 | todo |
| PB-37 | İstatistik raporu: eşleştirilmiş farklar, CI, Holm, Pareto | §13, AC-15/16 | MUST | 5 | S6 | todo |
| PB-38 | Streamlit: Muayene, Kanıt/İnceleme, Veri Sağlığı, Sonuç Karşılaştırma | §18, NFR-10 | MUST | 5 | S6 | todo |
| PB-39 | Yeniden üretim paketi (3 run temiz ortamda) ve dışa aktarım | FR-19, NFR-02, AC-10 | MUST | 5 | S6 | todo |
| PB-40 | Veri kartı/model kartları, teslim paketi, demo senaryosu | §24.4 | MUST | 3 | S6 | todo |
| PB-41 | Klasik referans (sabit özellik + outlier) | §7.1 | SHOULD | 3 | S3 | done |
| PB-42 | İkinci veri seti (VisA) doğrulaması | §5.1, AC-20 | SHOULD | 8 | S6 | todo |
| PB-43 | Sensör füzyonu (veri kapısı açılırsa) | FR-20, AC-18 | COULD | 13 | — | todo |
| PB-44 | Risk modeli (veri kapısı açılırsa) | FR-21, AC-19 | COULD | 13 | — | todo |
| PB-45 | Ajan sözleşmeleri: AgentCard, A2AEnvelope, AgentTask, ToolCall/Result, LLMCallRecord, RetrievalResult, JudgeVerdict, CapabilityToken + JSON Schema | §10.2, §16, ADR-011 §6 | MUST | 3 | S4 | done |
| PB-46 | A2A bus: görev yaşam döngüsü, görev aktarımı, sürümlü CaseState senkronizasyonu, olay günlüğü | §10, ADR-011 §2 | MUST | 5 | S4 | done |
| PB-47 | TAG: yetenek etiket sözlüğü + görev dağıtım grafı, sinyal → rol aktivasyonu | §10.1, §12.3, ADR-011 §8 | MUST | 3 | S4 | done |
| PB-48 | MCP: ToolSpec kaydı, ToolGateway, MCP sunucusu (in-memory + stdio) | §17, ADR-011 §1 | MUST | 5 | S4 | done |
| PB-49 | Güvenlik: Ed25519 ajan kimliği, imzalı mesaj, kısa ömürlü yetki tokenı, imzalı onay | §20, NFR-09, ADR-011 §7 | MUST | 5 | S4 | done |
| PB-50 | Judge ajanı: deterministik denetim + rubrikli LLM-as-a-Judge, accept/revise/abstain | FR-16, §21, ADR-011 §10 | MUST | 5 | S4 | done |
| PB-51 | CAG: prompt önbelleği (sabit önek), içerik adresli yanıt/gömme önbelleği, sanal maliyet kaydı | §11.4, ADR-011 §5 | MUST | 3 | S5 | done |
| PB-52 | Transport: SQLite kalıcı kuyruk (ack/retry/dead-letter); MCP HTTP + mTLS; WebSocket olay akışı | §9.2, §17, ADR-011 §9 | SHOULD | 5 | S5 | todo |
| PB-53 | Judge kalibrasyonu: insan etiketli set (≥50), Judge–insan uyumu (Cohen κ) | §21, ADR-011 §10 | MUST | 3 | S5 | todo |
| PB-54 | Ajan Ofisi: izometrik 3B görünüm; her rol bir oda, aktif/atlanan rol vurgusu, `trace.jsonl`'dan mesaj/araç/LLM olaylarının zaman çizelgesiyle yeniden oynatılması (PO isteği, 2026-11-13) | §18, FR-11 | SHOULD | 5 | S6 | todo |

**Kapsam düşürme kapısı (Hafta 7, S4 ortası):** veri+model pipeline'ı bitmediyse PB-42/43/44, gelişmiş UI (PB-38'in yarısı) ertelenir; PB-15/18, veri bütünlüğü, D-BADE ve adil karşılaştırma korunur (needs §22).
