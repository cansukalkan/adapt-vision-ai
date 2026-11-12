# Graph Report - ADAPT-Vision AI  (2026-11-12)

## Corpus Check
- 169 files · ~93,513 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 9 file(s) not represented in the graph (top: (none) 3, .ipynb 3, .example 1)

## Summary
- 1367 nodes · 3689 edges · 115 communities (89 shown, 26 thin omitted)
- Extraction: 86% EXTRACTED · 14% INFERRED · 0% AMBIGUOUS · INFERRED: 516 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `ba0ba5b7`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- MetadataStore
- capture_environment
- bundle.py
- Split
- Deney Protokolü — v0 (TASLAK, dondurulmadı)
- Settings
- transforms.py
- test_domain_data.py
- hashing.py
- ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi
- test_import_boundaries.py
- Dosya haritası
- ADR-001 — PatchCore ve EfficientAD için Anomalib, kendi adapter arayüzümüzün arkasında
- ADR-002 — Ajan orkestrasyonu için açık deterministik durum makinesi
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
- metrics.py
- json
- baseline_cmd
- classic.py
- run_baseline
- collections_abc
- cli.py
- PatchCoreAdapter
- dedup.py
- dedup_stats_cmd
- AnomalyModel
- ResourceMeter
- pilot.py
- Sprint 2 Planning — Veri Pipeline'ı ve PatchCore Baseline
- Veri Kartı
- Literatür Matrisi
- README.md
- Sprint 1 Review — Temel Altyapı
- DomainModel
- ADR-003 — Ağır işler Colab/Kaggle GPU'da, kod ve testler yerelde
- DEC-001 — Ana deney kategorilerinin seçimi
- catalog.py
- Sprint 1 Retrospektif
- EfficientAdAdapter
- Veri hazırlık raporu — split_mvtec3_v1
- experiment.py
- pipeline.py
- corruptions.py
- preprocess.py
- sha256_file
- numpy
- image_auroc
- split_lock.py
- pil
- EventLog
- Dosya haritası
- Karar
- pytest
- ingest_mvtec.py
- Global Constraints
- freeze_from_pilot
- test_split_guard.py
- test_split_lock.py
- data.py
- quality_profile.py
- test_domain_base.py
- split.py
- test_split.py
- test_corruptions.py
- test_metrics.py
- test_pipeline.py
- ADR-010 — EfficientAD eğitim döngüsü, quantile kaynağı ve harici varlıklar
- DEC-003 — Eylem kataloğu, EfficientAD adım sayısı, bütçe, toleranslar ve matris kapsamı
- time_callable
- test_actions.py
- test_experiment.py
- Sprint 1 Planning — Temel Altyapı
- Sprint 2 Review — Veri Pipeline'ı ve PatchCore Baseline
- 6. Veri mühendisliği ve lineage

## God Nodes (most connected - your core abstractions)
1. `Dosya haritası` - 62 edges
2. `DomainModel` - 60 edges
3. `MetadataStore` - 50 edges
4. `Settings` - 43 edges
5. `prepare_mvtec()` - 34 edges
6. `ingest_mvtec()` - 32 edges
7. `run_experiment()` - 29 edges
8. `sha256_file()` - 29 edges
9. `run_baseline()` - 28 edges
10. `ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi` - 28 edges

## Surprising Connections (you probably didn't know these)
- `Task 2: Görüntü ve piksel metrikleri (PB-19, birinci kısım)` --references--> `validate_scores()`  [INFERRED]
  docs/superpowers/plans/2026-11-11-sprint-3-models-metrics-catalog.md → src/adapt_vision/evaluation/metrics.py
- `3. Eylem kataloğu `actions_v1` (dondurulmuş)` --references--> `build_catalog_v1()`  [INFERRED]
  docs/decisions/DEC-003-catalog-budget-tolerances.md → src/adapt_vision/execution/catalog.py
- `Sprint backlog` --references--> `run_or_resume()`  [INFERRED]
  docs/scrum/sprint-3/planning.md → src/adapt_vision/execution/experiment.py
