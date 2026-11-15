# Sprint 2 — Ajanlar Bölümü, Gerçek Ajan Zinciri ve CPU Görsel Muayene: Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Vaka açılınca gerçek, kural tabanlı ajanlar sırayla çalışır (kabul → veri kontrolü → görsel analiz → denetim → insan onayı). Ajanlar sekmesindeki departmanlı 3D ofiste bu iş anlık olarak, yürüyen ve çalışan avatarlarla görünür.

**Architecture:**
- Ayrı bir `adapt worker` süreci PostgreSQL'deki `jobs` kuyruğundan iş alır, zinciri adım adım yürütür ve her adımın olayını aynı transaction'da yazar.
- Bir trigger her olayda `NOTIFY` gönderir. API bu bildirimi SSE ile tarayıcıya iletir.
- Frontend iki sayfadır (Vite multi-page): Muayene ve Ajanlar. Ajanlar sayfasında bir "yönetmen" olayları her ajan için animasyon kuyruğuna çevirir.

**Tech Stack:** Önceki sprintle aynı. Worker'da torch/torchvision (CPU) ve scikit-learn.

**Spec:** [docs/superpowers/specs/2026-11-15-agents-office-design.md](../specs/2026-11-15-agents-office-design.md)

## Global Constraints

- Canlı modda avatar durumu yalnız backend olayından gelir. Sentetik demo backend'e yazmaz.
- Durum değişikliği ve olayı aynı transaction'da yazılır. Tek worker, tek aktif iş.
- `data/raw` salt-okunurdur. Üretilen dosyalar `cache/` ve `artifacts/` altına (git dışı) atomik olarak yazılır.
- Görsel modelin eğitim verisi yalnız split'in `train` bölmesinden gelir; final test görüntüleri kullanılmaz.
- Eşik ve olasılık uydurulmaz: skor + normal referans aralığı gösterilir.
- 3D: DPR=1, ≤30 FPS, hareket yoksa çizim yok, görünmez sekmede durur.

## Dosya haritası

| Dosya | Sorumluluk |
|---|---|
| `migrations/versions/0002_agents.py` | `events.target_role_id`, `agent_results`, `predictions`, NOTIFY trigger, yeni vaka durumları |
| `configs/office/layout.json` | Departmanlar, ajanlar, masa konumları, renkler |
| `src/adapt_vision/office/layout.py` | Yerleşimi yükleme ve doğrulama; rol durumu türetme |
| `src/adapt_vision/storage/jobs.py` | Kuyruğa alma, sahiplenme (lease), tamamlama, uzlaştırma |
| `src/adapt_vision/agents/pipeline.py` | Koordinatörün durum makinesi: adımlar, devirler, olaylar |
| `src/adapt_vision/agents/tools.py` | Araç sözleşmesi: `ToolContext`, `ToolResult` |
| `src/adapt_vision/agents/data_checks.py` | Veri Uzmanı araçları |
| `src/adapt_vision/agents/validator.py` | Denetçi araçları |
| `src/adapt_vision/vision/encoder.py`, `bank.py`, `heatmap.py`, `analyzer.py` | Görsel model |
| `src/adapt_vision/execution/worker.py` | Worker döngüsü, düzgün kapanış |
| `src/adapt_vision/interfaces/api.py` | Yeni uçlar: layout, stream, analyze, heatmap; olaylar için `trace_id` filtresi |
| `frontend/index.html`, `frontend/ajanlar/index.html` | İki sayfa |
| `frontend/src/shell/*` | Ortak üst menü ve stil |
| `frontend/src/inspection/*` | Muayene sayfası |
| `frontend/src/agents/*` | Ajanlar sayfası: sahne, avatar, yön bulma, yönetmen, akış, modlar, paneller |

### Task 1: Şema 0002 ve yerleşim yapılandırması
- [ ] Test: migration sonrası revizyon `0002`; ORM–şema uyumu; trigger bir olay eklenince `pg_notify` gönderir (LISTEN ile doğrulanır); yeni vaka durumları (`queued`, `analyzing`, `awaiting_review`) kabul edilir.
- [ ] Test: `load_layout()` 5 departman, 9 ajan, 2 araç/masa döndürür; her ajanın departmanı tanımlıdır; kimlikler benzersizdir.
- [ ] Uygula → commit.

### Task 2: İş kuyruğu
- **Interfaces:**
  - `enqueue(session, kind, case_id, payload, dedupe_key) -> Job`
  - `claim_next(session, worker_id, lease_seconds) -> Job | None`
  - `heartbeat(session, job_id, worker_id)`
  - `complete(session, job_id, worker_id, status)`
  - `reconcile_expired(session, now) -> list[str]`
- [ ] Testler:
  - İki sahiplenme aynı işi almaz.
  - Süresi dolan lease `interrupted` olur ve yeniden `queued`'a döner (olay yazılır).
  - Aynı `dedupe_key` iki iş açmaz.
  - Vaka oluşturma işi aynı transaction'da kuyruğa alır.
