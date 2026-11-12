# Graph Report - ADAPT-Vision AI  (2026-11-12)

## Corpus Check
- 252 files · ~140,329 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 9 file(s) not represented in the graph (top: (none) 3, .ipynb 3, .example 1)

## Summary
- 2077 nodes · 6279 edges · 141 communities (109 shown, 32 thin omitted)
- Extraction: 82% EXTRACTED · 18% INFERRED · 0% AMBIGUOUS · INFERRED: 1149 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `e4b9ca44`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- MetadataStore
- capture_environment
- bundle.py
- Split
- Deney Protokolü — v0 (TASLAK, dondurulmadı)
- Settings
- collections_abc
- test_domain_data.py
- roles.py
- ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi
- test_import_boundaries.py
- File Structure
- ADR-001 — PatchCore ve EfficientAD için Anomalib, kendi adapter arayüzümüzün arkasında
- ADR-011 — Ajan altyapısı: MCP, A2A, LLM yönlendirme, RAG, CAG, sözleşme, güvenlik, TAG, bağlantı, Judge
- Sprint 2 — PatchCore Baseline Sonuçları (yalnız `dev_search`)
- 11. D-BADE algoritması
- 12. Deney, baseline ve ablation protokolü
- 24. Kabul ölçütleri ve teslim paketi
- ADR-006 — SQLite metadata, Parquet analitik, dosya tabanlı MLflow, JSONL olay günlüğü
- ADR-007 — Bağımlılık yönetimi uv ile; kilit dosyası depoda
- ADR-008 — Sprint sonlarında graphify ile proje bilgi grafiği
- 4. Kullanıcılar ve uçtan uca senaryolar
- 5. Veri stratejisi ve etiketleme
- 7. CV, DL ve ML bileşenleri
- 8. Sensör füzyonu ve bakım karar desteği
- 9. Sistem mimarisi
- 10. Ajanlar ve dinamik orkestrasyon
- 16. Veri modelleri ve sözleşmeler
- 19. Teknoloji kararları ve repo yapısı
- definition_of_done.md
- 2. Kapsam, öncelikler ve sınırlar
- adapt-vision
- pandas
- synthetic.py
- PolicyState
- json
- cli.py
- classic.py
- AgentCard
- collections_abc
- cli.py
- PatchCoreAdapter
- dedup.py
- supervisor.py
- Dosya haritası
- ResourceMeter
- research_tools.py
- DEC-001-category-selection.md
- Veri Kartı
- README.md
- ADAPT-Vision AI
- run_policy
- pydantic
- runner.py
- DEC-003-catalog-budget-tolerances.md
- Dosya haritası
- Sprint 1 Retrospektif
- EfficientAdAdapter
- Veri hazırlık raporu — split_mvtec3_v1
- experiment.py
- pipeline.py
- corruptions.py
- preprocess.py
- validate.py
- numpy
- image_auroc
- ActionCatalog
- test_ingest_mvtec.py
- EventLog
- run_case
- Karar
- pytest
- ingest_mvtec.py
- AdaptError
- freeze_from_pilot
- test_split_guard.py
- test_split_lock.py
- File Structure
- LLMUsage
- test_domain_base.py
- domain/agents.py
- test_split.py
- test_llm_gateway.py
- PromptRegistry
- test_pipeline.py
- ADR-010 — EfficientAD eğitim döngüsü, quantile kaynağı ve harici varlıklar
- DEC-003 — Eylem kataloğu, EfficientAD adım sayısı, bütçe, toleranslar ve matris kapsamı
- time_callable
- test_actions.py
- test_experiment.py
- Sprint 1 Planning — Temel Altyapı
- BudgetLedger
- TpeSearch
- bundle.py
- test_roles.py
- test_policies_simple.py
- LLMGateway
- mvtec_scan.py
- DomainModel
- AgentTask
- trace_view.py
- test_agent_contracts.py
- test_llm_clients.py
- test_trace_view.py
- test_policy_contracts.py
- 2026-11-12-sprint-4b1-agent-foundation.md
- check_vector
- test_supervisor.py
- test_packaging.py
- Sprint 3 Review — EfficientAD, Metrikler, Bozulmalar ve Eylem Kataloğu
- ADR-004 — Veri ve artefakt kökü git ve bulut senkronizasyonu dışında
- DEC-004 — Politika koşusu protokolü, kalite sinyali ve baseline politikaları
- Sprint 3 Retrospektif
- main

## God Nodes (most connected - your core abstractions)
1. `DomainModel` - 88 edges
2. `Dosya haritası` - 62 edges
3. `run_policy()` - 51 edges
4. `MetadataStore` - 51 edges
5. `File Structure` - 49 edges
6. `Settings` - 44 edges
7. `File Structure` - 42 edges
8. `EventLog` - 41 edges
9. `run_case()` - 40 edges
10. `AdaptError` - 39 edges

## Surprising Connections (you probably didn't know these)
- `2. A2A (ajanlar arası iletişim)` --references--> `CaseState`  [INFERRED]
  docs/decisions/ADR-011-agent-infrastructure.md → src/adapt_vision/agents/state.py
- `7. Sertifika ve güvenlik (Zero-Trust)` --references--> `ToolGateway`  [INFERRED]
  docs/decisions/ADR-011-agent-infrastructure.md → src/adapt_vision/agents/tools.py
- `Riskler` --references--> `SplitViolation`  [INFERRED]
  docs/scrum/sprint-3/planning.md → src/adapt_vision/domain/errors.py
- `Tamamlanan backlog maddeleri` --references--> `SplitViolation`  [INFERRED]
  docs/scrum/sprint-3/review.md → src/adapt_vision/domain/errors.py