- `Yapılandırma` --references--> `PatchCoreConfig`  [INFERRED]
  docs/scrum/sprint-2/baseline_results.md → src/adapt_vision/vision/patchcore.py
- `Girdiler (Sprint 2'den)` --references--> `TransformRun`  [INFERRED]
  docs/scrum/sprint-3/planning.md → src/adapt_vision/domain/data.py

## Import Cycles
- None detected.

## Communities (115 total, 26 thin omitted)

### Community 0 - "MetadataStore"
Cohesion: 0.14
Nodes (11): Asset, Source, MetadataStore, _ann(), _asset(), test_annotations_quality_issues_and_dataset_versions(), test_assets_require_existing_source_and_are_queryable_by_hash(), test_conflicting_payload_for_same_id_is_rejected() (+3 more)

### Community 1 - "capture_environment"
Cohesion: 0.30
Nodes (5): capture_environment(), _git(), _git_info(), _package_versions(), _torch_info()

### Community 2 - "bundle.py"
Cohesion: 0.09
Nodes (20): Task 1: Atomik yazım, depo genişletmesi ve yeni sözleşmeler, build_research_bundle(), extract_bundle(), open_bundle(), ArtifactMismatch, build_manifest(), Manifest, manifest_bytes() (+12 more)

### Community 3 - "Split"
Cohesion: 0.20
Nodes (5): Task 6: SplitGuard ve modül import sınırı (PB-06), AccessProfile, SplitGuard, Split, SplitViolation

### Community 4 - "Deney Protokolü — v0 (TASLAK, dondurulmadı)"
Cohesion: 0.22
Nodes (9): 1. Araştırma soruları ve hipotezler (needs §3), 2. Veri rejimi ve bölme kuralları (needs §5.3), 3. Metrikler (needs §11.2, §13), 4. D-BADE kabul ve durma (needs §11.4) — S3 değerleri [DEC-003](decisions/DEC-003-catalog-budget-tolerances.md), 5. Deney matrisi (needs §12), 6. Ablation (needs §12.3), 7. İstatistik planı (needs §13), 8. Dondurma ve final değerlendirme (needs §12.4) (+1 more)

### Community 5 - "Settings"
Cohesion: 0.12
Nodes (15): ADR-004 — Veri ve artefakt kökü git ve bulut senkronizasyonu dışında, Bağlam, Karar, Sonuçlar, Task 1: Proje iskeleti ve çalışma zamanı ayarları (PB-01), ConfigError, is_cloud_synced(), _nested() (+7 more)

### Community 6 - "transforms.py"
Cohesion: 0.20
Nodes (11): Tamamlanan backlog maddeleri, Task 6: Ortak görsel yardımcılar ve sabit encoder embedding'i (PB-22, drift girdisi), apply_resize_pad(), compute_pad_info(), lineage(), map_to_original(), PadInfo, point_to_original() (+3 more)

### Community 7 - "test_domain_data.py"
Cohesion: 0.24
Nodes (14): SplitAssignment, _annotation(), _asset(), _split(), test_annotation_keeps_source_label(), test_asset_validates_hash_and_dimensions(), test_defect_label_only_for_anomaly(), test_missing_mask_is_not_a_normal_mask() (+6 more)

### Community 8 - "hashing.py"
Cohesion: 0.17
Nodes (8): write_bytes_atomic(), canonical_json(), sha256_bytes(), sha256_json(), test_canonical_json_is_order_independent_and_strict(), test_content_id_is_deterministic_and_unambiguous(), test_sha256_file_matches_bytes(), test_sha256_known_vectors()

### Community 9 - "ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi"
Cohesion: 0.13
Nodes (15): 13. Metrikler ve istatistiksel analiz, 14. Fonksiyonel gereksinimler, 15. Fonksiyonel olmayan gereksinimler, 17. Arayüzler ve araç sözleşmeleri, 18. Kullanıcı arayüzü, 1. Amaç ve problem tanımı, 20. Güvenlik ve kontrollü otomasyon, 21. Test ve doğrulama planı (+7 more)

