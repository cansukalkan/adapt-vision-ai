# Graph Report - ADAPT-Vision AI  (2026-11-15)

## Corpus Check
- 144 files · ~276,175 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 12 file(s) not represented in the graph (top: (none) 4, .css 3, .example 1)

## Summary
- 1327 nodes · 2931 edges · 113 communities (90 shown, 23 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 204 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `629181ff`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- coverage.py
- OfficeWorld
- db
- routes_cases.py
- repositories.py
- cli.py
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
- json
- ADAPT-Vision AI
- Job
- AppError
- 28. 3D ajan ofisi gereksinimleri
- Veri Kartı — MVTec AD
- inspection/main.ts
- 30. PostgreSQL, Supabase ve Docker gereksinimleri
- numpy
- DEC-001 — Projeyi needs.md v3.0'a göre sıfırdan yazma
- types.ts
- test_pipeline.py
- 24. Kabul ölçütleri ve teslim paketi
- 27. Yerel çalışma ve 60 dakikalık oturum sözleşmesi
- bank.py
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
- synthetic.ts
- LiveFeed
- Settings
- fixtures.py
- Sprint 2 Demo Senaryosu: Ajanlar Bölümü (yaklaşık 8 dakika)
- DEC-002 — Ayrı "Ajanlar" bölümü, departmanlı 3D ofis ve gerçek ajan zincirinin öne çekilmesi
- pytest
- test_classic_and_dev_eval.py
- test_fixtures_split.py
- SplitGuard
- build_case_router
- test_vision.py
- CPU Kaynak Pilotu — Sprint 1
- routes_office.py
- api
- worker.py
- api.py
- Dosya haritası
- commands.py
- db.py
- worker
- test_migration_0002.py
- TZ
- x-app
- Geliştirme Ölçümleri: Sprint 2 (dev_search)
- Sprint 2 Kabul Kaydı
- Sürüm Notu: Sprint 2 (`sprint-02-demo`)
- FakeVision
- services
- context
- resources
- healthcheck
- migrate
- DEC-003: Ana kategori seçimi ve split kilidi
- Sprint 1 Retrospektif
- Sprint 1 Kabul Kaydı
- Encoder
- Sprint 2 Retrospektif
- Split Taslağı (v0) — Görüntüler hangi işe ayrıldı?
- office_stream
- Sprint 2 Review

## God Nodes (most connected - your core abstractions)
1. `session_scope()` - 50 edges
2. `AppError` - 42 edges
3. `Settings` - 34 edges
4. `ErrorCode` - 32 edges
5. `ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi` - 32 edges
6. `Job` - 31 edges
7. `OfficeWorld` - 26 edges
8. `create_app()` - 22 edges
9. `CasePipeline` - 21 edges
10. `get_settings()` - 19 edges

## Surprising Connections (you probably didn't know these)
- `Task 1: Proje iskeleti ve ayarlar` --references--> `Settings`  [INFERRED]
  docs/superpowers/plans/2026-11-15-sprint-01-office-and-cases.md → src/adapt_vision/config.py
- `Task 8: Frontend — Ajanlar sayfası` --references--> `Director`  [INFERRED]
  docs/superpowers/plans/2026-11-15-sprint-02-agents-and-vision.md → frontend/src/agents/director.ts
- `Kabul ölçütleri` --references--> `test_forced_demo_images_never_reach_final_test()`  [INFERRED]
  releases/sprint-01/acceptance.md → tests/unit/test_fixtures_split.py
- `27.3. Kalıcı iş ve checkpoint` --references--> `last_event_seq()`  [INFERRED]
  needs.md → src/adapt_vision/storage/events.py
- `Dosya haritası` --references--> `Settings`  [INFERRED]
  docs/superpowers/plans/2026-11-15-sprint-01-office-and-cases.md → src/adapt_vision/config.py

## Import Cycles
- None detected.

## Communities (113 total, 23 thin omitted)

### Community 0 - "coverage.py"
Cohesion: 0.19
Nodes (14): make_coverage(), coverage_matrix(), CoverageRow, load_mapping(), render_coverage_markdown(), _target_of(), scan_mvtec(), _fake_mvtec() (+6 more)

### Community 1 - "OfficeWorld"
Cohesion: 0.05
Nodes (30): Action, Avatar, AvatarInfo, folderMaterial, limb(), pantsMaterial, sharedGeometry, skinMaterial (+22 more)

### Community 2 - "db"
Cohesion: 0.20
Nodes (10): environment, image, ports, restart, volumes, PGTZ, POSTGRES_DB, POSTGRES_PASSWORD (+2 more)

### Community 3 - "routes_cases.py"
Cohesion: 0.15
Nodes (17): AnalysisOut, AssetOut, CaseCreate, CaseOut, EventOut, EventPage, Health, OfficeState (+9 more)

### Community 4 - "repositories.py"
Cohesion: 0.18
Nodes (16): not_found(), analyze_case(), get_case(), Asset, Case, asset_id_for(), create_case(), _existing_for_key() (+8 more)

### Community 5 - "cli.py"
Cohesion: 0.13
Nodes (15): get_settings(), data_coverage(), data_export_final(), data_fixtures(), data_lock_split(), data_manifest(), data_split_draft(), data_verify() (+7 more)

### Community 6 - "package.json"
Cohesion: 0.11
Nodes (22): dependencies, three@0.170.0, description, devDependencies, @types/node@22.10.2, @types/three@0.170.0, typescript@5.6.3, vite@6.0.7 (+14 more)

### Community 7 - "analyzer.py"
Cohesion: 0.17
Nodes (6): Letterbox, letterbox(), colorize(), render(), to_original_coordinates(), test_letterbox_maps_heatmap_back_to_original_size()

### Community 8 - "layout.py"
Cohesion: 0.14
Nodes (10): Agent, AgentState, Department, derive_agent_states(), _EventLike, Floor, Layout, Point (+2 more)

### Community 9 - "ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi"
Cohesion: 0.11
Nodes (19): 13. Metrikler ve istatistiksel analiz, 14. Fonksiyonel gereksinimler, 15. Fonksiyonel olmayan gereksinimler, 17. Arayüzler ve araç sözleşmeleri, 18. Kullanıcı arayüzü, 1. Amaç ve problem tanımı, 20. Güvenlik ve kontrollü otomasyon, 21. Test ve doğrulama planı (+11 more)

### Community 10 - "test_api.py"
Cohesion: 0.11
Nodes (15): client(), _first_asset(), _first_in(), _raw_asset(), test_analyze_does_not_queue_twice_while_a_job_is_pending(), test_create_list_and_get_case(), test_development_images_from_raw_data_are_served(), test_event_cursor_returns_only_newer_events() (+7 more)

### Community 11 - "cpu_pilot.py"
Cohesion: 0.16
Nodes (3): main(), _percentile(), _summary()

### Community 12 - "models.py"
Cohesion: 0.10
Nodes (12): Task 6: Depolar — seed, vaka ve olay, append_event(), last_event_seq(), list_events_after(), enqueue(), Base, _created(), Event (+4 more)

### Community 13 - "Product Backlog"
Cohesion: 0.07
Nodes (24): Product Backlog, Sonraya kalanlar (COULD), Sprint 1 — Ofis ve vaka kayıt ürün iskeleti ✅, Sprint 2 — Ajanlar bölümü + gerçek ajan zinciri + CPU görsel muayene (DEC-002) ✅, Sprint 3 — Veri sağlığı ve deney masası, Sprint 4 — Ajanlarda koşullu yönlendirme ve insan kararı (gerçek zincir S2'de kuruldu), Sprint 5 — D-BADE araştırma konsolu, Sprint 6 — Bütünleşik ürün (+16 more)

### Community 14 - "session_scope"
Cohesion: 0.17
Nodes (18): session_scope(), _new_case(), seeded(), test_a_worker_restart_requeues_its_own_running_jobs_immediately(), test_creating_a_case_queues_its_pipeline_in_the_same_transaction(), test_expired_lease_is_reconciled_back_to_the_queue(), test_job_failing_too_often_is_marked_failed(), test_lease_time_is_relative_to_database_clock() (+10 more)

### Community 15 - "json"
Cohesion: 0.25
Nodes (11): Task 2: Ham veri manifesti, build_manifest(), _iter_files(), verify_manifest(), VerifyReport, write_manifest(), test_build_manifest_lists_sorted_relative_posix_paths_with_hashes(), test_changed_missing_and_extra_files_are_reported() (+3 more)

### Community 16 - "compilerOptions"
Cohesion: 0.14
Nodes (13): compilerOptions, isolatedModules, lib, module, moduleResolution, noFallthroughCasesInSwitch, noUnusedLocals, noUnusedParameters (+5 more)

### Community 17 - "agents/main.ts"
Cohesion: 0.22
Nodes (26): applySnapshot(), director, enterLive(), enterReplay(), enterSynthetic(), feed, loadReplayOptions(), onLiveEvents() (+18 more)

### Community 18 - "Director"
Cohesion: 0.12
Nodes (12): Command, DEFAULT_DIRECTOR_OPTIONS, Director, DirectorOptions, ev(), handoff(), applyEvents(), emptyEventState() (+4 more)

### Community 19 - "sqlalchemy"
Cohesion: 0.18
Nodes (6): run_migrations_offline(), run_migrations_online(), _url(), upgrade(), upgrade(), upgrade()

### Community 20 - "json"
Cohesion: 0.19
Nodes (16): _content_hash(), load_locked_split(), lock_split(), write_json_atomic(), AnalyzerPaths, _draft(), _raw(), test_editing_a_locked_split_is_detected() (+8 more)

### Community 21 - "ADAPT-Vision AI"
Cohesion: 0.18
Nodes (11): ADAPT-Vision AI, Bu proje ne yapıyor? (kısaca), En kolay yol: tek komutla Docker demosu, Her gün kullanım, Kurulum (ilk sefer, geliştirme için), Proje yapısı, Sprint takvimi, Sözlük (+3 more)

### Community 22 - "Job"
Cohesion: 0.05
Nodes (37): fmt(), main(), _AssetLike, check_asset(), measure_quality(), quality_flags(), CasePipeline, to_review() (+29 more)

### Community 23 - "AppError"
Cohesion: 0.13
Nodes (12): export_final_test(), _mask_for(), AppError, ErrorCode, create_app(), _app_error(), _db_error(), _validation_error() (+4 more)

### Community 24 - "28. 3D ajan ofisi gereksinimleri"
Cohesion: 0.25
Nodes (8): 28.1. Amaç, sahne ve kapsam, 28.2. Durum ve animasyon eşlemesi, 28.3. Olay akışı ve state modeli, 28. 3D ajan ofisi gereksinimleri, 28.4. Canlı, kayıt ve demo ayrımı, 28.5. Etkileşim ve erişilebilirlik, 28.6. Intel grafik için düşük yük profili, 28.7. Varlıklar, testler ve teslim

### Community 25 - "Veri Kartı — MVTec AD"
Cohesion: 0.15
Nodes (11): Kaynak ve lisans, Koruma kuralları, Kısaca, Projede nerede?, Sınırlılıklar, Veri Kartı — MVTec AD, Veriyi doğrulama, Ayrıntı (+3 more)

### Community 26 - "inspection/main.ts"
Cohesion: 0.18
Nodes (19): assets, cases, FLAG_TEXT, num(), onEvents(), qualitySection(), qualitySummary(), refreshCases() (+11 more)

### Community 27 - "30. PostgreSQL, Supabase ve Docker gereksinimleri"
Cohesion: 0.29
Nodes (7): 30.1. Teknoloji yerleşimi ve seçim, 30.2. PostgreSQL kayıt ve transaction kuralları, 30.3. Docker Compose teslimi ve kalıcı veriler, 30.4. Supabase açılırsa güvenlik ve sınırlar, 30.5. Migration, yedek ve geri dönüş, 30.6. Altyapı kabulünün sınırı, 30. PostgreSQL, Supabase ve Docker gereksinimleri

### Community 28 - "numpy"
Cohesion: 0.15
Nodes (13): bootstrap_auroc_ci(), image_metrics(), pixel_auroc(), test_auprc_by_hand(), test_auroc_counts_pairs_by_hand(), test_bootstrap_interval_contains_the_point_estimate_and_is_deterministic(), test_bootstrap_is_undefined_for_a_single_class(), test_counts_and_prevalence_are_reported() (+5 more)

### Community 29 - "DEC-001 — Projeyi needs.md v3.0'a göre sıfırdan yazma"
Cohesion: 0.33
Nodes (5): Bağlam, DEC-001 — Projeyi needs.md v3.0'a göre sıfırdan yazma, Gerekçe, Karar, Sonuçlar

### Community 30 - "types.ts"
Cohesion: 0.14
Nodes (17): api, ApiError, request(), renderWorkerBanner(), watchOfficeState(), FeedHandlers, ACTIVE_STATUSES, AgentState (+9 more)

### Community 31 - "test_pipeline.py"
Cohesion: 0.29
Nodes (11): save_prediction(), Prediction, _claim(), _live_events(), test_a_broken_file_stops_the_chain_and_fails_the_case(), test_an_interrupted_job_does_not_repeat_completed_steps(), test_case_ends_awaiting_review_with_a_prediction_and_step_results(), test_full_chain_produces_events_in_the_documented_order() (+3 more)

### Community 32 - "24. Kabul ölçütleri ve teslim paketi"
Cohesion: 0.33
Nodes (6): 24.1. Mühendislik kabulü, 24.2. Bilimsel kabul, 24.3. Koşullu kabul, 24.4. Yerel çalışma ve 3D ofis kabulü, 24.5. Teslim paketi, 24. Kabul ölçütleri ve teslim paketi

### Community 33 - "27. Yerel çalışma ve 60 dakikalık oturum sözleşmesi"
Cohesion: 0.33
Nodes (6): 27.1. Donanıma göre çalışma profili, 27.2. İlk ölçüm ve küçültme kuralları, 27.3. Kalıcı iş ve checkpoint, 27.4. Örnek bir saatlik oturum, 27.5. Bilimsel kapsamın korunması, 27. Yerel çalışma ve 60 dakikalık oturum sözleşmesi

### Community 34 - "bank.py"
Cohesion: 0.23
Nodes (7): Bank, _bank_key(), BankConfig, build_bank(), cached_features(), _save_npy_atomic(), select_images()

### Community 35 - "Sürüm Notu — Sprint 1 (`sprint-01-demo`)"
Cohesion: 0.15
Nodes (11): Adımlar, Bilinen sınırlar, Demo sonrası temizlik, Sprint 1 Demo Senaryosu (yaklaşık 7 dakika), Ön koşul (demodan önce, bir kez), Bilinen eksikler, Bu sürümde neler var?, Nasıl çalıştırılır? (+3 more)

### Community 36 - "dev_eval.py"
Cohesion: 0.19
Nodes (3): evaluate_partition(), _mask(), Analyzer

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
Cohesion: 0.11
Nodes (18): Dosya haritası, Global Constraints, Sprint 2 — Ajanlar Bölümü, Gerçek Ajan Zinciri ve CPU Görsel Muayene: Uygulama Planı, Task 1: Şema 0002 ve yerleşim yapılandırması, Task 2: İş kuyruğu, Task 3: Veri Uzmanı ve Denetçi araçları, Task 4: Görsel model, Task 5: Ajan zinciri ve worker (+10 more)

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
Cohesion: 0.25
Nodes (3): Sprint 2 Planning: Ajanlar Bölümü + Gerçek Ajan Zinciri + CPU Görsel Muayene, Sprint backlog, Sprint hedefi

### Community 59 - "synthetic.ts"
Cohesion: 0.32
Nodes (5): buildSyntheticScenario(), SCRIPT, Step, SYNTHETIC_TRACE, layout

### Community 61 - "Settings"
Cohesion: 0.16
Nodes (7): Settings, analyzer_paths(), make_vision_tool(), test_absolute_data_root_is_kept(), test_defaults_point_to_local_postgres_and_project_data(), test_environment_variable_overrides_database_url(), test_relative_data_root_is_resolved_against_project_root()

### Community 62 - "fixtures.py"
Cohesion: 0.18
Nodes (6): copy_fixtures(), _fixture_id(), select_fixtures(), MvtecRecord, _allocate(), test_select_and_copy_fixtures_keep_raw_bytes()

### Community 63 - "Sprint 2 Demo Senaryosu: Ajanlar Bölümü (yaklaşık 8 dakika)"
Cohesion: 0.50
Nodes (4): Adımlar, Bilinen sınırlar, Sprint 2 Demo Senaryosu: Ajanlar Bölümü (yaklaşık 8 dakika), Ön koşul

### Community 64 - "DEC-002 — Ayrı "Ajanlar" bölümü, departmanlı 3D ofis ve gerçek ajan zincirinin öne çekilmesi"
Cohesion: 0.40
Nodes (5): DEC-002 — Ayrı "Ajanlar" bölümü, departmanlı 3D ofis ve gerçek ajan zincirinin öne çekilmesi, Karar, Korunan ilkeler, Sprint planına etkisi, Ürün sahibinin isteği

### Community 65 - "pytest"
Cohesion: 0.21
Nodes (9): database_url(), engine(), session_factory(), _test_url(), _insert_source(), test_asset_requires_existing_source(), test_duplicate_event_id_is_rejected(), test_invalid_case_status_is_rejected() (+1 more)

### Community 74 - "test_classic_and_dev_eval.py"
Cohesion: 0.20
Nodes (6): ClassicEncoder, _dataset(), test_classic_encoder_produces_one_feature_vector_per_cell_deterministically(), test_dev_evaluation_refuses_other_partitions(), test_dev_evaluation_reports_image_and_pixel_metrics_for_dev_search_only(), _texture()

### Community 75 - "test_fixtures_split.py"
Cohesion: 0.30
Nodes (12): check_no_group_overlap(), draft_split(), _rec(), _records(), test_duplicate_of_a_train_image_is_pulled_into_train(), test_forced_demo_images_never_reach_final_test(), test_identical_content_stays_in_one_partition(), test_overlap_checker_detects_a_group_in_two_partitions() (+4 more)

### Community 76 - "SplitGuard"
Cohesion: 0.26
Nodes (3): mask_to_image(), SplitGuard, LockedSplit

### Community 77 - "build_case_router"
Cohesion: 0.21
Nodes (10): research_file(), safe_file(), build_case_router(), asset_image(), asset_mask(), create_case(), list_assets(), list_cases() (+2 more)

### Community 78 - "test_vision.py"
Cohesion: 0.23
Nodes (7): _normals(), test_an_image_with_a_foreign_blob_scores_higher_than_a_normal_one(), test_analyzer_uses_only_train_images_and_excludes_demo_sources(), test_bank_split_keeps_reference_images_out_of_the_bank(), test_encoder_returns_14x14_patches_and_is_deterministic(), test_second_bank_build_uses_cache_without_running_the_network(), _texture()

### Community 79 - "CPU Kaynak Pilotu — Sprint 1"
Cohesion: 0.17
Nodes (10): CPU Kaynak Pilotu — Sprint 1, Ortam, Sistemin toplam bellek kullanımı (ölçüm anında), Sonuçlar (20 görüntü), Yorum ve kararlar, Yöntem, Gösterilen demo, Sonraki sprinte taşınanlar (+2 more)

### Community 80 - "routes_office.py"
Cohesion: 0.19
Nodes (3): WorkerStatus, get_session(), _worker_status()

### Community 81 - "api"
Cohesion: 0.18
Nodes (11): command, depends_on, image, ports, profiles, restart, volumes, migrate (+3 more)

### Community 83 - "api.py"
Cohesion: 0.20
Nodes (3): health(), current_revision(), test_migration_reaches_expected_revision()

### Community 84 - "Dosya haritası"
Cohesion: 0.22
Nodes (9): Dosya haritası, Task 10: Sprint 1 kabulü ve teslim, Task 1: Proje iskeleti ve ayarlar, Task 3: MVTec tarayıcı ve kapsam matrisi, Task 4: Demo fixture ve split taslağı, Task 5: PostgreSQL, Compose ve ilk migration, Task 7: FastAPI ve CLI, Task 8: 3D ofis arayüzü (+1 more)

### Community 85 - "commands.py"
Cohesion: 0.47
Nodes (6): _load_json(), make_fixtures(), make_manifest(), make_split_draft(), Paths, verify()

### Community 87 - "worker"
Cohesion: 0.25
Nodes (8): worker, command, hostname, image, profiles, restart, stop_grace_period, volumes

### Community 88 - "test_migration_0002.py"
Cohesion: 0.39
Nodes (5): _plain(), test_a_job_step_result_is_recorded_only_once(), test_event_insert_sends_notification_after_commit(), test_job_insert_wakes_workers(), test_new_case_statuses_are_allowed()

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

### Community 94 - "FakeVision"
Cohesion: 0.29
Nodes (3): test_case_detail_shows_analysis_quality_and_agent_trail(), FakeVision, setup()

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

### Community 101 - "Sprint 1 Retrospektif"
Cohesion: 0.33
Nodes (5): Aksiyonlar (Sprint 2), İyi gidenler, Sprint 1 Retrospektif, Zorlananlar, test_orm_models_match_migrated_schema()

### Community 102 - "Sprint 1 Kabul Kaydı"
Cohesion: 0.33
Nodes (6): Doğrulanamayanlar ve eksikler (dürüstlük notu), Kabul ölçütleri, Kaynak kullanımı (ölçülen), Sprint 1 Kabul Kaydı, Testler, Uçtan uca kabul senaryosu (needs §29.2 S1)

### Community 104 - "Sprint 2 Retrospektif"
Cohesion: 0.40
Nodes (4): Aksiyonlar (Sprint 3), İyi gidenler, Sprint 2 Retrospektif, Zorlananlar

### Community 105 - "Split Taslağı (v0) — Görüntüler hangi işe ayrıldı?"
Cohesion: 0.40
Nodes (4): Bilinen sınırlar, Kurallar, Sayılar (15 kategori, toplam 5.354 görüntü), Split Taslağı (v0) — Görüntüler hangi işe ayrıldı?

### Community 106 - "office_stream"
Cohesion: 0.60
Nodes (5): office_stream(), fetch(), stream(), wait_for_notify(), _event_json()

### Community 107 - "Sprint 2 Review"
Cohesion: 0.50
Nodes (4): Sonraki sprinte taşınanlar, Sprint 2 Review, Tamamlananlar, Ürün sahibine gösterilen demo

## Knowledge Gaps
- **1 isolated node(s):** `adapt-vision`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 543 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **23 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Dosya haritası` connect `Dosya haritası` to `Job`?**
  _High betweenness centrality (0.271) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `session_scope()` (e.g. with `client()` and `test_analyze_does_not_queue_twice_while_a_job_is_pending()`) actually correct?**
  _`session_scope()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adapt-vision` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `OfficeWorld` be split into smaller, more focused modules?**
  _Cohesion score 0.05098934550989345 - nodes in this community are weakly interconnected._
- **Why does `Task 8: Frontend — Ajanlar sayfası` connect `Dosya haritası` to `Director`?**
  _High betweenness centrality (0.235) - this node is a cross-community bridge._
- **Are the 12 inferred relationships involving `AppError` (e.g. with `Dosya haritası` and `SplitGuard`) actually correct?**
  _`AppError` has 12 INFERRED edges - model-reasoned connections that need verification._
- **Should `routes_cases.py` be split into smaller, more focused modules?**
  _Cohesion score 0.1455026455026455 - nodes in this community are weakly interconnected._