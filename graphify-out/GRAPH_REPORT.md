# Graph Report - ADAPT-Vision AI  (2026-11-10)

## Corpus Check
- 106 files · ~49,957 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 2, .ipynb 2, .example 1)

## Summary
- 756 nodes · 1590 edges · 73 communities (49 shown, 24 thin omitted)
- Extraction: 85% EXTRACTED · 15% INFERRED · 0% AMBIGUOUS · INFERRED: 232 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `efceb344`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- DomainModel
- capture_environment
- manifest.py
- data.py
- Deney Protokolü — v0 (TASLAK, dondurulmadı)
- Settings
- benchmark.py
- pytest
- events.py
- ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi
- test_import_boundaries.py
- Dosya haritası
- ADR-001 — PatchCore ve EfficientAD için Anomalib, kendi adapter arayüzümüzün arkasında
- ADR-002 — Ajan orkestrasyonu için açık deterministik durum makinesi
- ADR-005 — LLM erişimi adapter üzerinden; kural tabanlı fallback zorunlu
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
- test_dedup.py
- image_auroc
- json
- baseline_cmd
- PatchCoreAdapter
- pandas
- patchcore.py
- cli.py
- test_patchcore_adapter.py
- baseline.py
- test_cli.py
- ADAPT-Vision AI — Uygulama Tasarımı (Spec)
- dedup_stats_cmd
- run_baseline
- Sprint 2 Planning — Veri Pipeline'ı ve PatchCore Baseline
- Veri Kartı
- Literatür Matrisi
- README.md
- Sprint 1 Review — Temel Altyapı
- ADR-003 — Ağır işler Colab/Kaggle GPU'da, kod ve testler yerelde
- DEC-001 — Ana deney kategorilerinin seçimi
- DEC-002 — Split oranları ve yakın tekrar eşiği
- Sprint 1 Retrospektif
- ADAPT-Vision AI
- Veri hazırlık raporu — split_mvtec3_v1

## God Nodes (most connected - your core abstractions)
1. `MetadataStore` - 41 edges
2. `DomainModel` - 34 edges
3. `ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi` - 28 edges
4. `run_baseline()` - 27 edges
5. `Settings` - 25 edges
6. `Dosya haritası` - 20 edges
7. `capture_environment()` - 18 edges
8. `PatchCoreAdapter` - 16 edges
9. `Asset` - 15 edges
10. `EventLog` - 15 edges

## Surprising Connections (you probably didn't know these)
- `3. Veri akışı` --references--> `TransformRun`  [INFERRED]
  docs/superpowers/specs/2026-11-10-adapt-vision-design.md → src/adapt_vision/domain/data.py
- `2. Veri rejimi ve bölme kuralları (needs §5.3)` --references--> `SplitVersion`  [INFERRED]
  docs/protocol.md → src/adapt_vision/domain/data.py
- `Risk Kaydı` --references--> `Settings`  [INFERRED]
  docs/risk_register.md → src/adapt_vision/config.py
- `Global Constraints` --references--> `content_id()`  [INFERRED]
  docs/superpowers/plans/2026-11-10-sprint-2-data-pipeline-baseline.md → src/adapt_vision/storage/hashing.py
- `Task 7: Uçtan uca hazırlık, araştırma paketi ve CLI (gerçek veriyle)` --references--> `ArtifactMismatch`  [INFERRED]
  docs/superpowers/plans/2026-11-10-sprint-2-data-pipeline-baseline.md → src/adapt_vision/domain/errors.py

## Import Cycles
- None detected.

## Communities (73 total, 24 thin omitted)

### Community 0 - "DomainModel"
Cohesion: 0.08
Nodes (27): Bilgi grafiği (graphify, commit `539dc26`), Task 3: Veri varlıkları ve JSON Schema sözleşmeleri (PB-03), Task 5: Append-only olay günlüğü ve SQLite metadata deposu (PB-05), 16.1. Temel varlıklar, DomainModel, Annotation, Asset, DatasetVersion (+19 more)

### Community 1 - "capture_environment"
Cohesion: 0.28
Nodes (5): capture_environment(), _git(), _git_info(), _package_versions(), _torch_info()