### Community 10 - "test_import_boundaries.py"
Cohesion: 0.39
Nodes (5): imported_modules(), _is_forbidden(), _package_of(), test_only_evaluation_package_imports_final_evaluator(), test_scanner_detects_absolute_and_relative_forms()

### Community 11 - "Dosya haritası"
Cohesion: 0.29
Nodes (7): Dosya haritası, Task 11: LLM sağlayıcı kararı (PB-17, ADR-009), Task 12: Sprint kapanışı, Task 4: Tekrar tespiti ve gruplama (PB-12, FR-03), Task 6: Dönüşümler, koordinat geri eşleme, lineage ve veri sürümü yayımı (PB-14, FR-04, FR-06), Task 7: Uçtan uca hazırlık, araştırma paketi ve CLI (gerçek veriyle), Task 9: Metrikler ve hata profili (PB-16, FR-07, needs §7.3, §13)

### Community 12 - "ADR-001 — PatchCore ve EfficientAD için Anomalib, kendi adapter arayüzümüzün arkasında"
Cohesion: 0.33
Nodes (5): ADR-001 — PatchCore ve EfficientAD için Anomalib, kendi adapter arayüzümüzün arkasında, Bağlam, Karar, Reddedilen alternatifler, Sonuçlar

### Community 13 - "ADR-002 — Ajan orkestrasyonu için açık deterministik durum makinesi"
Cohesion: 0.33
Nodes (5): ADR-002 — Ajan orkestrasyonu için açık deterministik durum makinesi, Bağlam, Karar, Reddedilen alternatifler, Sonuçlar

### Community 14 - "Sprint 2 — PatchCore Baseline Sonuçları (yalnız `dev_search`)"
Cohesion: 0.06
Nodes (26): ADR-005 — LLM erişimi adapter üzerinden; kural tabanlı fallback zorunlu, Açık karar (Sprint 2) → kapatıldı, Bağlam, Karar, ADR-009 — LLM sağlayıcısı, rol katmanları ve veri paylaşım profili, Karar, Sonuçlar, 1. Split oranları (+18 more)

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
Cohesion: 0.50
Nodes (4): 16.1. Temel varlıklar, 16.2. İlişki diyagramı, 16.3. Örnek kayıtlar, 16. Veri modelleri ve sözleşmeler

### Community 28 - "19. Teknoloji kararları ve repo yapısı"
Cohesion: 0.67
Nodes (3): 19.1. Asgari teknoloji seti, 19.2. Önerilen depo, 19. Teknoloji kararları ve repo yapısı

### Community 34 - "pandas"
Cohesion: 0.09
Nodes (20): drift_summary(), DriftReport, holm(), pca_features(), CategoryStats, coverage_markdown(), coverage_table(), DefectTypeStats (+12 more)

### Community 43 - "synthetic.py"
Cohesion: 0.09
Nodes (17): Task 7: MVTec AD kapsam tarayıcısı ve CLI (PB-07), mvtec_root(), mvtec_settings(), _source_files(), test_built_wheel_contains_every_module(), test_every_source_file_is_tracked_by_git(), make_mvtec_tree(), smooth_rgb() (+9 more)

### Community 44 - "metrics.py"
Cohesion: 0.23
Nodes (6): average_precision(), confusion_at(), threshold_max_f1(), threshold_metrics(), validate_scores(), test_threshold_and_confusion()

### Community 45 - "json"
Cohesion: 0.14
Nodes (8): export_json_schemas(), test_committed_schema_matches_model(), test_export_writes_one_file_per_model(), test_env_command_writes_json(), test_experiment_command_runs_classic_reference(), test_feasibility_and_freeze_catalog_commands(), test_environment_has_reproducibility_fields(), test_environment_never_captures_env_var_values()

### Community 46 - "baseline_cmd"
Cohesion: 0.24
Nodes (6): baseline_cmd(), bundle_cmd(), env_cmd(), feasibility_cmd(), freeze_catalog_cmd(), scan_mvtec_cmd()

