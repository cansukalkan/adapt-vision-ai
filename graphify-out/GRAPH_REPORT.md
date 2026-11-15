# Graph Report - ADAPT-Vision AI  (2026-11-15)

## Corpus Check
- 191 files · ~299,777 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 14 file(s) not represented in the graph (top: (none) 4, .css 4, .log 2)

## Summary
- 1780 nodes · 4270 edges · 136 communities (107 shown, 29 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 277 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `c5d32900`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- health.py
- OfficeWorld
- db
- routes_cases.py
- build_case_router
- cli.py
- package.json
- analyzer.py
- config.py
- ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi
- test_api.py
- cpu_pilot.py
- worker.py
- ADAPT-Vision AI v3 — Tasarım (sıfırdan yeniden yazım)
- session_scope
- json
- compilerOptions
- agents/main.ts
- Director
- sqlalchemy
- analyzer.py
- ADAPT-Vision AI
- test_agent_tools.py
- AppError
- 28. 3D ajan ofisi gereksinimleri
- Veri Kartı — MVTec AD
- inspection/main.ts
- 30. PostgreSQL, Supabase ve Docker gereksinimleri
- pytest
- DEC-001 — Projeyi needs.md v3.0'a göre sıfırdan yazma
- types.ts
- test_pipeline.py
- 24. Kabul ölçütleri ve teslim paketi
- 27. Yerel çalışma ve 60 dakikalık oturum sözleşmesi
- create_app
- Sürüm Notu — Sprint 1 (`sprint-01-demo`)
- dev_eval.py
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
- experiments/main.ts
- LiveFeed
- Settings
- Sprint 2 Demo Senaryosu: Ajanlar Bölümü (yaklaşık 8 dakika)
- DEC-002 — Ayrı "Ajanlar" bölümü, departmanlı 3D ofis ve gerçek ajan zincirinin öne çekilmesi
- campaign.py
- campaigns_repo.py
- world.ts
- commands.py
- SplitGuard
- test_vision.py
- Sprint 1 Kabul Kaydı
- fault_injection.py
- api
- CasePipeline
- test_health.py
- load_layout
- test_classic_and_dev_eval.py
- repositories.py
- worker
- synthetic.ts
- TZ
- x-app
- Geliştirme Ölçümleri: Sprint 2 (dev_search)
- Sprint 2 Kabul Kaydı
- Sürüm Notu: Sprint 2 (`sprint-02-demo`)
- services
- context
- resources
- healthcheck
- migrate
- DEC-003: Ana kategori seçimi ve split kilidi
- models.py
- Session
- .run
- Sprint 2 Retrospektif
- numpy
- routes_office.py
- Sprint 2 Review
- report.py
- latest_health
- Tasarım özeti
- 2. Kampanya pilotu (capsule, 3 seçici × 3 koşul, seed 0)
- Kampanya ayrıntıları
- Sürüm Notu — Sprint 1 (`sprint-01-demo`)
- Sprint 3 Kabul Kaydı
- session_60min_test.sh
- Product Backlog
- Sürüm Notu: Sprint 3 (`sprint-03-demo`)
- DEC-004-action-catalog-and-guardrails.md
- DEC-004: Eylem kataloğu v1, koşullar, kabul kapısı ve bütçe (pilot sürüm)
- Sprint 1 Planning — Ofis ve Vaka Kayıt Ürün İskeleti
- quality_signal
- test_sessions.py
- CPU Kaynak Pilotu — Sprint 1
- uuid
- Sprint 3 Review
- Sprint 3 Retrospektif
- _Stop

## God Nodes (most connected - your core abstractions)
1. `session_scope()` - 85 edges
2. `AppError` - 55 edges
3. `ErrorCode` - 39 edges
4. `Job` - 35 edges
5. `Settings` - 35 edges
6. `ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi` - 32 edges
7. `SplitGuard` - 30 edges
8. `byId()` - 28 edges
9. `OfficeWorld` - 26 edges
10. `load_locked_split()` - 26 edges

## Surprising Connections (you probably didn't know these)
- `Gerçek 60 dakikalık oturum testi` --references--> `test_gate_deferred_campaign_is_not_reclaimed_in_the_same_session_and_resumes_in_the_next()`  [INFERRED]
  releases/sprint-03/acceptance.md → tests/integration/test_campaign_pipeline.py
- `Task 8: Frontend — Ajanlar sayfası` --references--> `Director`  [INFERRED]
  docs/superpowers/plans/2026-11-15-sprint-02-agents-and-vision.md → frontend/src/agents/director.ts
- `Kabul ölçütleri` --references--> `test_forced_demo_images_never_reach_final_test()`  [INFERRED]
  releases/sprint-01/acceptance.md → tests/unit/test_fixtures_split.py
- `Dosya haritası` --references--> `ToolResult`  [INFERRED]
  docs/superpowers/plans/2026-11-15-sprint-02-agents-and-vision.md → src/adapt_vision/agents/tools.py
- `Dosya haritası` --references--> `AppError`  [INFERRED]
  docs/superpowers/plans/2026-11-15-sprint-01-office-and-cases.md → src/adapt_vision/domain/errors.py

## Import Cycles
- None detected.

## Communities (136 total, 29 thin omitted)

### Community 0 - "health.py"
Cohesion: 0.19
Nodes (7): measure_quality(), _issue(), run_health(), benign_copy(), calibrate_threshold(), pairwise(), thumbnail_vector()

### Community 1 - "OfficeWorld"
Cohesion: 0.10
Nodes (3): Avatar, limb(), OfficeWorld

### Community 2 - "db"
Cohesion: 0.20
Nodes (10): environment, image, ports, restart, volumes, PGTZ, POSTGRES_DB, POSTGRES_PASSWORD (+2 more)

### Community 3 - "routes_cases.py"
Cohesion: 0.17
Nodes (13): AnalysisOut, AssetOut, CaseCreate, CaseOut, EventOut, StrictModel, TrailStep, WorkerStatus (+5 more)

### Community 4 - "build_case_router"
Cohesion: 0.23
Nodes (11): research_file(), safe_file(), build_case_router(), analyze_case(), asset_image(), asset_mask(), create_case(), get_case() (+3 more)

### Community 5 - "cli.py"
Cohesion: 0.06
Nodes (49): get_settings(), backup_create(), backup_verify(), data_coverage(), data_export_final(), data_fault_injection(), data_fixtures(), data_health() (+41 more)

### Community 6 - "package.json"
Cohesion: 0.11
Nodes (22): dependencies, three@0.170.0, description, devDependencies, @types/node@22.10.2, @types/three@0.170.0, typescript@5.6.3, vite@6.0.7 (+14 more)

### Community 7 - "analyzer.py"
Cohesion: 0.13
Nodes (7): ClassicEncoder, Letterbox, letterbox(), colorize(), render(), to_original_coordinates(), test_letterbox_maps_heatmap_back_to_original_size()

### Community 8 - "config.py"
Cohesion: 0.17
Nodes (8): Agent, AgentState, Department, _EventLike, Floor, Point, Size, Station

### Community 9 - "ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi"
Cohesion: 0.11
Nodes (19): 13. Metrikler ve istatistiksel analiz, 14. Fonksiyonel gereksinimler, 15. Fonksiyonel olmayan gereksinimler, 17. Arayüzler ve araç sözleşmeleri, 18. Kullanıcı arayüzü, 1. Amaç ve problem tanımı, 20. Güvenlik ve kontrollü otomasyon, 21. Test ve doğrulama planı (+11 more)

### Community 10 - "test_api.py"
Cohesion: 0.14
Nodes (15): _first_asset(), _first_in(), _raw_asset(), test_analyze_does_not_queue_twice_while_a_job_is_pending(), test_busy_worker_with_a_live_lease_counts_as_online(), test_create_list_and_get_case(), test_development_images_from_raw_data_are_served(), test_event_cursor_returns_only_newer_events() (+7 more)

### Community 11 - "cpu_pilot.py"
Cohesion: 0.18
Nodes (3): main(), _percentile(), _summary()

### Community 13 - "ADAPT-Vision AI v3 — Tasarım (sıfırdan yeniden yazım)"
Cohesion: 0.22
Nodes (9): 1. Kısaca ne yapıyoruz?, 2. Temel kararlar, 3. Veri seti, 4. Mimari (S1'de kurulan parçalar koyu), 5. Sprint takvimi, 6. Sprint 1 kapsamı, 7. Hata davranışı, 8. Anlaşılırlık ilkesi (+1 more)

### Community 14 - "session_scope"
Cohesion: 0.15
Nodes (19): session_scope(), _new_case(), seeded(), test_a_worker_restart_requeues_its_own_running_jobs_immediately(), test_claim_can_be_restricted_to_job_kinds(), test_creating_a_case_queues_its_pipeline_in_the_same_transaction(), test_expired_lease_is_reconciled_back_to_the_queue(), test_job_failing_too_often_is_marked_failed() (+11 more)

### Community 15 - "json"
Cohesion: 0.05
Nodes (45): Task 2: Ham veri manifesti, fmt(), main(), export_final_test(), _mask_for(), build_manifest(), _iter_files(), verify_manifest() (+37 more)

### Community 16 - "compilerOptions"
Cohesion: 0.14
Nodes (13): compilerOptions, isolatedModules, lib, module, moduleResolution, noFallthroughCasesInSwitch, noUnusedLocals, noUnusedParameters (+5 more)

### Community 17 - "agents/main.ts"
Cohesion: 0.21
Nodes (23): applySnapshot(), director, enterLive(), enterReplay(), enterSynthetic(), feed, loadReplayOptions(), onLiveEvents() (+15 more)

### Community 18 - "Director"
Cohesion: 0.11
Nodes (13): Command, DEFAULT_DIRECTOR_OPTIONS, Director, DirectorOptions, ev(), handoff(), applyEvents(), emptyEventState() (+5 more)

### Community 19 - "sqlalchemy"
Cohesion: 0.16
Nodes (7): run_migrations_offline(), run_migrations_online(), _url(), upgrade(), upgrade(), upgrade(), upgrade()

### Community 20 - "analyzer.py"
Cohesion: 0.15
Nodes (6): AnalyzerPaths, Encoder, encoder_version(), _weights_model(), encoder(), test_analyzer_refuses_an_unlocked_split()

### Community 21 - "ADAPT-Vision AI"
Cohesion: 0.17
Nodes (12): ADAPT-Vision AI, Bu proje ne yapıyor? (kısaca), Deney ve bakım komutları (Sprint 3), En kolay yol: tek komutla Docker demosu, Her gün kullanım, Kurulum (ilk sefer, geliştirme için), Proje yapısı, Sprint takvimi (+4 more)

### Community 22 - "test_agent_tools.py"
Cohesion: 0.15
Nodes (13): _AssetLike, check_asset(), validate_result(), _analysis(), _asset(), test_blurred_image_is_flagged_but_not_blocked(), test_changed_file_is_an_artifact_mismatch(), test_corrupt_file_blocks_the_chain() (+5 more)

### Community 23 - "AppError"
Cohesion: 0.08
Nodes (14): AppError, ErrorCode, not_found(), get_session(), build_experiment_router(), campaign_detail(), data_health(), experiment_catalog() (+6 more)

### Community 24 - "28. 3D ajan ofisi gereksinimleri"
Cohesion: 0.25
Nodes (8): 28.1. Amaç, sahne ve kapsam, 28.2. Durum ve animasyon eşlemesi, 28.3. Olay akışı ve state modeli, 28. 3D ajan ofisi gereksinimleri, 28.4. Canlı, kayıt ve demo ayrımı, 28.5. Etkileşim ve erişilebilirlik, 28.6. Intel grafik için düşük yük profili, 28.7. Varlıklar, testler ve teslim

### Community 25 - "Veri Kartı — MVTec AD"
Cohesion: 0.15
Nodes (11): Kaynak ve lisans, Koruma kuralları, Kısaca, Projede nerede?, Sınırlılıklar, Veri Kartı — MVTec AD, Veriyi doğrulama, Ayrıntı (+3 more)

### Community 26 - "inspection/main.ts"
Cohesion: 0.21
Nodes (19): assets, cases, FLAG_TEXT, num(), onEvents(), qualitySection(), qualitySummary(), refreshCases() (+11 more)

### Community 27 - "30. PostgreSQL, Supabase ve Docker gereksinimleri"
Cohesion: 0.29
Nodes (7): 30.1. Teknoloji yerleşimi ve seçim, 30.2. PostgreSQL kayıt ve transaction kuralları, 30.3. Docker Compose teslimi ve kalıcı veriler, 30.4. Supabase açılırsa güvenlik ve sınırlar, 30.5. Migration, yedek ve geri dönüş, 30.6. Altyapı kabulünün sınırı, 30. PostgreSQL, Supabase ve Docker gereksinimleri

### Community 28 - "pytest"
Cohesion: 0.05
Nodes (34): Aksiyonlar (Sprint 2), İyi gidenler, Sprint 1 Retrospektif, Zorlananlar, bootstrap_auroc_ci(), image_metrics(), pixel_auroc(), alembic_config() (+26 more)

### Community 29 - "DEC-001 — Projeyi needs.md v3.0'a göre sıfırdan yazma"
Cohesion: 0.33
Nodes (5): Bağlam, DEC-001 — Projeyi needs.md v3.0'a göre sıfırdan yazma, Gerekçe, Karar, Sonuçlar

### Community 30 - "types.ts"
Cohesion: 0.14
Nodes (19): api, ApiError, request(), ACTIVE_STATUSES, AgentState, Analysis, Asset, Campaign (+11 more)

### Community 31 - "test_pipeline.py"
Cohesion: 0.16
Nodes (14): save_prediction(), Prediction, test_case_detail_shows_analysis_quality_and_agent_trail(), _claim(), FakeVision, _live_events(), setup(), test_a_broken_file_stops_the_chain_and_fails_the_case() (+6 more)

### Community 32 - "24. Kabul ölçütleri ve teslim paketi"
Cohesion: 0.33
Nodes (6): 24.1. Mühendislik kabulü, 24.2. Bilimsel kabul, 24.3. Koşullu kabul, 24.4. Yerel çalışma ve 3D ofis kabulü, 24.5. Teslim paketi, 24. Kabul ölçütleri ve teslim paketi

### Community 33 - "27. Yerel çalışma ve 60 dakikalık oturum sözleşmesi"
Cohesion: 0.40
Nodes (5): 27.1. Donanıma göre çalışma profili, 27.2. İlk ölçüm ve küçültme kuralları, 27.4. Örnek bir saatlik oturum, 27.5. Bilimsel kapsamın korunması, 27. Yerel çalışma ve 60 dakikalık oturum sözleşmesi

### Community 34 - "create_app"
Cohesion: 0.21
Nodes (8): Health, create_app(), _app_error(), _db_error(), health(), _validation_error(), client(), client()

### Community 35 - "Sürüm Notu — Sprint 1 (`sprint-01-demo`)"
Cohesion: 0.19
Nodes (7): Adımlar, Bilinen sınırlar, Demo sonrası temizlik, Sprint 1 Demo Senaryosu (yaklaşık 7 dakika), Ön koşul (demodan önce, bir kez), Global Constraints, Sprint 1 — Ofis ve Vaka Kayıt Ürün İskeleti: Uygulama Planı

### Community 36 - "dev_eval.py"
Cohesion: 0.19
Nodes (4): evaluate_partition(), _mask(), eval_dev(), Analyzer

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
Cohesion: 0.22
Nodes (9): Dosya haritası, Task 2: İş kuyruğu, Task 3: Veri Uzmanı ve Denetçi araçları, Task 4: Görsel model, Task 5: Ajan zinciri ve worker, Task 6: API, Task 7: Frontend — kabuk ve Muayene sayfası, Task 8: Frontend — Ajanlar sayfası (+1 more)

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
Cohesion: 0.21
Nodes (5): Sprint 2 Planning: Ajanlar Bölümü + Gerçek Ajan Zinciri + CPU Görsel Muayene, Sprint backlog, Sprint hedefi, Global Constraints, Sprint 2 — Ajanlar Bölümü, Gerçek Ajan Zinciri ve CPU Görsel Muayene: Uygulama Planı

### Community 59 - "experiments/main.ts"
Cohesion: 0.11
Nodes (36): bestSoFar(), CurveCandidate, CurvePoint, yDomain(), campaigns, candidateTable(), conditionLabel(), curveChart() (+28 more)

### Community 61 - "Settings"
Cohesion: 0.10
Nodes (16): Dosya haritası, Task 10: Sprint 1 kabulü ve teslim, Task 1: Proje iskeleti ve ayarlar, Task 4: Demo fixture ve split taslağı, Task 5: PostgreSQL, Compose ve ilk migration, Task 7: FastAPI ve CLI, Task 8: 3D ofis arayüzü, Task 9: CPU pilotu (+8 more)

### Community 63 - "Sprint 2 Demo Senaryosu: Ajanlar Bölümü (yaklaşık 8 dakika)"
Cohesion: 0.50
Nodes (4): Adımlar, Bilinen sınırlar, Sprint 2 Demo Senaryosu: Ajanlar Bölümü (yaklaşık 8 dakika), Ön koşul

### Community 64 - "DEC-002 — Ayrı "Ajanlar" bölümü, departmanlı 3D ofis ve gerçek ajan zincirinin öne çekilmesi"
Cohesion: 0.40
Nodes (5): DEC-002 — Ayrı "Ajanlar" bölümü, departmanlı 3D ofis ve gerçek ajan zincirinin öne çekilmesi, Karar, Korunan ilkeler, Sprint planına etkisi, Ürün sahibinin isteği

### Community 65 - "campaign.py"
Cohesion: 0.05
Nodes (43): failure(), plan(), make_campaign_tools(), evaluator_for(), baseline_state(), CampaignState, _cost_family(), estimate_cost() (+35 more)

### Community 70 - "campaigns_repo.py"
Cohesion: 0.22
Nodes (12): CandidateOutcome, campaign_list(), as_outcomes(), campaign_view(), candidates(), list_campaigns(), record_candidate(), _steps() (+4 more)

### Community 74 - "world.ts"
Cohesion: 0.09
Nodes (27): Action, AvatarInfo, folderMaterial, pantsMaterial, sharedGeometry, skinMaterial, dedupe(), facingSign() (+19 more)

### Community 75 - "commands.py"
Cohesion: 0.08
Nodes (39): Task 3: MVTec tarayıcı ve kapsam matrisi, _load_json(), make_coverage(), make_fixtures(), make_manifest(), make_split_draft(), Paths, verify() (+31 more)

### Community 76 - "SplitGuard"
Cohesion: 0.29
Nodes (3): mask_to_image(), SplitGuard, LockedSplit

### Community 78 - "test_vision.py"
Cohesion: 0.24
Nodes (9): _analyzer_fixture(), _normals(), test_an_image_with_a_foreign_blob_scores_higher_than_a_normal_one(), test_analyzer_refuses_a_final_test_image(), test_analyzer_uses_only_train_images_and_excludes_demo_sources(), test_bank_split_keeps_reference_images_out_of_the_bank(), test_encoder_returns_14x14_patches_and_is_deterministic(), test_second_bank_build_uses_cache_without_running_the_network() (+1 more)

### Community 79 - "Sprint 1 Kabul Kaydı"
Cohesion: 0.12
Nodes (14): Gösterilen demo, Sonraki sprinte taşınanlar, Sprint 1 Review, Tamamlananlar, Bilinen sınırlar, Kurallar, Sayılar (15 kategori, toplam 5.354 görüntü), Split Taslağı (v0) — Görüntüler hangi işe ayrıldı? (+6 more)

### Community 80 - "fault_injection.py"
Cohesion: 0.29
Nodes (5): quality_flags(), build_fixture(), _detected(), score_fixture(), distance()

### Community 81 - "api"
Cohesion: 0.18
Nodes (11): command, depends_on, image, ports, profiles, restart, volumes, migrate (+3 more)

### Community 82 - "CasePipeline"
Cohesion: 0.22
Nodes (5): CasePipeline, to_review(), progress(), ToolResult, Job

### Community 83 - "test_health.py"
Cohesion: 0.31
Nodes (8): _by_type(), _dataset(), test_fault_injection_fixture_is_detected_per_type(), test_health_flags_blur_quarantines_corrupt_files_and_blocks_split_conflicts(), test_health_never_reads_final_test_images(), test_health_reports_reference_quality_from_clean_train_images(), test_near_duplicate_distance_separates_copies_from_different_images(), _texture()

### Community 84 - "load_layout"
Cohesion: 0.29
Nodes (7): Task 1: Şema 0002 ve yerleşim yapılandırması, load_layout(), _event(), test_agents_are_idle_without_events(), test_agents_that_have_no_job_yet_say_when_they_will(), test_latest_live_event_sets_state_and_synthetic_events_are_ignored(), test_layout_has_five_departments_and_nine_agents()

### Community 85 - "test_classic_and_dev_eval.py"
Cohesion: 0.33
Nodes (5): _dataset(), test_classic_encoder_produces_one_feature_vector_per_cell_deterministically(), test_dev_evaluation_refuses_other_partitions(), test_dev_evaluation_reports_image_and_pixel_metrics_for_dev_search_only(), _texture()

### Community 86 - "repositories.py"
Cohesion: 0.12
Nodes (20): Task 6: Depolar — seed, vaka ve olay, 27.3. Kalıcı iş ve checkpoint, last_event_seq(), list_events_after(), Asset, Base, Case, Event (+12 more)

### Community 87 - "worker"
Cohesion: 0.25
Nodes (8): worker, command, hostname, image, profiles, restart, stop_grace_period, volumes

### Community 88 - "synthetic.ts"
Cohesion: 0.32
Nodes (5): buildSyntheticScenario(), SCRIPT, Step, SYNTHETIC_TRACE, layout

### Community 89 - "TZ"
Cohesion: 0.43
Nodes (7): environment, ADAPT_API_HOST, ADAPT_DATABASE_URL, TZ, environment, environment, environment

### Community 90 - "x-app"
Cohesion: 0.29
Nodes (7): condition, db, depends_on, x-app, depends_on, image, volumes

### Community 91 - "Geliştirme Ölçümleri: Sprint 2 (dev_search)"
Cohesion: 0.29
Nodes (7): capsule, Geliştirme Ölçümleri: Sprint 2 (dev_search), Kusur türüne göre AUROC (her tür, bölmedeki bütün normallere karşı), Nasıl okunmalı?, tile, zipper, Özet

### Community 92 - "Sprint 2 Kabul Kaydı"
Cohesion: 0.29
Nodes (7): Bilinen eksikler ve sonraki sprinte taşınanlar, Docker demo paketi, Split kilidi ve final test kapısı, Sprint 2 Kabul Kaydı, Testler, Çıkış kapısı (needs §22 S2, §29.2), Ölçümler (dev_search, geliştirme sonucu; final değil)

### Community 93 - "Sürüm Notu: Sprint 2 (`sprint-02-demo`)"
Cohesion: 0.29
Nodes (7): Bilinen eksikler, Bu sürümde neler var?, Ekran görüntüleri, Nasıl çalıştırılır?, Sürüm kimlikleri, Sürüm Notu: Sprint 2 (`sprint-02-demo`), Yenilikler (Sprint 1'e göre)

### Community 95 - "services"
Cohesion: 0.33
Nodes (5): name, name, services, volumes, adapt_pgdata

### Community 96 - "context"
Cohesion: 0.53
Nodes (6): build, context, dockerfile, build, build, build

### Community 97 - "resources"
Cohesion: 0.33
Nodes (6): deploy, deploy, resources, memory, limits, deploy

### Community 98 - "healthcheck"
Cohesion: 0.53
Nodes (6): healthcheck, healthcheck, interval, retries, test, timeout

### Community 99 - "migrate"
Cohesion: 0.33
Nodes (6): command, image, profiles, restart, volumes, migrate

### Community 100 - "DEC-003: Ana kategori seçimi ve split kilidi"
Cohesion: 0.33
Nodes (6): DEC-003: Ana kategori seçimi ve split kilidi, Karar, Sonuç görülmeden mi? (şeffaflık), Sınırlılıklar, Uygulama (veri: `split_draft_v0`, 15 kategori), Ölçütler (sırayla uygulanır)

### Community 102 - "Session"
Cohesion: 0.14
Nodes (10): Worker, active_job_for_case(), claim_next(), finish(), _lease_until(), _owned(), reconcile_expired(), reconcile_orphaned() (+2 more)

### Community 103 - ".run"
Cohesion: 0.22
Nodes (3): CampaignPipeline, heartbeat(), test_campaign_is_refused_without_session_then_runs_and_shows_candidates()

### Community 104 - "Sprint 2 Retrospektif"
Cohesion: 0.40
Nodes (4): Aksiyonlar (Sprint 3), İyi gidenler, Sprint 2 Retrospektif, Zorlananlar

### Community 105 - "numpy"
Cohesion: 0.29
Nodes (8): apply_condition(), brightness_variants(), illum_norm(), _image(), _mean(), test_brightness_variants_are_two_labelled_copies(), test_conditions_are_deterministic_and_change_the_image_as_described(), test_illumination_normalization_brings_a_darkened_image_back_closer()

### Community 106 - "routes_office.py"
Cohesion: 0.15
Nodes (15): EventPage, OfficeState, QueueStatus, build_office_router(), office_events(), office_state(), office_stream(), fetch() (+7 more)

### Community 107 - "Sprint 2 Review"
Cohesion: 0.50
Nodes (4): Sonraki sprinte taşınanlar, Sprint 2 Review, Tamamlananlar, Ürün sahibine gösterilen demo

### Community 113 - "report.py"
Cohesion: 0.25
Nodes (8): _f(), _gain(), pilot_table(), render_markdown(), _signed(), _camp(), test_latest_completed_campaign_per_cell_in_policy_order(), test_markdown_states_the_single_seed_warning_and_gains()

### Community 114 - "latest_health"
Cohesion: 0.26
Nodes (6): latest_health(), save_health_run(), HealthRun, QualityIssue, _report(), test_health_runs_are_stored_and_the_latest_one_is_returned()

### Community 115 - "Tasarım özeti"
Cohesion: 0.18
Nodes (11): A. Veri sağlığı (Data Reliability ajanı), B. Kontrollü bozulmalar ve veri sürümleri, C. Eylem kataloğu ve deney (DEC-004), D. Seçiciler (B ekseni, ilk üçü), E. Kampanya işi ve ajanlar, F. 60 dakikalık oturum (needs §27, FR-22, NFR-13), G. Yedek ve geri yükleme (needs §30.5, FR-31, AC-33), Görevler (+3 more)

### Community 116 - "2. Kampanya pilotu (capsule, 3 seçici × 3 koşul, seed 0)"
Cohesion: 0.20
Nodes (10): 1.1 Gerçek veri (capsule, tile, zipper), 1.2 Yakın tekrar ölçüsü ve güvenilirlik kontrolü, 1.3 Hata enjeksiyonu (kontrollerin yakalama oranı), 1. Veri sağlığı, 2.1 Özet, 2.2 Ne gördük?, 2.3 Maliyet ölçümü hakkında dürüstlük notu, 2.4 Sınırlar (+2 more)

### Community 117 - "Kampanya ayrıntıları"
Cohesion: 0.15
Nodes (13): B0 sabit sıra · blur_s1 (`camp_5c5a584180`), B0 sabit sıra · clean (`camp_a434b9f458`), B0 sabit sıra · illumination_s1 (`camp_61f09cf558`), B1 rastgele · blur_s1 (`camp_78e90e3cdd`), B1 rastgele · clean (`camp_79d2eb378b`), B1 rastgele · illumination_s1 (`camp_6299d7e82f`), B6 kural · blur_s1 (`camp_62521ed3b6`), B6 kural · clean (`camp_2b5865a439`) (+5 more)

### Community 118 - "Sürüm Notu — Sprint 1 (`sprint-01-demo`)"
Cohesion: 0.33
Nodes (6): Bilinen eksikler, Bu sürümde neler var?, Nasıl çalıştırılır?, Sürüm kimlikleri, Sürüm Notu — Sprint 1 (`sprint-01-demo`), Yenilikler

### Community 119 - "Sprint 3 Kabul Kaydı"
Cohesion: 0.33
Nodes (6): Bilinen sınırlar, Gerçek 60 dakikalık oturum testi, Sprint 3 Kabul Kaydı, Testler, Yedek ve geri yükleme, Çıkış kapısı (needs §22 S3, §29.2)

### Community 120 - "session_60min_test.sh"
Cohesion: 0.47
Nodes (8): campaign_status(), elapsed(), field(), log(), PYTHONIOENCODING, session_60min_test.sh script, shot(), wait_elapsed()

### Community 121 - "Product Backlog"
Cohesion: 0.25
Nodes (8): Product Backlog, Sonraya kalanlar (COULD), Sprint 1 — Ofis ve vaka kayıt ürün iskeleti ✅, Sprint 2 — Ajanlar bölümü + gerçek ajan zinciri + CPU görsel muayene (DEC-002) ✅, Sprint 3 — Veri sağlığı ve deney masası ✅, Sprint 4 — Ajanlarda koşullu yönlendirme ve insan kararı (gerçek zincir S2'de kuruldu), Sprint 5 — D-BADE araştırma konsolu, Sprint 6 — Bütünleşik ürün

### Community 122 - "Sürüm Notu: Sprint 3 (`sprint-03-demo`)"
Cohesion: 0.33
Nodes (6): Bilinen sınırlar, Bu sürümde neler var?, Ekran görüntüleri, Sürüm kimlikleri, Sürüm Notu: Sprint 3 (`sprint-03-demo`), Yenilikler (Sprint 2'ye göre)

### Community 123 - "DEC-004-action-catalog-and-guardrails.md"
Cohesion: 0.50
Nodes (4): Riskler (planlamada), Sprint 3 Planning: Veri Sağlığı ve Deney Masası, Sprint backlog, Sprint hedefi

### Community 124 - "DEC-004: Eylem kataloğu v1, koşullar, kabul kapısı ve bütçe (pilot sürüm)"
Cohesion: 0.29
Nodes (7): Başlangıç yapılandırması (E0 / incumbent), Bütçe ve durma (pilot), DEC-004: Eylem kataloğu v1, koşullar, kabul kapısı ve bütçe (pilot sürüm), Eylem kataloğu v1 (`configs/actions/catalog_v1.json`), Kabul kapısı, Koşullar, Seçiciler (S3)

### Community 125 - "Sprint 1 Planning — Ofis ve Vaka Kayıt Ürün İskeleti"
Cohesion: 0.29
Nodes (5): Riskler, Sprint 1 Planning — Ofis ve Vaka Kayıt Ürün İskeleti, Sprint backlog, Sprint hedefi, Çıkış kapısı (needs §22, §29.2)

### Community 127 - "test_sessions.py"
Cohesion: 0.22
Nodes (6): _age(), test_late_status_read_closes_the_session_at_the_limit_not_at_read_time(), test_no_new_work_after_minute_55(), test_only_one_session_can_be_open(), test_paused_time_does_not_count(), test_session_closes_itself_at_sixty_minutes()

### Community 128 - "CPU Kaynak Pilotu — Sprint 1"
Cohesion: 0.33
Nodes (6): CPU Kaynak Pilotu — Sprint 1, Ortam, Sistemin toplam bellek kullanımı (ölçüm anında), Sonuçlar (20 görüntü), Yorum ve kararlar, Yöntem

### Community 129 - "uuid"
Cohesion: 0.26
Nodes (4): register_condition(), _upsert(), enqueue(), DatasetVersion

### Community 131 - "Sprint 3 Review"
Cohesion: 0.18
Nodes (9): Adımlar, Beklenen ekranlar, Sprint 3 Demo Senaryosu: Veri Sağlığı ve Deney Masası (yaklaşık 10 dakika), Ön koşul, Sonraki sprinte taşınanlar, Sprint 3 Review, Tamamlananlar, Önemli bulgular (+1 more)

### Community 133 - "Sprint 3 Retrospektif"
Cohesion: 0.40
Nodes (4): Aksiyonlar (Sprint 4–5), İyi gidenler, Sprint 3 Retrospektif, Zorlananlar

## Knowledge Gaps
- **2 isolated node(s):** `PYTHONIOENCODING`, `adapt-vision`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 687 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **29 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Dosya haritası` connect `Dosya haritası` to `CasePipeline`, `load_layout`, `DEC-002-agents-section-departments.md`?**
  _High betweenness centrality (0.270) - this node is a cross-community bridge._
- **Are the 12 inferred relationships involving `session_scope()` (e.g. with `_campaign()` and `_claim()`) actually correct?**
  _`session_scope()` has 12 INFERRED edges - model-reasoned connections that need verification._
- **What connects `PYTHONIOENCODING`, `adapt-vision` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `OfficeWorld` be split into smaller, more focused modules?**
  _Cohesion score 0.09615384615384616 - nodes in this community are weakly interconnected._
- **Why does `Director` connect `Director` to `Dosya haritası`, `agents/main.ts`?**
  _High betweenness centrality (0.248) - this node is a cross-community bridge._
- **Are the 13 inferred relationships involving `AppError` (e.g. with `Dosya haritası` and `SplitGuard`) actually correct?**
  _`AppError` has 13 INFERRED edges - model-reasoned connections that need verification._
- **Should `cli.py` be split into smaller, more focused modules?**
  _Cohesion score 0.058254963427377224 - nodes in this community are weakly interconnected._