- `Task 7: Uçtan uca hazırlık, araştırma paketi ve CLI (gerçek veriyle)` --references--> `ArtifactMismatch`  [INFERRED]
  docs/superpowers/plans/2026-11-10-sprint-2-data-pipeline-baseline.md → src/adapt_vision/domain/errors.py

## Import Cycles
- None detected.

## Communities (141 total, 32 thin omitted)

### Community 0 - "MetadataStore"
Cohesion: 0.12
Nodes (17): Task 3: Veri varlıkları ve JSON Schema sözleşmeleri (PB-03), 16.1. Temel varlıklar, Annotation, Asset, DatasetVersion, QualityIssue, Source, TransformRun (+9 more)

### Community 1 - "capture_environment"
Cohesion: 0.14
Nodes (11): ADR-003 — Ağır işler Colab/Kaggle GPU'da, kod ve testler yerelde, Bağlam, Karar, Sonuçlar, capture_environment(), _git(), _git_info(), _package_versions() (+3 more)

### Community 2 - "bundle.py"
Cohesion: 0.09
Nodes (20): Task 2: MVTec AD alımı (PB-10, FR-01), Task 5: Grup bazlı split, kilitleme ve araştırma görünümü (PB-13, FR-14), _replace(), replace_bytes_atomic(), write_bytes_atomic(), sha256_bytes(), build_manifest(), Manifest (+12 more)

### Community 3 - "Split"
Cohesion: 0.10
Nodes (16): Açık PO aksiyonları (çıkış kapısı için), Bilgi grafiği (graphify, commit `539dc26`), Demo, Kalite ölçümleri, Plandan sapmalar, Sprint 1 Review — Temel Altyapı, Tamamlanan backlog maddeleri, Bilgi grafiği (graphify) (+8 more)

### Community 4 - "Deney Protokolü — v0 (TASLAK, dondurulmadı)"
Cohesion: 0.22
Nodes (9): 1. Araştırma soruları ve hipotezler (needs §3), 2. Veri rejimi ve bölme kuralları (needs §5.3), 3. Metrikler (needs §11.2, §13), 4. D-BADE kabul ve durma (needs §11.4) — S3 değerleri [DEC-003](decisions/DEC-003-catalog-budget-tolerances.md), 5. Deney matrisi (needs §12), 6. Ablation (needs §12.3), 7. İstatistik planı (needs §13), 8. Dondurma ve final değerlendirme (needs §12.4) (+1 more)

### Community 5 - "Settings"
Cohesion: 0.12
Nodes (17): Task 1: Proje iskeleti ve çalışma zamanı ayarları (PB-01), ConfigError, is_cloud_synced(), _nested(), Settings, _final_root(), final_split_path(), load_full_split() (+9 more)

### Community 6 - "collections_abc"
Cohesion: 0.12
Nodes (13): Task 6: Ortak görsel yardımcılar ve sabit encoder embedding'i (PB-22, drift girdisi), Task 8: Klasik referans (PB-41), apply_resize_pad(), compute_pad_info(), map_to_original(), PadInfo, point_to_original(), resize_pad() (+5 more)

### Community 7 - "test_domain_data.py"
Cohesion: 0.24
Nodes (14): SplitAssignment, _annotation(), _asset(), _split(), test_annotation_keeps_source_label(), test_asset_validates_hash_and_dimensions(), test_defect_label_only_for_anomaly(), test_missing_mask_is_not_a_normal_mask() (+6 more)

### Community 8 - "roles.py"
Cohesion: 0.14
Nodes (24): Self-Review, Task 3: Roller, promptlar ve TAG güncellemesi, _ask(), call_tool(), DataReliability, default_roles(), _dump(), _experiment_args() (+16 more)

### Community 9 - "ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi"
Cohesion: 0.12
Nodes (17): 13. Metrikler ve istatistiksel analiz, 14. Fonksiyonel gereksinimler, 15. Fonksiyonel olmayan gereksinimler, 17. Arayüzler ve araç sözleşmeleri, 18. Kullanıcı arayüzü, 1. Amaç ve problem tanımı, 20. Güvenlik ve kontrollü otomasyon, 21. Test ve doğrulama planı (+9 more)

### Community 10 - "test_import_boundaries.py"
Cohesion: 0.39
Nodes (5): imported_modules(), _is_forbidden(), _package_of(), test_only_evaluation_package_imports_final_evaluator(), test_scanner_detects_absolute_and_relative_forms()

### Community 11 - "File Structure"
Cohesion: 0.10
Nodes (22): File Structure, Self-Review, Sprint 4A — Deney Platformu ve Baseline Politikaları Implementation Plan, Task 1: Politika koşusu sözleşmeleri, Task 2: Bütçe defteri, Task 9: Politika koşusu döngüsü, Task 5: Karar izi ekranı, deney konsolu ve CLI, Tolerances (+14 more)

### Community 12 - "ADR-001 — PatchCore ve EfficientAD için Anomalib, kendi adapter arayüzümüzün arkasında"
Cohesion: 0.33
Nodes (5): ADR-001 — PatchCore ve EfficientAD için Anomalib, kendi adapter arayüzümüzün arkasında, Bağlam, Karar, Reddedilen alternatifler, Sonuçlar

### Community 13 - "ADR-011 — Ajan altyapısı: MCP, A2A, LLM yönlendirme, RAG, CAG, sözleşme, güvenlik, TAG, bağlantı, Judge"
Cohesion: 0.14
Nodes (11): ADR-002 — Ajan orkestrasyonu için açık deterministik durum makinesi, Bağlam, Karar, Reddedilen alternatifler, Sonuçlar, ADR-011 — Ajan altyapısı: MCP, A2A, LLM yönlendirme, RAG, CAG, sözleşme, güvenlik, TAG, bağlantı, Judge, Bağlam, Sonuçlar (+3 more)