- [ ] Uygula → commit.

### Task 3: Veri Uzmanı ve Denetçi araçları
- **Interfaces:**
  - `check_asset(ctx, asset) -> ToolResult` (`ok`, `flags`, `measurements`, `error_code`)
  - `validate_result(ctx, case, prediction) -> ToolResult`
- [ ] Testler:
  - Sağlam PNG geçer.
  - Parmak izi uyuşmazsa `ARTIFACT_MISMATCH`.
  - Açılamayan dosya `QUALITY_BLOCKED`.
  - Bulanıklaştırılmış görüntü `blur_warning` alır ama engellenmez.
  - Denetçi: skor NaN ise reddeder; anlamsal kusur iddiası varsa reddeder.
- [ ] Uygula → commit.

### Task 4: Görsel model
- **Interfaces:**
  - `Encoder.extract(image: PIL.Image) -> np.ndarray[(H*W, C)]`
  - `build_bank(category, records, cache_dir, progress_cb) -> Bank`
  - `Analyzer.analyze(asset_path) -> AnalysisOutput` (`score`, `normal_reference_max`, `map_14`, `heatmap_png_path`)
- [ ] Testler (gerçek ağırlıklarla, küçük görüntüler):
  - Çıktı boyutları doğru.
  - Aynı girdi aynı skoru verir.
  - Önbellek isabeti ağı yeniden çalıştırmaz.
  - Isı haritası orijinal boyutta.
  - Bankada yalnız `train` görüntüleri var.
- [ ] Uygula → commit.

### Task 5: Ajan zinciri ve worker
- [ ] Testler (görsel model sahte bir araçla değiştirilerek):
  - Olay sırası spec §4'teki gibi.
  - Her olayın `role_id` ve `target_role_id` değerleri doğru.
  - Vaka durumu `queued → analyzing → awaiting_review`.
  - Kalite engelinde zincir durur ve vaka `failed` olur.
  - Yarıda kalan iş tamamlanmış adımları tekrar yapmaz.
  - Çağrılmayan roller gerekçeleriyle karar kaydında yer alır.
- [ ] `adapt worker` komutu: tek iş, düzgün kapanış (`Ctrl+C`'de aktif adım biter).
- [ ] Commit.

### Task 6: API
- [ ] Testler:
  - `/api/office/layout` departmanları ve ajanları döndürür.
  - `/api/office/stream` yeni olayı SSE ile verir (`id: seq`).
  - `POST /api/cases/{id}/analyze` işi idempotent olarak kuyruğa alır.
  - Vaka ayrıntısı analiz, kalite ve ajan izini içerir.
  - Isı haritası yalnız `artifacts/` altından sunulur.
  - `?trace_id=` filtresi çalışır.
- [ ] Commit.

### Task 7: Frontend — kabuk ve Muayene sayfası
- [ ] Vite multi-page yapısı ve ortak üst menü (Muayene / Ajanlar).
- [ ] Muayene sayfası:
  - Vaka ayrıntısında ısı haritası (orijinal görüntüyle yan yana ve üst üste).
  - Skor ve normal referans aralığı.
  - Kalite kontrol sonuçları.
  - Ajan izi.
  - "Analizi başlat" düğmesi.
- [ ] Build ve ekran görüntüsü → commit.

### Task 8: Frontend — Ajanlar sayfası
- [ ] Vitest:
  - `planPath(from, to, layout)` koridor üzerinden ara noktalar üretir.
  - `Director`:
    - olaylardan ajan başına eylem kuyruğu üretir;
    - `handoff` bir yürüyüş + teslim + dönüş;
    - tekrar ve eski olaylar atlanır;
    - modlar karışmaz.
  - Sentetik senaryoda bütün olaylar `mode: "synthetic"`.
- [ ] Sahne:
  - departman zeminleri, bölmeler, tabelalar, mobilya;
  - insansı avatarlar (yürüme, yazma, teslim);
  - sunucu dolabı, onay masası, durum ekranı;
  - departmana veya ajana odaklanma.
- [ ] Paneller: şu an çalışanlar, canlı akış, ajan ayrıntısı, mod seçimi (CANLI / GERÇEK KAYIT / SENTETİK DEMO), "yalnız çalışanlar".
- [ ] SSE istemcisi: imleçle yeniden bağlanma, 2 saniyelik yoklamaya dönüş.
- [ ] Build ve ekran görüntüleri → commit.

### Task 9: Uçtan uca kabul ve teslim
- [ ] `docker compose` + `adapt serve` + `adapt worker`. Gerçek bir vaka oluştur. Ajanlar ekranında zincirin ilerlemesinin ekran görüntüleri (çalışma anı, devir anı, bitiş).
- [ ] Worker'ı iş ortasında öldür, yeniden başlat: iş uzlaştırılır ve tamamlanır.
- [ ] Belgeler: README, demo senaryosu, sürüm notu, kabul kaydı, review/retro, backlog güncellemesi, graphify, `sprint-02-demo` etiketi.