### Community 2 - "manifest.py"
Cohesion: 0.07
Nodes (33): Task 4: İçerik hash'leme ve atomik manifest (PB-04), Task 1: Atomik yazım, depo genişletmesi ve yeni sözleşmeler, Task 2: MVTec AD alımı (PB-10, FR-01), ArtifactMismatch, IdempotencyConflict, json_bytes(), write_bytes_atomic(), canonical_json() (+25 more)

### Community 3 - "data.py"
Cohesion: 0.07
Nodes (33): Product Owner aksiyonları (sprint içinde), Riskler, Sprint 1 Planning — Temel Altyapı, Sprint backlog, Global Constraints, Sprint 1 — Temel Altyapı Implementation Plan, Task 10: Sprint kapanış doğrulaması ve graphify, Task 2: Domain temel tipleri, enum'lar ve hata kodları (PB-02) (+25 more)

### Community 4 - "Deney Protokolü — v0 (TASLAK, dondurulmadı)"
Cohesion: 0.22
Nodes (9): 1. Araştırma soruları ve hipotezler (needs §3), 2. Veri rejimi ve bölme kuralları (needs §5.3), 3. Metrikler (needs §11.2, §13), 4. D-BADE kabul ve durma (needs §11.4) — önerilen, pilot sonrası dondurulacak, 5. Deney matrisi (needs §12), 6. Ablation (needs §12.3), 7. İstatistik planı (needs §13), 8. Dondurma ve final değerlendirme (needs §12.4) (+1 more)

### Community 5 - "Settings"
Cohesion: 0.12
Nodes (15): ADR-004 — Veri ve artefakt kökü git ve bulut senkronizasyonu dışında, Bağlam, Karar, Sonuçlar, Task 1: Proje iskeleti ve çalışma zamanı ayarları (PB-01), ConfigError, is_cloud_synced(), _nested() (+7 more)

### Community 6 - "benchmark.py"
Cohesion: 0.24
Nodes (5): Task 8: Ortam yakalama, zamanlama ölçümü ve Colab pilot notebook'u (PB-08), time_callable(), TimingResult, test_time_callable_rejects_invalid_counts(), test_time_callable_uses_only_measured_iterations()

### Community 7 - "pytest"
Cohesion: 0.05
Nodes (39): SplitAssignment, _config(), test_bundle_excludes_final_test_and_verifies(), test_derived_research_files_never_contain_final_ids(), test_prepare_end_to_end_and_idempotent(), research(), test_research_profile_cannot_list_final_test(), test_research_profile_cannot_resolve_final_asset() (+31 more)

### Community 8 - "events.py"
Cohesion: 0.20
Nodes (7): Event, EventLog, make_event(), test_append_and_read_roundtrip(), test_event_type_must_be_dotted_lowercase(), test_missing_log_reads_empty(), test_torn_final_line_is_ignored_but_mid_file_corruption_fails()

### Community 9 - "ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi"
Cohesion: 0.12
Nodes (17): 13. Metrikler ve istatistiksel analiz, 14. Fonksiyonel gereksinimler, 15. Fonksiyonel olmayan gereksinimler, 17. Arayüzler ve araç sözleşmeleri, 18. Kullanıcı arayüzü, 1. Amaç ve problem tanımı, 20. Güvenlik ve kontrollü otomasyon, 21. Test ve doğrulama planı (+9 more)

### Community 10 - "test_import_boundaries.py"
Cohesion: 0.39
Nodes (5): imported_modules(), _is_forbidden(), _package_of(), test_only_evaluation_package_imports_final_evaluator(), test_scanner_detects_absolute_and_relative_forms()

### Community 11 - "Dosya haritası"
Cohesion: 0.06
Nodes (19): Product Backlog — ADAPT-Vision AI, Dosya haritası, Global Constraints, Sprint 2 — Veri Pipeline'ı ve PatchCore Baseline Implementation Plan, Task 10: Colab baseline koşusu (PB-16), Task 11: LLM sağlayıcı kararı (PB-17, ADR-009), Task 12: Sprint kapanışı, Task 4: Tekrar tespiti ve gruplama (PB-12, FR-03) (+11 more)

