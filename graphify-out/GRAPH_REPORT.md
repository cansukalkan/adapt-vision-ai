# Graph Report - ADAPT-Vision AI  (2026-11-15)

## Corpus Check
- 119 files · ~189,786 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 9 file(s) not represented in the graph (top: .css 3, (none) 2, .example 1)

## Summary
- 1109 nodes · 2423 edges · 74 communities (56 shown, 18 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 167 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `387f87fd`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- commands.py
- OfficeWorld
- db
- routes_office.py
- repositories.py
- api.py
- package.json
- analyzer.py
- layout.py
- ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi
- test_api.py
- cpu_pilot.py
- models.py
- Product Backlog
- session_scope
- json
- compilerOptions
- agents/main.ts
- Director
- sqlalchemy
- README.md
- ADAPT-Vision AI
- test_agent_tools.py
- ADAPT-Vision AI v3 — Tasarım (sıfırdan yeniden yazım)
- 28. 3D ajan ofisi gereksinimleri
- Veri Kartı — MVTec AD
- inspection/main.ts
- 30. PostgreSQL, Supabase ve Docker gereksinimleri
- Job
- DEC-001 — Projeyi needs.md v3.0'a göre sıfırdan yazma
- types.ts
- test_pipeline.py
- 24. Kabul ölçütleri ve teslim paketi
- 27. Yerel çalışma ve 60 dakikalık oturum sözleşmesi
- bank.py
- Sürüm Notu — Sprint 1 (`sprint-01-demo`)
- Encoder
- 11. D-BADE algoritması
- 12. Deney, baseline ve ablation protokolü
- 29. Sprint sonunda demo ürün sözleşmesi
- Dosya haritası
- Definition of Done (Tamamlanma Tanımı)
- 16. Veri modelleri ve sözleşmeler
- 4. Kullanıcılar ve uçtan uca senaryolar
- 5. Veri stratejisi ve etiketleme
- 7. CV, DL ve ML bileşenleri
- 8. Sensör füzyonu ve bakım karar desteği
- 9. Sistem mimarisi
- 10. Ajanlar ve dinamik orkestrasyon
- 19. Teknoloji kararları ve repo yapısı
- ASSETS.md
- adapt-vision
- Ajanlar Bölümü ve Gerçek Ajan Zinciri — Tasarım
- Kabul kanıtları
- DEC-002-agents-section-departments.md
- synthetic.ts
- LiveFeed
- pathlib
- Sprint 1 Demo Senaryosu (yaklaşık 7 dakika)
- Sprint 2 Demo Senaryosu: Ajanlar Bölümü (yaklaşık 8 dakika)
- DEC-002 — Ayrı "Ajanlar" bölümü, departmanlı 3D ofis ve gerçek ajan zincirinin öne çekilmesi
- _Stop

## God Nodes (most connected - your core abstractions)
1. `session_scope()` - 50 edges
2. `Job` - 32 edges
3. `ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi` - 32 edges
4. `Settings` - 31 edges
5. `OfficeWorld` - 26 edges
6. `AppError` - 23 edges
7. `CasePipeline` - 22 edges
8. `create_app()` - 20 edges
9. `build_case_router()` - 20 edges
10. `Avatar` - 18 edges

## Surprising Connections (you probably didn't know these)
- `Task 8: Frontend — Ajanlar sayfası` --references--> `Director`  [INFERRED]
  docs/superpowers/plans/2026-11-15-sprint-02-agents-and-vision.md → frontend/src/agents/director.ts
- `Task 1: Şema 0002 ve yerleşim yapılandırması` --references--> `load_layout()`  [INFERRED]
  docs/superpowers/plans/2026-11-15-sprint-02-agents-and-vision.md → src/adapt_vision/office/layout.py
- `27.3. Kalıcı iş ve checkpoint` --references--> `last_event_seq()`  [INFERRED]
  needs.md → src/adapt_vision/storage/events.py
- `Kabul ölçütleri` --references--> `test_forced_demo_images_never_reach_final_test()`  [INFERRED]
  releases/sprint-01/acceptance.md → tests/unit/test_fixtures_split.py
- `Dosya haritası` --references--> `ToolResult`  [INFERRED]
  docs/superpowers/plans/2026-11-15-sprint-02-agents-and-vision.md → src/adapt_vision/agents/tools.py

## Import Cycles
- None detected.

## Communities (74 total, 18 thin omitted)

### Community 0 - "commands.py"
Cohesion: 0.05
Nodes (53): Dosya haritası, Task 10: Sprint 1 kabulü ve teslim, Task 1: Proje iskeleti ve ayarlar, Task 3: MVTec tarayıcı ve kapsam matrisi, Task 4: Demo fixture ve split taslağı, Task 5: PostgreSQL, Compose ve ilk migration, Task 7: FastAPI ve CLI, Task 8: 3D ofis arayüzü (+45 more)

### Community 1 - "OfficeWorld"
Cohesion: 0.05
Nodes (28): Action, Avatar, AvatarInfo, folderMaterial, limb(), pantsMaterial, sharedGeometry, skinMaterial (+20 more)

### Community 2 - "db"
Cohesion: 0.08
Nodes (25): name, deploy, environment, healthcheck, image, ports, restart, volumes (+17 more)

### Community 3 - "routes_office.py"
Cohesion: 0.08
Nodes (24): AnalysisOut, AssetOut, CaseCreate, CaseOut, EventOut, EventPage, OfficeState, QueueStatus (+16 more)

### Community 4 - "repositories.py"
Cohesion: 0.05
Nodes (45): Task 6: Depolar — seed, vaka ve olay, AppError, ErrorCode, not_found(), Worker, _db_error(), _validation_error(), safe_file() (+37 more)

### Community 5 - "api.py"
Cohesion: 0.07
Nodes (21): get_settings(), Health, create_app(), _app_error(), health(), data_coverage(), data_fixtures(), data_manifest() (+13 more)

### Community 6 - "package.json"
Cohesion: 0.11
Nodes (22): dependencies, three@0.170.0, description, devDependencies, @types/node@22.10.2, @types/three@0.170.0, typescript@5.6.3, vite@6.0.7 (+14 more)

### Community 7 - "analyzer.py"
Cohesion: 0.13
Nodes (13): AnalyzerPaths, Letterbox, letterbox(), colorize(), render(), to_original_coordinates(), _normals(), test_an_image_with_a_foreign_blob_scores_higher_than_a_normal_one() (+5 more)

### Community 8 - "layout.py"
Cohesion: 0.14
Nodes (16): Agent, AgentState, Department, derive_agent_states(), _EventLike, Floor, Layout, load_layout() (+8 more)

### Community 9 - "ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi"
Cohesion: 0.11
Nodes (19): 13. Metrikler ve istatistiksel analiz, 14. Fonksiyonel gereksinimler, 15. Fonksiyonel olmayan gereksinimler, 17. Arayüzler ve araç sözleşmeleri, 18. Kullanıcı arayüzü, 1. Amaç ve problem tanımı, 20. Güvenlik ve kontrollü otomasyon, 21. Test ve doğrulama planı (+11 more)

### Community 10 - "test_api.py"
Cohesion: 0.15
Nodes (11): client(), _first_asset(), test_analyze_does_not_queue_twice_while_a_job_is_pending(), test_create_list_and_get_case(), test_event_cursor_returns_only_newer_events(), test_events_can_be_filtered_by_trace(), test_idempotent_retry_returns_200_and_conflict_returns_409(), test_image_path_outside_allowed_roots_is_refused() (+3 more)

### Community 11 - "cpu_pilot.py"
Cohesion: 0.15
Nodes (3): main(), _percentile(), _summary()

### Community 12 - "models.py"
Cohesion: 0.11
Nodes (9): save_prediction(), default_worker_id(), AgentResult, Asset, Base, _created(), Prediction, Worker (+1 more)

### Community 13 - "Product Backlog"
Cohesion: 0.13
Nodes (13): Product Backlog, Sonraya kalanlar (COULD), Sprint 1 — Ofis ve vaka kayıt ürün iskeleti ✅, Sprint 2 — Ajanlar bölümü + gerçek ajan zinciri + CPU görsel muayene (DEC-002), Sprint 3 — Veri sağlığı ve deney masası, Sprint 4 — Ajanlarda koşullu yönlendirme ve insan kararı (gerçek zincir S2'de kuruldu), Sprint 5 — D-BADE araştırma konsolu, Sprint 6 — Bütünleşik ürün (+5 more)

### Community 14 - "session_scope"
Cohesion: 0.16
Nodes (20): session_scope(), _new_case(), seeded(), test_a_worker_restart_requeues_its_own_running_jobs_immediately(), test_creating_a_case_queues_its_pipeline_in_the_same_transaction(), test_expired_lease_is_reconciled_back_to_the_queue(), test_job_failing_too_often_is_marked_failed(), test_lease_time_is_relative_to_database_clock() (+12 more)

### Community 15 - "json"
Cohesion: 0.18
Nodes (14): Task 2: Ham veri manifesti, build_manifest(), _iter_files(), verify_manifest(), VerifyReport, write_manifest(), sha256_file(), write_json_atomic() (+6 more)

### Community 16 - "compilerOptions"
Cohesion: 0.14
Nodes (13): compilerOptions, isolatedModules, lib, module, moduleResolution, noFallthroughCasesInSwitch, noUnusedLocals, noUnusedParameters (+5 more)

### Community 17 - "agents/main.ts"
Cohesion: 0.20
Nodes (26): applySnapshot(), director, enterLive(), enterReplay(), enterSynthetic(), feed, loadReplayOptions(), onLiveEvents() (+18 more)

### Community 18 - "Director"
Cohesion: 0.11
Nodes (13): Command, DEFAULT_DIRECTOR_OPTIONS, Director, DirectorOptions, ev(), handoff(), applyEvents(), emptyEventState() (+5 more)

### Community 19 - "sqlalchemy"
Cohesion: 0.07
Nodes (25): Aksiyonlar (Sprint 2), İyi gidenler, Sprint 1 Retrospektif, Zorlananlar, run_migrations_offline(), run_migrations_online(), _url(), upgrade() (+17 more)

### Community 21 - "ADAPT-Vision AI"
Cohesion: 0.20
Nodes (10): ADAPT-Vision AI, Bu proje ne yapıyor? (kısaca), Her gün kullanım, Kurulum (ilk sefer), Proje yapısı, Sprint takvimi, Sözlük, Testler (+2 more)

### Community 22 - "test_agent_tools.py"
Cohesion: 0.14
Nodes (14): _AssetLike, check_asset(), quality_flags(), validate_result(), _analysis(), _asset(), test_blurred_image_is_flagged_but_not_blocked(), test_changed_file_is_an_artifact_mismatch() (+6 more)

### Community 23 - "ADAPT-Vision AI v3 — Tasarım (sıfırdan yeniden yazım)"
Cohesion: 0.22
Nodes (9): 1. Kısaca ne yapıyoruz?, 2. Temel kararlar, 3. Veri seti, 4. Mimari (S1'de kurulan parçalar koyu), 5. Sprint takvimi, 6. Sprint 1 kapsamı, 7. Hata davranışı, 8. Anlaşılırlık ilkesi (+1 more)

### Community 24 - "28. 3D ajan ofisi gereksinimleri"
Cohesion: 0.25
Nodes (8): 28.1. Amaç, sahne ve kapsam, 28.2. Durum ve animasyon eşlemesi, 28.3. Olay akışı ve state modeli, 28. 3D ajan ofisi gereksinimleri, 28.4. Canlı, kayıt ve demo ayrımı, 28.5. Etkileşim ve erişilebilirlik, 28.6. Intel grafik için düşük yük profili, 28.7. Varlıklar, testler ve teslim

### Community 25 - "Veri Kartı — MVTec AD"
Cohesion: 0.06
Nodes (31): Kaynak ve lisans, Koruma kuralları, Kısaca, Projede nerede?, Sınırlılıklar, Veri Kartı — MVTec AD, Veriyi doğrulama, Ayrıntı (+23 more)

### Community 26 - "inspection/main.ts"
Cohesion: 0.20
Nodes (19): activeRow(), assets, cases, FLAG_TEXT, onEvents(), qualitySection(), refreshCases(), renderAssets() (+11 more)

### Community 27 - "30. PostgreSQL, Supabase ve Docker gereksinimleri"
Cohesion: 0.29
Nodes (7): 30.1. Teknoloji yerleşimi ve seçim, 30.2. PostgreSQL kayıt ve transaction kuralları, 30.3. Docker Compose teslimi ve kalıcı veriler, 30.4. Supabase açılırsa güvenlik ve sınırlar, 30.5. Migration, yedek ve geri dönüş, 30.6. Altyapı kabulünün sınırı, 30. PostgreSQL, Supabase ve Docker gereksinimleri

### Community 28 - "Job"
Cohesion: 0.22
Nodes (5): CasePipeline, to_review(), progress(), ToolResult, Job

### Community 29 - "DEC-001 — Projeyi needs.md v3.0'a göre sıfırdan yazma"
Cohesion: 0.33
Nodes (5): Bağlam, DEC-001 — Projeyi needs.md v3.0'a göre sıfırdan yazma, Gerekçe, Karar, Sonuçlar

### Community 30 - "types.ts"
Cohesion: 0.18
Nodes (14): api, ApiError, request(), renderWorkerBanner(), watchOfficeState(), AgentState, Analysis, Asset (+6 more)

### Community 31 - "test_pipeline.py"
Cohesion: 0.19
Nodes (13): Case, test_case_detail_shows_analysis_quality_and_agent_trail(), _claim(), FakeVision, _live_events(), setup(), test_a_broken_file_stops_the_chain_and_fails_the_case(), test_an_interrupted_job_does_not_repeat_completed_steps() (+5 more)

### Community 32 - "24. Kabul ölçütleri ve teslim paketi"
Cohesion: 0.33
Nodes (6): 24.1. Mühendislik kabulü, 24.2. Bilimsel kabul, 24.3. Koşullu kabul, 24.4. Yerel çalışma ve 3D ofis kabulü, 24.5. Teslim paketi, 24. Kabul ölçütleri ve teslim paketi

### Community 33 - "27. Yerel çalışma ve 60 dakikalık oturum sözleşmesi"
Cohesion: 0.33
Nodes (6): 27.1. Donanıma göre çalışma profili, 27.2. İlk ölçüm ve küçültme kuralları, 27.3. Kalıcı iş ve checkpoint, 27.4. Örnek bir saatlik oturum, 27.5. Bilimsel kapsamın korunması, 27. Yerel çalışma ve 60 dakikalık oturum sözleşmesi

### Community 34 - "bank.py"
Cohesion: 0.26
Nodes (7): Bank, _bank_key(), BankConfig, build_bank(), cached_features(), _save_npy_atomic(), select_images()

### Community 35 - "Sürüm Notu — Sprint 1 (`sprint-01-demo`)"
Cohesion: 0.33
Nodes (6): Bilinen eksikler, Bu sürümde neler var?, Nasıl çalıştırılır?, Sürüm kimlikleri, Sürüm Notu — Sprint 1 (`sprint-01-demo`), Yenilikler

### Community 36 - "Encoder"
Cohesion: 0.22
Nodes (4): Analyzer, Encoder, encoder(), test_analyzer_uses_only_train_images_and_excludes_demo_sources()

### Community 37 - "11. D-BADE algoritması"
Cohesion: 0.40
Nodes (5): 11.1. Durum ve eylem uzayı, 11.2. Amaç ve bütçe, 11.3. Çalıştırılabilir ilk seçim politikası, 11.4. Kabul ve durma, 11. D-BADE algoritması

### Community 38 - "12. Deney, baseline ve ablation protokolü"
Cohesion: 0.40
Nodes (5): 12.1. İki ekseni ayrı sınama, 12.2. Yerel asgari deney matrisi, 12.3. Ablation, 12.4. Dondurma ve final değerlendirme, 12. Deney, baseline ve ablation protokolü

### Community 39 - "29. Sprint sonunda demo ürün sözleşmesi"
Cohesion: 0.40
Nodes (5): 29.1. Sprintin tamamlanma tanımı, 29.2. Sprint bazında somut gösterim ve kabul, 29.3. Sprint içi ritim ve kapsam koruması, 29.4. Demo ile bilimsel sonuçların ayrılması, 29. Sprint sonunda demo ürün sözleşmesi

### Community 40 - "Dosya haritası"
Cohesion: 0.17
Nodes (12): Dosya haritası, Global Constraints, Sprint 2 — Ajanlar Bölümü, Gerçek Ajan Zinciri ve CPU Görsel Muayene: Uygulama Planı, Task 1: Şema 0002 ve yerleşim yapılandırması, Task 2: İş kuyruğu, Task 3: Veri Uzmanı ve Denetçi araçları, Task 4: Görsel model, Task 5: Ajan zinciri ve worker (+4 more)

### Community 41 - "Definition of Done (Tamamlanma Tanımı)"
Cohesion: 0.50
Nodes (3): Definition of Done (Tamamlanma Tanımı), Her iş (backlog maddesi), Her sprint (needs §29.1)

### Community 42 - "16. Veri modelleri ve sözleşmeler"
Cohesion: 0.50
Nodes (4): 16.1. Temel varlıklar, 16.2. İlişki diyagramı, 16.3. Örnek kayıtlar, 16. Veri modelleri ve sözleşmeler

### Community 43 - "4. Kullanıcılar ve uçtan uca senaryolar"
Cohesion: 0.50
Nodes (4): 4.1. Standart muayene, 4.2. Aydınlatma kayması ve adaptasyon, 4.3. Eksik veya çelişkili kanıt, 4. Kullanıcılar ve uçtan uca senaryolar

### Community 44 - "5. Veri stratejisi ve etiketleme"
Cohesion: 0.50
Nodes (4): 5.1. Kaynak seçimi, 5.2. Etiket sözleşmesi, 5.3. Split ve sızıntı önleme, 5. Veri stratejisi ve etiketleme

### Community 45 - "7. CV, DL ve ML bileşenleri"
Cohesion: 0.50
Nodes (4): 7.1. Yerel model ailesi ve görev ayrımı, 7.2. Ön işleme ve çıktılar, 7.3. Hata analizi, 7. CV, DL ve ML bileşenleri

### Community 46 - "8. Sensör füzyonu ve bakım karar desteği"
Cohesion: 0.50
Nodes (4): 8.1. Füzyon için açılma kapısı, 8.2. Risk modeli açılacaksa, 8.3. Kanıt destekli rapor, 8. Sensör füzyonu ve bakım karar desteği

### Community 47 - "9. Sistem mimarisi"
Cohesion: 0.50
Nodes (4): 9.1. Mantıksal mimari, 9.2. Fiziksel yerleşim, 9.3. Deney yaşam döngüsü, 9. Sistem mimarisi

### Community 48 - "10. Ajanlar ve dinamik orkestrasyon"
Cohesion: 0.67
Nodes (3): 10.1. Dinamik davranışın somut tanımı, 10.2. Mesaj sözleşmesi, 10. Ajanlar ve dinamik orkestrasyon

### Community 49 - "19. Teknoloji kararları ve repo yapısı"
Cohesion: 0.67
Nodes (3): 19.1. Yerel asgari teknoloji seti, 19.2. Önerilen depo, 19. Teknoloji kararları ve repo yapısı

### Community 56 - "Ajanlar Bölümü ve Gerçek Ajan Zinciri — Tasarım"
Cohesion: 0.20
Nodes (10): 1. Amaç, 2. Bölümler, 3. Departmanlar ve ajanlar, 4. Gerçek ajan zinciri (bir vaka için), 5. Görsel model (CPU), 6. Anlık akış, 7. Animasyon kuralları, 8. Modlar (+2 more)

### Community 57 - "Kabul kanıtları"
Cohesion: 0.22
Nodes (9): Ekran görüntüleri, Gerçek ajan zinciri (uçtan uca), Görsel modelin konum doğruluğu (gözle, demo görüntülerinde), Kabul kanıtları, Kalanlar (Sprint 2 çıkış kapısı için), Sprint 2 Ara Teslimi: Ajanlar Bölümü, Gerçek Ajan Zinciri, CPU Görsel Muayene, Teknik notlar, Testler (+1 more)

### Community 58 - "DEC-002-agents-section-departments.md"
Cohesion: 0.32
Nodes (3): Sprint 2 Planning: Ajanlar Bölümü + Gerçek Ajan Zinciri + CPU Görsel Muayene, Sprint backlog, Sprint hedefi

### Community 59 - "synthetic.ts"
Cohesion: 0.32
Nodes (5): buildSyntheticScenario(), SCRIPT, Step, SYNTHETIC_TRACE, layout

### Community 62 - "Sprint 1 Demo Senaryosu (yaklaşık 7 dakika)"
Cohesion: 0.40
Nodes (5): Adımlar, Bilinen sınırlar, Demo sonrası temizlik, Sprint 1 Demo Senaryosu (yaklaşık 7 dakika), Ön koşul (demodan önce, bir kez)

### Community 63 - "Sprint 2 Demo Senaryosu: Ajanlar Bölümü (yaklaşık 8 dakika)"
Cohesion: 0.40
Nodes (4): Adımlar, Bilinen sınırlar, Sprint 2 Demo Senaryosu: Ajanlar Bölümü (yaklaşık 8 dakika), Ön koşul

### Community 64 - "DEC-002 — Ayrı "Ajanlar" bölümü, departmanlı 3D ofis ve gerçek ajan zincirinin öne çekilmesi"
Cohesion: 0.40
Nodes (5): DEC-002 — Ayrı "Ajanlar" bölümü, departmanlı 3D ofis ve gerçek ajan zincirinin öne çekilmesi, Karar, Korunan ilkeler, Sprint planına etkisi, Ürün sahibinin isteği

## Knowledge Gaps
- **1 isolated node(s):** `adapt-vision`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 451 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **18 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Dosya haritası` connect `Dosya haritası` to `Job`?**
  _High betweenness centrality (0.329) - this node is a cross-community bridge._
- **Are the 19 inferred relationships involving `Job` (e.g. with `CasePipeline` and `build_office_router()`) actually correct?**
  _`Job` has 19 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adapt-vision` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `commands.py` be split into smaller, more focused modules?**
  _Cohesion score 0.050793650793650794 - nodes in this community are weakly interconnected._
- **Why does `Director` connect `Director` to `Dosya haritası`, `agents/main.ts`?**
  _High betweenness centrality (0.309) - this node is a cross-community bridge._
- **Are the 19 inferred relationships involving `Settings` (e.g. with `Dosya haritası` and `Task 1: Proje iskeleti ve ayarlar`) actually correct?**
  _`Settings` has 19 INFERRED edges - model-reasoned connections that need verification._
- **Should `OfficeWorld` be split into smaller, more focused modules?**
  _Cohesion score 0.05150905432595573 - nodes in this community are weakly interconnected._