### Community 14 - "Sprint 2 — PatchCore Baseline Sonuçları (yalnız `dev_search`)"
Cohesion: 0.06
Nodes (26): 1. Split oranları, 2. Yakın tekrar eşiği, 3. Sınırlılıklar (tezde raporlanacak), DEC-002 — Split oranları ve yakın tekrar eşiği, Eşik, Hata profili (max-F1 eşiğinde, `dev_search`), Sonuçlar, Sprint 2 — PatchCore Baseline Sonuçları (yalnız `dev_search`) (+18 more)

### Community 15 - "11. D-BADE algoritması"
Cohesion: 0.40
Nodes (5): 11.1. Durum ve eylem uzayı, 11.2. Amaç ve bütçe, 11.3. Çalıştırılabilir ilk seçim politikası, 11.4. Kabul ve durma, 11. D-BADE algoritması

### Community 16 - "12. Deney, baseline ve ablation protokolü"
Cohesion: 0.40
Nodes (5): 12.1. İki ekseni ayrı sınama, 12.2. Asgari deney matrisi, 12.3. Ablation, 12.4. Dondurma ve final değerlendirme, 12. Deney, baseline ve ablation protokolü

### Community 17 - "24. Kabul ölçütleri ve teslim paketi"
Cohesion: 0.40
Nodes (5): 24.1. Mühendislik kabulü, 24.2. Bilimsel kabul, 24.3. Koşullu kabul, 24.4. Teslim paketi, 24. Kabul ölçütleri ve teslim paketi

### Community 18 - "ADR-006 — SQLite metadata, Parquet analitik, dosya tabanlı MLflow, JSONL olay günlüğü"
Cohesion: 0.50
Nodes (3): ADR-006 — SQLite metadata, Parquet analitik, dosya tabanlı MLflow, JSONL olay günlüğü, Karar, Reddedilen alternatifler

### Community 19 - "ADR-007 — Bağımlılık yönetimi uv ile; kilit dosyası depoda"
Cohesion: 0.50
Nodes (3): ADR-007 — Bağımlılık yönetimi uv ile; kilit dosyası depoda, Karar, Sonuçlar

### Community 20 - "ADR-008 — Sprint sonlarında graphify ile proje bilgi grafiği"
Cohesion: 0.50
Nodes (3): ADR-008 — Sprint sonlarında graphify ile proje bilgi grafiği, Gerekçe, Karar

### Community 21 - "4. Kullanıcılar ve uçtan uca senaryolar"
Cohesion: 0.50
Nodes (4): 4.1. Standart muayene, 4.2. Aydınlatma kayması ve adaptasyon, 4.3. Eksik veya çelişkili kanıt, 4. Kullanıcılar ve uçtan uca senaryolar

### Community 22 - "5. Veri stratejisi ve etiketleme"
Cohesion: 0.50
Nodes (4): 5.1. Kaynak seçimi, 5.2. Etiket sözleşmesi, 5.3. Split ve sızıntı önleme, 5. Veri stratejisi ve etiketleme

### Community 23 - "7. CV, DL ve ML bileşenleri"
Cohesion: 0.50
Nodes (4): 7.1. Model ailesi ve görev ayrımı, 7.2. Ön işleme ve çıktılar, 7.3. Hata analizi, 7. CV, DL ve ML bileşenleri

### Community 24 - "8. Sensör füzyonu ve bakım karar desteği"
Cohesion: 0.50
Nodes (4): 8.1. Füzyon için açılma kapısı, 8.2. Risk modeli açılacaksa, 8.3. Kanıt destekli rapor, 8. Sensör füzyonu ve bakım karar desteği

### Community 25 - "9. Sistem mimarisi"
Cohesion: 0.50
Nodes (4): 9.1. Mantıksal mimari, 9.2. Fiziksel yerleşim, 9.3. Deney yaşam döngüsü, 9. Sistem mimarisi

### Community 26 - "10. Ajanlar ve dinamik orkestrasyon"
Cohesion: 0.67
Nodes (3): 10.1. Dinamik davranışın somut tanımı, 10.2. Mesaj sözleşmesi, 10. Ajanlar ve dinamik orkestrasyon

### Community 27 - "16. Veri modelleri ve sözleşmeler"
Cohesion: 0.67
Nodes (3): 16.2. İlişki diyagramı, 16.3. Örnek kayıtlar, 16. Veri modelleri ve sözleşmeler

### Community 28 - "19. Teknoloji kararları ve repo yapısı"
Cohesion: 0.67
Nodes (3): 19.1. Asgari teknoloji seti, 19.2. Önerilen depo, 19. Teknoloji kararları ve repo yapısı

### Community 34 - "pandas"
Cohesion: 0.07
Nodes (26): Task 3: Göreli kalite sinyali, drift_summary(), DriftConfig, DriftReport, holm(), pca_features(), _q05(), _q95() (+18 more)

### Community 43 - "synthetic.py"
Cohesion: 0.11
Nodes (13): mvtec_root(), mvtec_settings(), make_mvtec_tree(), smooth_rgb(), write_mask(), write_png(), write_rgb(), dup_tree() (+5 more)

### Community 44 - "PolicyState"
Cohesion: 0.16
Nodes (11): Task 6: E0, E1, B0 ve B1 politikaları, Task 8: B6 kural tabanlı yönlendirici, StepRecord, PolicyState, Proposal, FixedOrder, next_in_order(), NoAdaptation (+3 more)