### Community 47 - "classic.py"
Cohesion: 0.17
Nodes (12): FitReport, ModelOutput, classic_features(), ClassicAdapter, ClassicConfig, _defect(), fitted(), _normal() (+4 more)

### Community 48 - "run_baseline"
Cohesion: 0.25
Nodes (3): run_baseline(), test_baseline_writes_traceable_outputs(), test_single_class_dev_split_reports_undefined_auroc()

### Community 49 - "collections_abc"
Cohesion: 0.13
Nodes (7): Task 7: EfficientAD adapter'ı (PB-18), padded_batches(), resolve_device(), seed_everything(), ImageEmbedder, test_padded_batches_resize_pad_and_optionally_normalize(), test_seed_everything_fixes_numpy_global_and_torch()

### Community 50 - "cli.py"
Cohesion: 0.16
Nodes (10): Task 13: CLI komutları, Colab Sprint 3 notebook'u ve temiz klon doğrulaması, estimate_matrix(), _experiment_costs(), MatrixSpec, image_files(), experiment_cmd(), main(), _pilot() (+2 more)

### Community 51 - "PatchCoreAdapter"
Cohesion: 0.18
Nodes (7): PatchCoreAdapter, _defect(), fitted(), _normal(), test_defect_scores_higher_and_map_is_in_original_coordinates(), test_predict_before_fit_fails(), test_save_load_roundtrip_and_determinism()

### Community 52 - "dedup.py"
Cohesion: 0.17
Nodes (7): dhash(), DuplicateResult, find_duplicates(), _limit_for(), pairwise_hamming(), suggest_thresholds(), _UnionFind

### Community 53 - "dedup_stats_cmd"
Cohesion: 0.24
Nodes (4): dedup_stats_cmd(), parse_thresholds(), prepare_cmd(), test_parse_thresholds()

### Community 54 - "AnomalyModel"
Cohesion: 0.13
Nodes (11): Product Backlog — ADAPT-Vision AI, Task 8: `AnomalyModel` protokolü ve PatchCore adapter'ı (PB-15, FR-05, FR-06), 1. Mimari kararlar (ADR özeti), 2. Modül sınırları, 3. Veri akışı, 4. Hata yönetimi, 5. Test stratejisi, 6. Scrum çerçevesi (+3 more)

### Community 55 - "ResourceMeter"
Cohesion: 0.09
Nodes (17): Global Constraints, Self-Review, Sprint 3 — EfficientAD, Metrik Altyapısı, Bozulma Düzeneği ve Eylem Kataloğu Implementation Plan, ResourceUsage, total_usage(), _cuda_peak(), _cuda_reset_peak(), _cuda_sync() (+9 more)

### Community 56 - "pilot.py"
Cohesion: 0.16
Nodes (6): Task 10: Colab baseline koşusu (PB-16), error_profile(), _measured(), _row(), run_pilot(), load_rgb()