### Community 12 - "ADR-001 — PatchCore ve EfficientAD için Anomalib, kendi adapter arayüzümüzün arkasında"
Cohesion: 0.33
Nodes (5): ADR-001 — PatchCore ve EfficientAD için Anomalib, kendi adapter arayüzümüzün arkasında, Bağlam, Karar, Reddedilen alternatifler, Sonuçlar

### Community 13 - "ADR-002 — Ajan orkestrasyonu için açık deterministik durum makinesi"
Cohesion: 0.33
Nodes (5): ADR-002 — Ajan orkestrasyonu için açık deterministik durum makinesi, Bağlam, Karar, Reddedilen alternatifler, Sonuçlar

### Community 14 - "ADR-005 — LLM erişimi adapter üzerinden; kural tabanlı fallback zorunlu"
Cohesion: 0.22
Nodes (7): ADR-005 — LLM erişimi adapter üzerinden; kural tabanlı fallback zorunlu, Açık karar (Sprint 2) → kapatıldı, Bağlam, Karar, ADR-009 — LLM sağlayıcısı, rol katmanları ve veri paylaşım profili, Karar, Sonuçlar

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

### Community 43 - "test_dedup.py"
Cohesion: 0.08
Nodes (18): mvtec_root(), mvtec_settings(), make_mvtec_tree(), smooth_rgb(), write_mask(), write_png(), write_rgb(), dup_tree() (+10 more)

### Community 44 - "image_auroc"
Cohesion: 0.21
Nodes (8): confusion_at(), image_auroc(), threshold_max_f1(), _validate(), test_auroc_hand_computed_examples(), test_auroc_matches_pairwise_definition_on_random_data(), test_auroc_undefined_for_single_class(), test_threshold_and_confusion()

### Community 45 - "json"
Cohesion: 0.17
Nodes (5): export_json_schemas(), test_committed_schema_matches_model(), test_export_writes_one_file_per_model(), test_environment_has_reproducibility_fields(), test_environment_never_captures_env_var_values()

### Community 46 - "baseline_cmd"
Cohesion: 0.26
Nodes (4): baseline_cmd(), bundle_cmd(), env_cmd(), scan_mvtec_cmd()

### Community 47 - "PatchCoreAdapter"
Cohesion: 0.24
Nodes (3): FitReport, ModelOutput, PatchCoreAdapter

### Community 48 - "pandas"
Cohesion: 0.21
Nodes (4): error_profile(), contents(), test_baseline_writes_traceable_outputs(), test_error_profile_counts_fp_fn_per_subgroup()

### Community 49 - "patchcore.py"
Cohesion: 0.17
Nodes (3): PatchCoreConfig, _resolve_device(), _seed_everything()

### Community 51 - "test_patchcore_adapter.py"
Cohesion: 0.36
Nodes (6): _defect(), fitted(), _normal(), test_defect_scores_higher_and_map_is_in_original_coordinates(), test_predict_before_fit_fails(), test_save_load_roundtrip_and_determinism()

### Community 53 - "test_cli.py"
Cohesion: 0.22
Nodes (3): parse_thresholds(), test_env_command_writes_json(), test_parse_thresholds()

### Community 54 - "ADAPT-Vision AI — Uygulama Tasarımı (Spec)"
Cohesion: 0.25
Nodes (8): 1. Mimari kararlar (ADR özeti), 2. Modül sınırları, 3. Veri akışı, 4. Hata yönetimi, 5. Test stratejisi, 6. Scrum çerçevesi, 7. Kapsam dışı (YAGNI), ADAPT-Vision AI — Uygulama Tasarımı (Spec)