### Community 45 - "json"
Cohesion: 0.11
Nodes (11): Task 10: Politika kaydı, CLI ve uçtan uca doğrulama, export_json_schemas(), parse_thresholds(), test_committed_schema_matches_model(), test_export_writes_one_file_per_model(), test_agent_case_cli_runs_rule_mode_on_cached_incumbent(), test_env_command_writes_json(), test_experiment_command_runs_classic_reference() (+3 more)

### Community 46 - "cli.py"
Cohesion: 0.12
Nodes (16): image_files(), agent_case_cmd(), baseline_cmd(), bundle_cmd(), dedup_stats_cmd(), env_cmd(), experiment_cmd(), feasibility_cmd() (+8 more)

### Community 47 - "classic.py"
Cohesion: 0.19
Nodes (10): classic_features(), ClassicAdapter, ClassicConfig, _defect(), fitted(), _normal(), test_classic_validates_usage(), test_defect_scores_higher_and_map_is_constant() (+2 more)

### Community 48 - "AgentCard"
Cohesion: 0.13
Nodes (15): Global Constraints, Self-Review, Sprint 4B1 — Ajan Temeli Implementation Plan, Task 8: Ajan kaydı ve izinli mesaj hattı, AgentRegistry, envelope(), MessageBus, A2AEnvelope (+7 more)

### Community 49 - "collections_abc"
Cohesion: 0.16
Nodes (7): Task 7: EfficientAD adapter'ı (PB-18), padded_batches(), resolve_device(), seed_everything(), ImageEmbedder, test_padded_batches_resize_pad_and_optionally_normalize(), test_seed_everything_fixes_numpy_global_and_torch()

### Community 50 - "cli.py"
Cohesion: 0.25
Nodes (7): Task 13: CLI komutları, Colab Sprint 3 notebook'u ve temiz klon doğrulaması, estimate_matrix(), _experiment_costs(), MatrixSpec, _pilot(), test_budget_unit_is_one_category_and_worst_vs_expected(), test_cpu_rows_fall_back_to_wall_seconds_and_missing_family_errors()

### Community 51 - "PatchCoreAdapter"
Cohesion: 0.19
Nodes (7): PatchCoreAdapter, _defect(), fitted(), _normal(), test_defect_scores_higher_and_map_is_in_original_coordinates(), test_predict_before_fit_fails(), test_save_load_roundtrip_and_determinism()

### Community 52 - "dedup.py"
Cohesion: 0.17
Nodes (7): dhash(), DuplicateResult, find_duplicates(), _limit_for(), pairwise_hamming(), suggest_thresholds(), _UnionFind

### Community 53 - "supervisor.py"
Cohesion: 0.11
Nodes (11): Task 7: TAG yönlendirmesi, Task 4: Supervisor ve karar izi, Activation, CaseFacts, derive_signals(), TagGraph, TagGraphSpec, test_activation_is_dynamic_with_reasons_and_differs_by_scenario() (+3 more)

### Community 54 - "Dosya haritası"
Cohesion: 0.07
Nodes (24): Product Backlog — ADAPT-Vision AI, Tamamlanan backlog maddeleri, Dosya haritası, Global Constraints, Sprint 2 — Veri Pipeline'ı ve PatchCore Baseline Implementation Plan, Task 11: LLM sağlayıcı kararı (PB-17, ADR-009), Task 12: Sprint kapanışı, Task 1: Atomik yazım, depo genişletmesi ve yeni sözleşmeler (+16 more)

### Community 55 - "ResourceMeter"
Cohesion: 0.09
Nodes (18): Global Constraints, Self-Review, Sprint 3 — EfficientAD, Metrik Altyapısı, Bozulma Düzeneği ve Eylem Kataloğu Implementation Plan, Task 4: Ortak önbellek, üst maliyet ve süreç izolasyonu, ResourceUsage, total_usage(), _cuda_peak(), _cuda_reset_peak() (+10 more)

### Community 56 - "research_tools.py"
Cohesion: 0.06
Nodes (44): Task 1: Araç geçidi ve araştırma araçları, build_research_tools(), CatalogArgs, CatalogEntry, CatalogListing, ConditionSummary, ExperimentArgs, ExperimentSummary (+36 more)