### Community 57 - "Sprint 2 Planning — Veri Pipeline'ı ve PatchCore Baseline"
Cohesion: 0.22
Nodes (7): Girdiler (Sprint 1'den), Product Owner aksiyonları, Riskler, Sprint 2 Planning — Veri Pipeline'ı ve PatchCore Baseline, Sprint backlog, Global Constraints, Sprint 2 — Veri Pipeline'ı ve PatchCore Baseline Implementation Plan

### Community 58 - "Veri Kartı"
Cohesion: 0.13
Nodes (12): 1. Kaynak envanteri, 2. MVTec AD yapısı (beklenen), 3. Hedef kusur kapsam matrisi (needs §5.1), 4. Kategori seçim kuralı (sonuç görülmeden, önceden kayıtlı), 5. Bilinen sınırlılıklar, Harici ön eğitim varlıkları (Sprint 3), Veri Kartı, 1. Temiz koşul (+4 more)

### Community 59 - "Literatür Matrisi"
Cohesion: 0.33
Nodes (5): A. Veri setleri ve modeller (needs §26'da kontrol edilmiş kaynaklar), B. Karşılaştırma ekseni — tarama kuyruğu, C. Özgünlük sınırı (taslak), Literatür Matrisi, Sütun tanımları

### Community 60 - "README.md"
Cohesion: 0.22
Nodes (6): Risk Kaydı, ADAPT-Vision AI, Depo yapısı, Hızlı başlangıç, Proje yönetimi (Scrum), Temel belgeler

### Community 61 - "Sprint 1 Review — Temel Altyapı"
Cohesion: 0.29
Nodes (7): Açık PO aksiyonları (çıkış kapısı için), Bilgi grafiği (graphify, commit `539dc26`), Demo, Kalite ölçümleri, Plandan sapmalar, Sprint 1 Review — Temel Altyapı, Tamamlanan backlog maddeleri

### Community 62 - "DomainModel"
Cohesion: 0.11
Nodes (10): DomainModel, _to_utc(), ModelVersion, Prediction, TimingResult, EfficientAdConfig, PatchCoreConfig, test_model_family_includes_classic_reference() (+2 more)

### Community 63 - "ADR-003 — Ağır işler Colab/Kaggle GPU'da, kod ve testler yerelde"
Cohesion: 0.40
Nodes (4): ADR-003 — Ağır işler Colab/Kaggle GPU'da, kod ve testler yerelde, Bağlam, Karar, Sonuçlar

### Community 64 - "DEC-001 — Ana deney kategorilerinin seçimi"
Cohesion: 0.25
Nodes (5): DEC-001 — Ana deney kategorilerinin seçimi, Kapsam sonucu (veri kartı §3 güncellemesi), Karar, Sınırlılıklar, Önceden kayıtlı kuralın uygulanması (veri kartı §4)

### Community 65 - "catalog.py"
Cohesion: 0.15
Nodes (18): Task 12: Pilot maliyet, katalog dondurma ve matris fizibilitesi (PB-23), ActionCatalog, ActionSpec, ActionFamily, applicable(), apply_action(), build_catalog_v1(), catalog_sha256() (+10 more)

### Community 66 - "Sprint 1 Retrospektif"
Cohesion: 0.40
Nodes (4): İyi giden, İyileştirilecek, Sprint 1 Retrospektif, Sprint 2 için aksiyonlar

### Community 67 - "EfficientAdAdapter"
Cohesion: 0.13
Nodes (11): EfficientAdAdapter, penalty_tensor(), fitted(), _normal(), penalty(), test_fit_is_deterministic_on_cpu_for_same_seed(), test_fit_requires_penalty_and_two_images(), test_fit_trains_student_with_frozen_teacher_and_train_quantiles() (+3 more)

### Community 68 - "Veri hazırlık raporu — split_mvtec3_v1"
Cohesion: 0.50
Nodes (3): Araştırma bölmeleri (final_test hariç), En yakın komşu dHash mesafesi (final test hariç, kategori bazında), Veri hazırlık raporu — split_mvtec3_v1

### Community 74 - "experiment.py"
Cohesion: 0.15
Nodes (15): DriftConfig, BundleContents, adapter_config(), ExperimentConfig, build_model(), _embedding_drift(), _finite(), _mask_for() (+7 more)

### Community 75 - "pipeline.py"
Cohesion: 0.13
Nodes (13): Task 3: Veri varlıkları ve JSON Schema sözleşmeleri (PB-03), Task 11: Deney koşucusu (PB-19/20/21/22 birleşimi), locked_final_reports(), prepare_mvtec(), PrepareConfig, PrepareSummary, research_index_path(), research_version_id() (+5 more)

### Community 76 - "corruptions.py"
Cohesion: 0.14
Nodes (15): Task 4: Kontrollü bozulma düzeneği (PB-21), catalog_sha256(), corruption_asset_id(), corruption_run(), CorruptionKind, CorruptionRole, CorruptionSpec, dev_conditions() (+7 more)

### Community 77 - "preprocess.py"
Cohesion: 0.18
Nodes (16): Task 10: Eylem kataloğu sözleşmesi ve katalog v1 (PB-23, ikinci kısım), augment_train(), _flatfield_background(), normalize_illumination(), preprocess_eval(), preprocess_train(), PreprocessConfig, _scale() (+8 more)

### Community 78 - "sha256_file"
Cohesion: 0.18
Nodes (13): Bilgi grafiği (graphify), Task 2: MVTec AD alımı (PB-10, FR-01), Task 3: Bütünlük doğrulaması ve karantina (PB-11, FR-02, AC-02), _check_mask(), _decode(), _issue(), validate_index(), ValidationResult (+5 more)

### Community 79 - "numpy"
Cohesion: 0.23
Nodes (13): _area_up_to(), aupro(), _pairs(), pixel_auroc(), pro_curve(), to_eval_resolution(), _condition_metrics(), test_aupro_extremes() (+5 more)

### Community 80 - "image_auroc"
Cohesion: 0.19
Nodes (12): BootstrapCI, group_bootstrap(), macro_group_bootstrap(), _Part, _part(), image_auroc(), _data(), test_bootstrap_is_deterministic_and_brackets_estimate() (+4 more)

### Community 81 - "split_lock.py"
Cohesion: 0.18
Nodes (10): Task 5: Grup bazlı split, kilitleme ve araştırma görünümü (PB-13, FR-14), _final_root(), final_split_path(), load_full_split(), load_research_split(), lock_split(), LockedSplit, research_split_path() (+2 more)

### Community 82 - "pil"
Cohesion: 0.18
Nodes (11): _ingest(), test_ingest_is_idempotent(), test_ingest_registers_images_masks_and_annotations(), test_license_must_be_present_and_expected(), test_undecodable_file_is_indexed_but_not_registered(), test_unknown_category_is_rejected(), store(), _index() (+3 more)

### Community 83 - "EventLog"
Cohesion: 0.20
Nodes (7): Event, EventLog, make_event(), test_append_and_read_roundtrip(), test_event_type_must_be_dotted_lowercase(), test_missing_log_reads_empty(), test_torn_final_line_is_ignored_but_mid_file_corruption_fails()

### Community 84 - "Dosya haritası"
Cohesion: 0.18
Nodes (14): Dosya haritası, Task 14: Colab koşusu, DEC-003 ve sprint kapanışı (PO aksiyonu + belge), Task 1: Kaynak kullanımı sözleşmesi ve kaynak ölçer (PB-20), Task 2: Görüntü ve piksel metrikleri (PB-19, birinci kısım), Task 3: Grup düzeyi bootstrap (PB-19, ikinci kısım), Task 5: Kalite ölçümleri, kalite profili ve drift özeti (PB-22), Task 8: Klasik referans (PB-41), Task 9: Veri eylemleri için ön işleme (PB-23, birinci kısım) (+6 more)

### Community 85 - "Karar"
Cohesion: 0.12
Nodes (15): 10. Judge (değerlendirme ve doğrulama ajanı), 1. MCP (Model Context Protocol), 2. A2A (ajanlar arası iletişim), 3. LLM orkestrasyonu, 4. RAG, 5. CAG (önbellek destekli üretim), 6. Sözleşmeler, 7. Sertifika ve güvenlik (Zero-Trust) (+7 more)

### Community 86 - "pytest"
Cohesion: 0.18
Nodes (8): test_experiment_config_is_frozen(), test_ontology_is_only_a_keyword_candidate(), test_scan_counts_images_defects_and_masks(), test_scan_rejects_root_without_categories(), test_apply_records_lineage(), test_mask_roundtrip_keeps_defect_location(), test_pad_info_preserves_aspect_ratio(), test_point_mapping_inverts_forward_transform()

### Community 87 - "ingest_mvtec.py"
Cohesion: 0.23
Nodes (6): _image_info(), ingest_mvtec(), IngestResult, _iter_images(), read_license_id(), Annotation

### Community 88 - "Global Constraints"
Cohesion: 0.19
Nodes (7): Global Constraints, Task 10: Sprint kapanış doğrulaması ve graphify, Task 4: İçerik hash'leme ve atomik manifest (PB-04), Task 5: Append-only olay günlüğü ve SQLite metadata deposu (PB-05), Task 9: Tez protokol ve karar belgeleri (PB-09), AdaptError, IdempotencyConflict

### Community 89 - "freeze_from_pilot"
Cohesion: 0.19
Nodes (7): for_families(), freeze_from_pilot(), upper_costs_from_pilot(), _small_catalog(), test_freeze_for_search_family_drops_other_family_model_actions(), test_run_pilot_measures_every_run_and_resumes(), test_upper_costs_take_worst_family_and_freeze_catalog()

### Community 90 - "test_split_guard.py"
Cohesion: 0.15
Nodes (6): research(), test_research_profile_cannot_list_final_test(), test_research_profile_cannot_resolve_final_asset(), test_research_profile_reads_development_splits(), test_string_split_value_is_also_guarded(), test_unknown_asset_is_treated_as_violation()

### Community 91 - "test_split_lock.py"
Cohesion: 0.17
Nodes (5): test_lock_is_idempotent_and_full_split_verifies_commitment(), test_lock_requires_final_root(), test_research_side_never_contains_final_ids(), test_json_bytes_is_canonical_and_newline_terminated(), test_write_bytes_atomic_is_idempotent_and_conflict_safe()

### Community 92 - "data.py"
Cohesion: 0.38
Nodes (7): Task 2: Domain temel tipleri, enum'lar ve hata kodları (PB-02), AnnotationStatus, AssetType, DefectLabel, Disposition, TopLabel, test_label_and_split_vocabularies_match_needs()

### Community 93 - "quality_profile.py"
Cohesion: 0.26
Nodes (6): _q05(), _q95(), quality_profile(), quality_table(), quality_work(), test_quality_profile_summarizes_per_group_and_feature()

### Community 94 - "test_domain_base.py"
Cohesion: 0.27
Nodes (9): ErrorCode, _Probe, test_adapt_error_serializes_structured_payload(), test_aware_datetime_is_normalized_to_utc(), test_domain_model_forbids_extra_fields_and_is_frozen(), test_error_codes_match_needs_section_17(), test_identifier_rejects_unsafe_values(), test_naive_datetime_is_rejected() (+1 more)

### Community 95 - "split.py"
Cohesion: 0.25
Nodes (4): allocate_counts(), build_split(), SplitResult, _stratum_rng()

### Community 96 - "test_split.py"
Cohesion: 0.29
Nodes (6): _build(), _fixture(), test_allocate_counts_largest_remainder(), test_split_is_deterministic_and_seed_sensitive(), test_split_respects_groups_strata_and_exclusions(), test_train_must_be_normal_only()

### Community 97 - "test_corruptions.py"
Cohesion: 0.36
Nodes (7): apply_corruption(), _gray(), test_blur_and_resolution_remove_detail_monotonically(), test_corruptions_preserve_shape_dtype_and_are_deterministic(), test_lighting_ramp_darkens_left_more_and_grows_with_severity(), test_resolution_is_noop_when_image_is_already_smaller(), _textured()

### Community 98 - "test_metrics.py"
Cohesion: 0.20
Nodes (5): test_auroc_hand_computed_examples(), test_auroc_matches_pairwise_definition_on_random_data(), test_auroc_undefined_for_single_class(), test_average_precision_matches_hand_computed_and_sklearn(), test_threshold_metrics_reports_counts_and_rates()

### Community 99 - "test_pipeline.py"
Cohesion: 0.33
Nodes (4): _config(), test_bundle_excludes_final_test_and_verifies(), test_derived_research_files_never_contain_final_ids(), test_prepare_end_to_end_and_idempotent()

### Community 100 - "ADR-010 — EfficientAD eğitim döngüsü, quantile kaynağı ve harici varlıklar"
Cohesion: 0.25
Nodes (6): ADR-010 — EfficientAD eğitim döngüsü, quantile kaynağı ve harici varlıklar, Bağlam, Güncelleme (2026-11-12, DEC-003), Karar, Reddedilen alternatifler, Sonuçlar

### Community 101 - "DEC-003 — Eylem kataloğu, EfficientAD adım sayısı, bütçe, toleranslar ve matris kapsamı"
Cohesion: 0.25
Nodes (8): 1. EfficientAD adım sayısı: 10 000, 2. Bütçe birimi ve bütçe, 3. Eylem kataloğu `actions_v1` (dondurulmuş), 4. Matris kapsamı, 5. Kabul ve durma toleransları (protokol §4), 6. Token bütçesi: ertelendi (S4), DEC-003 — Eylem kataloğu, EfficientAD adım sayısı, bütçe, toleranslar ve matris kapsamı, Etkilenen belgeler

### Community 102 - "time_callable"
Cohesion: 0.29
Nodes (4): Task 8: Ortam yakalama, zamanlama ölçümü ve Colab pilot notebook'u (PB-08), time_callable(), test_time_callable_rejects_invalid_counts(), test_time_callable_uses_only_measured_iterations()

### Community 104 - "test_actions.py"
Cohesion: 0.36
Nodes (4): _m(), test_action_spec_enforces_family_rules(), test_catalog_requires_unique_ids_and_single_stop(), test_upper_cost_uses_budget_keys()

### Community 105 - "test_experiment.py"
Cohesion: 0.25
Nodes (4): test_failed_run_is_recorded_with_its_cost(), test_image_files_lists_images_case_insensitively(), test_patchcore_run_reports_localization_and_threshold_transfer(), test_run_or_resume_skips_completed_runs()

### Community 106 - "Sprint 1 Planning — Temel Altyapı"
Cohesion: 0.29
Nodes (5): Product Owner aksiyonları (sprint içinde), Riskler, Sprint 1 Planning — Temel Altyapı, Sprint backlog, Sprint 1 — Temel Altyapı Implementation Plan

### Community 107 - "Sprint 2 Review — Veri Pipeline'ı ve PatchCore Baseline"
Cohesion: 0.29
Nodes (7): Baseline sonucu (yalnız `dev_search`, geliştirme amaçlı), Demo, Gerçek veri, Kalite ölçümleri, Plandan sapmalar, Sprint 2 Review — Veri Pipeline'ı ve PatchCore Baseline, Sprint 3'e devredilenler

## Knowledge Gaps
- **1 isolated node(s):** `adapt-vision`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 472 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **26 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi` connect `ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi` to `6. Veri mühendisliği ve lineage`, `19. Teknoloji kararları ve repo yapısı`, `11. D-BADE algoritması`, `12. Deney, baseline ve ablation protokolü`, `24. Kabul ölçütleri ve teslim paketi`, `4. Kullanıcılar ve uçtan uca senaryolar`, `5. Veri stratejisi ve etiketleme`, `7. CV, DL ve ML bileşenleri`, `8. Sensör füzyonu ve bakım karar desteği`, `9. Sistem mimarisi`, `10. Ajanlar ve dinamik orkestrasyon`, `16. Veri modelleri ve sözleşmeler`, `README.md`, `2. Kapsam, öncelikler ve sınırlar`?**
  _High betweenness centrality (0.096) - this node is a cross-community bridge._
- **Are the 47 inferred relationships involving `Dosya haritası` (e.g. with `drift_summary()` and `DriftConfig`) actually correct?**
  _`Dosya haritası` has 47 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adapt-vision` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `MetadataStore` be split into smaller, more focused modules?**
  _Cohesion score 0.1354723707664884 - nodes in this community are weakly interconnected._
- **Why does `16.1. Temel varlıklar` connect `16. Veri modelleri ve sözleşmeler` to `MetadataStore`, `transforms.py`, `pipeline.py`, `sha256_file`, `split_lock.py`, `ingest_mvtec.py`?**
  _High betweenness centrality (0.090) - this node is a cross-community bridge._
- **Are the 7 inferred relationships involving `DomainModel` (e.g. with `Bilgi grafiği (graphify, commit `539dc26`)` and `Bilgi grafiği (graphify)`) actually correct?**
  _`DomainModel` has 7 INFERRED edges - model-reasoned connections that need verification._
- **Should `bundle.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09487179487179487 - nodes in this community are weakly interconnected._