### Community 57 - "Sprint 2 Planning — Veri Pipeline'ı ve PatchCore Baseline"
Cohesion: 0.29
Nodes (5): Girdiler (Sprint 1'den), Product Owner aksiyonları, Riskler, Sprint 2 Planning — Veri Pipeline'ı ve PatchCore Baseline, Sprint backlog

### Community 58 - "Veri Kartı"
Cohesion: 0.33
Nodes (6): 1. Kaynak envanteri, 2. MVTec AD yapısı (beklenen), 3. Hedef kusur kapsam matrisi (needs §5.1), 4. Kategori seçim kuralı (sonuç görülmeden, önceden kayıtlı), 5. Bilinen sınırlılıklar, Veri Kartı

### Community 59 - "Literatür Matrisi"
Cohesion: 0.33
Nodes (5): A. Veri setleri ve modeller (needs §26'da kontrol edilmiş kaynaklar), B. Karşılaştırma ekseni — tarama kuyruğu, C. Özgünlük sınırı (taslak), Literatür Matrisi, Sütun tanımları

### Community 61 - "Sprint 1 Review — Temel Altyapı"
Cohesion: 0.33
Nodes (6): Açık PO aksiyonları (çıkış kapısı için), Demo, Kalite ölçümleri, Plandan sapmalar, Sprint 1 Review — Temel Altyapı, Tamamlanan backlog maddeleri

### Community 63 - "ADR-003 — Ağır işler Colab/Kaggle GPU'da, kod ve testler yerelde"
Cohesion: 0.40
Nodes (4): ADR-003 — Ağır işler Colab/Kaggle GPU'da, kod ve testler yerelde, Bağlam, Karar, Sonuçlar

### Community 64 - "DEC-001 — Ana deney kategorilerinin seçimi"
Cohesion: 0.40
Nodes (5): DEC-001 — Ana deney kategorilerinin seçimi, Kapsam sonucu (veri kartı §3 güncellemesi), Karar, Sınırlılıklar, Önceden kayıtlı kuralın uygulanması (veri kartı §4)

### Community 65 - "DEC-002 — Split oranları ve yakın tekrar eşiği"
Cohesion: 0.40
Nodes (4): 1. Split oranları, 2. Yakın tekrar eşiği, 3. Sınırlılıklar (tezde raporlanacak), DEC-002 — Split oranları ve yakın tekrar eşiği

### Community 66 - "Sprint 1 Retrospektif"
Cohesion: 0.40
Nodes (4): İyi giden, İyileştirilecek, Sprint 1 Retrospektif, Sprint 2 için aksiyonlar

### Community 67 - "ADAPT-Vision AI"
Cohesion: 0.40
Nodes (5): ADAPT-Vision AI, Depo yapısı, Hızlı başlangıç, Proje yönetimi (Scrum), Temel belgeler

### Community 68 - "Veri hazırlık raporu — split_mvtec3_v1"
Cohesion: 0.50
Nodes (3): Araştırma bölmeleri (final_test hariç), En yakın komşu dHash mesafesi (final test hariç, kategori bazında), Veri hazırlık raporu — split_mvtec3_v1

## Knowledge Gaps
- **1 isolated node(s):** `adapt-vision`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 297 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **24 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi` connect `ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi` to `19. Teknoloji kararları ve repo yapısı`, `11. D-BADE algoritması`, `12. Deney, baseline ve ablation protokolü`, `24. Kabul ölçütleri ve teslim paketi`, `4. Kullanıcılar ve uçtan uca senaryolar`, `5. Veri stratejisi ve etiketleme`, `7. CV, DL ve ML bileşenleri`, `8. Sensör füzyonu ve bakım karar desteği`, `9. Sistem mimarisi`, `10. Ajanlar ve dinamik orkestrasyon`, `16. Veri modelleri ve sözleşmeler`, `README.md`, `2. Kapsam, öncelikler ve sınırlar`?**
  _High betweenness centrality (0.138) - this node is a cross-community bridge._
- **Are the 17 inferred relationships involving `MetadataStore` (e.g. with `Bilgi grafiği (graphify, commit `539dc26`)` and `Task 2: MVTec AD alımı (PB-10, FR-01)`) actually correct?**
  _`MetadataStore` has 17 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adapt-vision` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `DomainModel` be split into smaller, more focused modules?**
  _Cohesion score 0.08173076923076923 - nodes in this community are weakly interconnected._
- **Why does `16.1. Temel varlıklar` connect `DomainModel` to `16. Veri modelleri ve sözleşmeler`, `data.py`?**
  _High betweenness centrality (0.124) - this node is a cross-community bridge._
- **Are the 6 inferred relationships involving `DomainModel` (e.g. with `Bilgi grafiği (graphify, commit `539dc26`)` and `Task 2: Domain temel tipleri, enum'lar ve hata kodları (PB-02)`) actually correct?**
  _`DomainModel` has 6 INFERRED edges - model-reasoned connections that need verification._
- **Should `manifest.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06558118498417007 - nodes in this community are weakly interconnected._