### Community 57 - "DEC-001-category-selection.md"
Cohesion: 0.14
Nodes (10): DEC-001 — Ana deney kategorilerinin seçimi, Kapsam sonucu (veri kartı §3 güncellemesi), Karar, Sınırlılıklar, Önceden kayıtlı kuralın uygulanması (veri kartı §4), Girdiler (Sprint 1'den), Product Owner aksiyonları, Riskler (+2 more)

### Community 58 - "Veri Kartı"
Cohesion: 0.13
Nodes (12): 1. Kaynak envanteri, 2. MVTec AD yapısı (beklenen), 3. Hedef kusur kapsam matrisi (needs §5.1), 4. Kategori seçim kuralı (sonuç görülmeden, önceden kayıtlı), 5. Bilinen sınırlılıklar, Harici ön eğitim varlıkları (Sprint 3), Veri Kartı, 1. Temiz koşul (+4 more)

### Community 59 - "README.md"
Cohesion: 0.20
Nodes (6): A. Veri setleri ve modeller (needs §26'da kontrol edilmiş kaynaklar), B. Karşılaştırma ekseni — tarama kuyruğu, C. Özgünlük sınırı (taslak), Literatür Matrisi, Sütun tanımları, Risk Kaydı

### Community 60 - "ADAPT-Vision AI"
Cohesion: 0.40
Nodes (5): ADAPT-Vision AI, Depo yapısı, Hızlı başlangıç, Proje yönetimi (Scrum), Temel belgeler

### Community 61 - "run_policy"
Cohesion: 0.16
Nodes (12): _analysis_step(), run_policy(), FakeEvaluator, ids_key(), spec(), test_b0_accepts_gain_and_stops_on_patience(), test_b6_analysis_step_is_charged_but_not_a_fit(), test_budget_filters_candidates_and_exhausts() (+4 more)

### Community 62 - "pydantic"
Cohesion: 0.12
Nodes (8): _to_utc(), catalog_sha256(), freeze(), test_applicability_follows_model_family(), test_catalog_v1_covers_all_action_families(), test_experiment_config_is_frozen(), test_initial_configs_and_keys(), test_upper_costs_and_freeze()

### Community 63 - "runner.py"
Cohesion: 0.14
Nodes (9): PolicyRunResult, PolicyRunSpec, QualitySignal, SelectionPolicy, Candidate, build_policy(), policy_run_id(), test_policy_runs_end_to_end_with_shared_cache_and_replay() (+1 more)

### Community 64 - "DEC-003-catalog-budget-tolerances.md"
Cohesion: 0.23
Nodes (4): Girdiler (Sprint 3'ten), Riskler, Sprint 4 Planning — Deney Platformu, Baseline Politikaları ve Ajan Çekirdeği, Sprint backlog

### Community 65 - "Dosya haritası"
Cohesion: 0.15
Nodes (20): Dosya haritası, Task 10: Eylem kataloğu sözleşmesi ve katalog v1 (PB-23, ikinci kısım), Task 12: Pilot maliyet, katalog dondurma ve matris fizibilitesi (PB-23), Task 14: Colab koşusu, DEC-003 ve sprint kapanışı (PO aksiyonu + belge), Task 1: Kaynak kullanımı sözleşmesi ve kaynak ölçer (PB-20), Task 9: Veri eylemleri için ön işleme (PB-23, birinci kısım), Task 5: Hedef skoru, kabul kapısı, aday kuralı ve politika arayüzü, ActionSpec (+12 more)

### Community 66 - "Sprint 1 Retrospektif"
Cohesion: 0.40
Nodes (4): İyi giden, İyileştirilecek, Sprint 1 Retrospektif, Sprint 2 için aksiyonlar

### Community 67 - "EfficientAdAdapter"
Cohesion: 0.12
Nodes (12): EfficientAdAdapter, EfficientAdConfig, penalty_tensor(), fitted(), _normal(), penalty(), test_fit_is_deterministic_on_cpu_for_same_seed(), test_fit_requires_penalty_and_two_images() (+4 more)

### Community 68 - "Veri hazırlık raporu — split_mvtec3_v1"
Cohesion: 0.50
Nodes (3): Araştırma bölmeleri (final_test hariç), En yakın komşu dHash mesafesi (final test hariç, kategori bazında), Veri hazırlık raporu — split_mvtec3_v1

### Community 74 - "experiment.py"
Cohesion: 0.10
Nodes (18): Task 10: Colab baseline koşusu (PB-16), error_profile(), BundleContents, ModelVersion, run_baseline(), _embedding_drift(), _finite(), _mask_for() (+10 more)

### Community 75 - "pipeline.py"
Cohesion: 0.15
Nodes (11): Task 11: Deney koşucusu (PB-19/20/21/22 birleşimi), locked_final_reports(), prepare_mvtec(), PrepareConfig, PrepareSummary, research_index_path(), research_version_id(), _threshold_record() (+3 more)

### Community 76 - "corruptions.py"
Cohesion: 0.10
Nodes (26): Task 4: Kontrollü bozulma düzeneği (PB-21), Task 2: Sürümlü prompt kaydı, apply_corruption(), catalog_sha256(), corruption_asset_id(), corruption_run(), CorruptionKind, CorruptionRole (+18 more)

### Community 77 - "preprocess.py"
Cohesion: 0.19
Nodes (15): augment_train(), _flatfield_background(), normalize_illumination(), preprocess_eval(), preprocess_train(), PreprocessConfig, _scale(), _gap() (+7 more)

### Community 78 - "validate.py"
Cohesion: 0.11
Nodes (20): Task 3: Bütünlük doğrulaması ve karantina (PB-11, FR-02, AC-02), Task 5: Kalite ölçümleri, kalite profili ve drift özeti (PB-22), gray_quality(), image_quality(), laplacian_variance(), to_gray(), _check_mask(), _decode() (+12 more)

### Community 79 - "numpy"
Cohesion: 0.23
Nodes (13): _area_up_to(), aupro(), _pairs(), pixel_auroc(), pro_curve(), to_eval_resolution(), _condition_metrics(), test_aupro_extremes() (+5 more)

### Community 80 - "image_auroc"
Cohesion: 0.08
Nodes (25): Task 2: Görüntü ve piksel metrikleri (PB-19, birinci kısım), Task 3: Grup düzeyi bootstrap (PB-19, ikinci kısım), BootstrapCI, group_bootstrap(), macro_group_bootstrap(), _Part, _part(), average_precision() (+17 more)

### Community 81 - "ActionCatalog"
Cohesion: 0.20
Nodes (11): Task 7: TPE politikaları (B2, E2), ActionCatalog, compose(), configurable(), neighbors(), ordered(), with_action(), search_space() (+3 more)

### Community 82 - "test_ingest_mvtec.py"
Cohesion: 0.42
Nodes (7): _ingest(), test_ingest_is_idempotent(), test_ingest_registers_images_masks_and_annotations(), test_license_must_be_present_and_expected(), test_undecodable_file_is_indexed_but_not_registered(), test_unknown_category_is_rejected(), store()

### Community 83 - "EventLog"
Cohesion: 0.16
Nodes (8): _event(), Event, EventLog, make_event(), test_append_and_read_roundtrip(), test_event_type_must_be_dotted_lowercase(), test_missing_log_reads_empty(), test_torn_final_line_is_ignored_but_mid_file_corruption_fails()

### Community 84 - "run_case"
Cohesion: 0.15
Nodes (15): File Structure, Global Constraints, Sprint 4B2 — Araçlar, MCP, Supervisor + Roller, Karar İzi Ekranı Implementation Plan, Task 2: MCP sunucusu, Task 6: Belgeler ve backlog, CaseSpec, case_facts(), CaseResult (+7 more)

### Community 85 - "Karar"
Cohesion: 0.20
Nodes (10): 10. Judge (değerlendirme ve doğrulama ajanı), 1. MCP (Model Context Protocol), 2. A2A (ajanlar arası iletişim), 3. LLM orkestrasyonu, 4. RAG, 5. CAG (önbellek destekli üretim), 7. Sertifika ve güvenlik (Zero-Trust), 8. TAG (görev dağıtım grafı ve yetenek etiketleme) (+2 more)

### Community 86 - "pytest"
Cohesion: 0.10
Nodes (16): test_streamlit_app_handles_empty_root(), test_envelope_carries_needs_10_2_fields_and_checks_costs(), test_model_family_includes_classic_reference(), test_model_version_records_preprocessing_and_threshold_source(), test_prediction_abstention_requires_reason(), test_content_id_is_deterministic_and_unambiguous(), test_sha256_file_matches_bytes(), test_sha256_known_vectors() (+8 more)

### Community 87 - "ingest_mvtec.py"
Cohesion: 0.20
Nodes (11): Bilgi grafiği (graphify), Task 2: Domain temel tipleri, enum'lar ve hata kodları (PB-02), _image_info(), ingest_mvtec(), IngestResult, _iter_images(), read_license_id(), AnnotationStatus (+3 more)

### Community 88 - "AdaptError"
Cohesion: 0.13
Nodes (6): CaseState, AdaptError, SplitViolation, proposal(), test_case_state_applies_versioned_proposals_with_role_permissions(), test_adapt_error_serializes_structured_payload()

### Community 89 - "freeze_from_pilot"
Cohesion: 0.16
Nodes (11): for_families(), freeze_from_pilot(), _measured(), pilot_plan(), _row(), run_pilot(), upper_costs_from_pilot(), _small_catalog() (+3 more)

### Community 90 - "test_split_guard.py"
Cohesion: 0.14
Nodes (6): research(), test_research_profile_cannot_list_final_test(), test_research_profile_cannot_resolve_final_asset(), test_research_profile_reads_development_splits(), test_string_split_value_is_also_guarded(), test_unknown_asset_is_treated_as_violation()

### Community 91 - "test_split_lock.py"
Cohesion: 0.22
Nodes (4): settings(), test_lock_is_idempotent_and_full_split_verifies_commitment(), test_lock_requires_final_root(), test_research_side_never_contains_final_ids()

### Community 92 - "File Structure"
Cohesion: 0.15
Nodes (14): 6. Sözleşmeler, File Structure, Task 1: Ajan sözleşmeleri ve hata kodları, Task 3: Model yönlendirici, Task 4: LLM istemcileri, Task 5: LLM geçidi, estimate_tokens(), LLMClient (+6 more)

### Community 93 - "LLMUsage"
Cohesion: 0.18
Nodes (8): AnthropicClient, LLMError, LLMErrorKind, LLMResponse, ReplayClient, LLMUsage, CountingClient, test_replay_records_once_then_replays_without_inner()

### Community 94 - "test_domain_base.py"
Cohesion: 0.26
Nodes (7): _Probe, test_aware_datetime_is_normalized_to_utc(), test_domain_model_forbids_extra_fields_and_is_frozen(), test_error_codes_match_needs_section_17(), test_identifier_rejects_unsafe_values(), test_naive_datetime_is_rejected(), test_sha256_requires_lowercase_hex_64()

### Community 95 - "domain/agents.py"
Cohesion: 0.12
Nodes (5): ModelRouter, ModelsConfig, Route, test_config_requires_complete_valid_tiers(), test_repo_config_routes_tiers_to_model_chains()

### Community 96 - "test_split.py"
Cohesion: 0.29
Nodes (6): _build(), _fixture(), test_allocate_counts_largest_remainder(), test_split_is_deterministic_and_seed_sensitive(), test_split_respects_groups_strata_and_exclusions(), test_train_must_be_normal_only()

### Community 97 - "test_llm_gateway.py"
Cohesion: 0.19
Nodes (11): call(), Finding, ok(), prompts(), Scripted, test_exhausted_chain_uses_rule_fallback_or_abstains(), test_primary_success_is_recorded_and_logged(), test_refusal_or_transient_moves_to_next_model() (+3 more)

### Community 98 - "PromptRegistry"
Cohesion: 0.18
Nodes (6): PromptRegistry, PromptTemplate, test_registry_picks_latest_or_pinned_version_and_hashes(), test_render_requires_exact_variables_and_keeps_json_braces(), test_system_text_is_a_static_cache_prefix_and_file_names_must_match(), _write()

### Community 99 - "test_pipeline.py"
Cohesion: 0.33
Nodes (4): _config(), test_bundle_excludes_final_test_and_verifies(), test_derived_research_files_never_contain_final_ids(), test_prepare_end_to_end_and_idempotent()

### Community 100 - "ADR-010 — EfficientAD eğitim döngüsü, quantile kaynağı ve harici varlıklar"
Cohesion: 0.33
Nodes (6): ADR-010 — EfficientAD eğitim döngüsü, quantile kaynağı ve harici varlıklar, Bağlam, Güncelleme (2026-11-12, DEC-003), Karar, Reddedilen alternatifler, Sonuçlar

### Community 101 - "DEC-003 — Eylem kataloğu, EfficientAD adım sayısı, bütçe, toleranslar ve matris kapsamı"
Cohesion: 0.25
Nodes (8): 1. EfficientAD adım sayısı: 10 000, 2. Bütçe birimi ve bütçe, 3. Eylem kataloğu `actions_v1` (dondurulmuş), 4. Matris kapsamı, 5. Kabul ve durma toleransları (protokol §4), 6. Token bütçesi: ertelendi (S4), DEC-003 — Eylem kataloğu, EfficientAD adım sayısı, bütçe, toleranslar ve matris kapsamı, Etkilenen belgeler

### Community 102 - "time_callable"
Cohesion: 0.27
Nodes (4): time_callable(), TimingResult, test_time_callable_rejects_invalid_counts(), test_time_callable_uses_only_measured_iterations()

### Community 104 - "test_actions.py"
Cohesion: 0.43
Nodes (4): _m(), test_action_spec_enforces_family_rules(), test_catalog_requires_unique_ids_and_single_stop(), test_upper_cost_uses_budget_keys()

### Community 105 - "test_experiment.py"
Cohesion: 0.18
Nodes (6): test_augmentation_only_grows_train_set(), test_classic_run_covers_clean_and_dev_conditions(), test_failed_run_is_recorded_with_its_cost(), test_image_files_lists_images_case_insensitively(), test_patchcore_run_reports_localization_and_threshold_transfer(), test_run_or_resume_skips_completed_runs()

### Community 106 - "Sprint 1 Planning — Temel Altyapı"
Cohesion: 0.29
Nodes (5): Product Owner aksiyonları (sprint içinde), Riskler, Sprint 1 Planning — Temel Altyapı, Sprint backlog, Sprint 1 — Temel Altyapı Implementation Plan

### Community 107 - "BudgetLedger"
Cohesion: 0.23
Nodes (7): BudgetLedger, Reservation, _vector(), test_over_budget_reservation_is_structured_error(), test_overshoot_is_recorded_and_blocks_later_reservations(), test_reserve_and_settle_respect_vector_limit(), test_settle_twice_and_bad_vectors_fail()

### Community 108 - "TpeSearch"
Cohesion: 0.21
Nodes (8): TpeSearch, feed(), state(), test_e2_exhausts_small_model_space_then_stops(), test_search_space_is_derived_from_catalog(), test_tpe_is_deterministic_and_never_repeats_a_config(), run(), test_unaffordable_proposal_is_told_as_failed()

### Community 115 - "bundle.py"
Cohesion: 0.28
Nodes (8): build_research_bundle(), extract_bundle(), open_bundle(), ArtifactMismatch, read_manifest(), verify_manifest_files(), test_read_verifies_expected_hash(), test_publish_writes_manifest_and_record()

### Community 116 - "test_roles.py"
Cohesion: 0.19
Nodes (8): Scripted, ctx(), reply(), test_data_reliability_reports_relative_drift(), test_failure_analysis_rule_fallback_separates_data_and_model_hypotheses(), test_planner_llm_choice_is_constrained_to_catalog(), test_planner_rule_fallback_follows_quality_signal_and_catalog(), test_repo_prompts_render_with_role_variables()

### Community 117 - "test_policies_simple.py"
Cohesion: 0.20
Nodes (7): sig(), test_rule_order_maps_signal_to_actions(), test_rule_policy_asks_for_quality_signal_first(), state(), test_e0_stops_without_adaptation(), test_fixed_orders_follow_dec004_and_skip_unavailable(), test_random_search_is_seeded_by_seed_and_step()

### Community 118 - "LLMGateway"
Cohesion: 0.29
Nodes (4): _Attempt, LLMGateway, LLMOutcome, _short()

### Community 119 - "mvtec_scan.py"
Cohesion: 0.27
Nodes (8): CategoryStats, coverage_markdown(), coverage_table(), DefectTypeStats, _images(), scan_category(), scan_mvtec(), suggest_ontology()

### Community 120 - "DomainModel"
Cohesion: 0.19
Nodes (11): Global Constraints, Task 10: Sprint kapanış doğrulaması ve graphify, Task 4: İçerik hash'leme ve atomik manifest (PB-04), Task 5: Append-only olay günlüğü ve SQLite metadata deposu (PB-05), Task 6: SplitGuard ve modül import sınırı (PB-06), Task 7: MVTec AD kapsam tarayıcısı ve CLI (PB-07), Task 8: Ortam yakalama, zamanlama ölçümü ve Colab pilot notebook'u (PB-08), Task 9: Tez protokol ve karar belgeleri (PB-09) (+3 more)

### Community 121 - "AgentTask"
Cohesion: 0.31
Nodes (4): Task 6: Sürümlü vaka durumu ve görev panosu, TaskBoard, AgentTask, test_task_board_lifecycle_and_handoff()

### Community 122 - "trace_view.py"
Cohesion: 0.30
Nodes (5): CaseView, find_cases(), find_policy_runs(), load_case(), policy_steps()

### Community 123 - "test_agent_contracts.py"
Cohesion: 0.20
Nodes (5): _card(), test_agent_card_requires_controlled_capability_tags(), test_llm_call_record_and_new_error_codes(), test_task_transitions_follow_a2a_lifecycle(), test_tool_result_is_ok_xor_error_and_usage_counts_virtual_input()

### Community 124 - "test_llm_clients.py"
Cohesion: 0.21
Nodes (4): FakeSDK, _resp(), test_errors_map_to_retry_classes_without_leaking_bodies(), test_request_shape_caches_system_and_binds_json_schema()

### Community 125 - "test_trace_view.py"
Cohesion: 0.29
Nodes (4): test_streamlit_app_renders_trace_and_console(), make_case(), make_policy_run(), test_loaders_read_cases_and_policy_runs()

### Community 126 - "test_policy_contracts.py"
Cohesion: 0.24
Nodes (6): _spec(), test_quality_signal_statuses(), test_spec_defaults_follow_dec003(), test_spec_rejects_invalid_budget(), test_spec_rejects_unknown_policy_and_target(), test_step_record_requires_known_cost_keys_and_an_action()

### Community 127 - "2026-11-12-sprint-4b1-agent-foundation.md"
Cohesion: 0.22
Nodes (7): ADR-005 — LLM erişimi adapter üzerinden; kural tabanlı fallback zorunlu, Açık karar (Sprint 2) → kapatıldı, Bağlam, Karar, ADR-009 — LLM sağlayıcısı, rol katmanları ve veri paylaşım profili, Karar, Sonuçlar

### Community 129 - "test_supervisor.py"
Cohesion: 0.33
Nodes (5): run(), test_missing_incumbent_evidence_stops_the_case(), test_static_ablation_runs_every_registered_role(), test_three_scenarios_route_differently(), test_trace_records_every_decision_handoff_and_skip()

### Community 130 - "test_packaging.py"
Cohesion: 0.57
Nodes (3): _source_files(), test_built_wheel_contains_every_module(), test_every_source_file_is_tracked_by_git()

### Community 131 - "Sprint 3 Review — EfficientAD, Metrikler, Bozulmalar ve Eylem Kataloğu"
Cohesion: 0.33
Nodes (6): Colab sonucu (yalnız `dev_search`, seed 0), Demo, Kabul edilmeyen / ertelenen, Kalite ölçümleri, Sprint 3 Review — EfficientAD, Metrikler, Bozulmalar ve Eylem Kataloğu, Tamamlanan backlog maddeleri

### Community 132 - "ADR-004 — Veri ve artefakt kökü git ve bulut senkronizasyonu dışında"
Cohesion: 0.40
Nodes (4): ADR-004 — Veri ve artefakt kökü git ve bulut senkronizasyonu dışında, Bağlam, Karar, Sonuçlar

### Community 133 - "DEC-004 — Politika koşusu protokolü, kalite sinyali ve baseline politikaları"
Cohesion: 0.40
Nodes (5): 1. Kalite sinyali: göreli drift, 2. Hedef skoru Q, 3. Politika koşusu, 4. Baseline politikaları (needs §12.1), DEC-004 — Politika koşusu protokolü, kalite sinyali ve baseline politikaları

### Community 134 - "Sprint 3 Retrospektif"
Cohesion: 0.40
Nodes (5): Bulgu → tasarım değişikliği, İyi giden, İyileştirilecek, Sprint 3 Retrospektif, Sprint 4 için aksiyonlar

## Knowledge Gaps
- **1 isolated node(s):** `adapt-vision`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 664 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **32 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `DomainModel` connect `DomainModel` to `MetadataStore`, `bundle.py`, `Split`, `collections_abc`, `test_domain_data.py`, `roles.py`, `File Structure`, `pandas`, `PolicyState`, `classic.py`, `AgentCard`, `cli.py`, `supervisor.py`, `Dosya haritası`, `ResourceMeter`, `pydantic`, `runner.py`, `Dosya haritası`, `EfficientAdAdapter`, `experiment.py`, `corruptions.py`, `preprocess.py`, `ActionCatalog`, `EventLog`, `run_case`, `ingest_mvtec.py`, `File Structure`, `LLMUsage`, `test_domain_base.py`, `domain/agents.py`, `PromptRegistry`, `time_callable`, `mvtec_scan.py`, `AgentTask`?**
  _High betweenness centrality (0.100) - this node is a cross-community bridge._
- **Are the 10 inferred relationships involving `DomainModel` (e.g. with `Bilgi grafiği (graphify, commit `539dc26`)` and `Bilgi grafiği (graphify)`) actually correct?**
  _`DomainModel` has 10 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adapt-vision` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `MetadataStore` be split into smaller, more focused modules?**
  _Cohesion score 0.12025901942645699 - nodes in this community are weakly interconnected._
- **Why does `ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi` connect `ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi` to `README.md`, `11. D-BADE algoritması`, `12. Deney, baseline ve ablation protokolü`, `24. Kabul ölçütleri ve teslim paketi`, `4. Kullanıcılar ve uçtan uca senaryolar`, `5. Veri stratejisi ve etiketleme`, `7. CV, DL ve ML bileşenleri`, `8. Sensör füzyonu ve bakım karar desteği`, `9. Sistem mimarisi`, `10. Ajanlar ve dinamik orkestrasyon`, `16. Veri modelleri ve sözleşmeler`, `19. Teknoloji kararları ve repo yapısı`, `2. Kapsam, öncelikler ve sınırlar`?**
  _High betweenness centrality (0.047) - this node is a cross-community bridge._
- **Are the 47 inferred relationships involving `Dosya haritası` (e.g. with `drift_summary()` and `DriftConfig`) actually correct?**
  _`Dosya haritası` has 47 INFERRED edges - model-reasoned connections that need verification._
- **Should `capture_environment` be split into smaller, more focused modules?**
  _Cohesion score 0.14285714285714285 - nodes in this community are weakly interconnected._