# Graph Report - ADAPT-Vision AI  (2026-11-10)

## Corpus Check
- 69 files · ~29,362 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 5 file(s) not represented in the graph (top: (none) 2, .example 1, .ipynb 1)

## Summary
- 474 nodes · 890 edges · 43 communities (29 shown, 14 thin omitted)
- Extraction: 85% EXTRACTED · 15% INFERRED · 0% AMBIGUOUS · INFERRED: 134 edges (avg confidence: 0.94)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `539dc261`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- DomainModel
- json
- manifest.py
- pytest
- Deney Protokolü — v0 (TASLAK, dondurulmadı)
- Settings
- base.py
- errors.py
- events.py
- ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi
- test_import_boundaries.py
- Sprint 1 Planning — Temel Altyapı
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

## God Nodes (most connected - your core abstractions)
1. `DomainModel` - 28 edges
2. `ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi` - 28 edges
3. `Settings` - 18 edges
4. `MetadataStore` - 18 edges
5. `Split` - 15 edges
6. `Asset` - 14 edges
7. `capture_environment()` - 14 edges
8. `SplitVersion` - 12 edges
9. `IdempotencyConflict` - 12 edges
10. `write_manifest_atomic()` - 12 edges

## Surprising Connections (you probably didn't know these)
- `Risk Kaydı` --references--> `Settings`  [INFERRED]
  docs/risk_register.md → src/adapt_vision/config.py
- `3. Veri akışı` --references--> `TransformRun`  [INFERRED]
  docs/superpowers/specs/2026-11-10-adapt-vision-design.md → src/adapt_vision/domain/data.py
- `2. Veri rejimi ve bölme kuralları (needs §5.3)` --references--> `SplitVersion`  [INFERRED]
  docs/protocol.md → src/adapt_vision/domain/data.py
- `Task 2: Domain temel tipleri, enum'lar ve hata kodları (PB-02)` --references--> `DomainModel`  [INFERRED]
  docs/superpowers/plans/2026-11-10-sprint-1-foundation.md → src/adapt_vision/domain/base.py
- `Task 4: İçerik hash'leme ve atomik manifest (PB-04)` --references--> `DomainModel`  [INFERRED]
  docs/superpowers/plans/2026-11-10-sprint-1-foundation.md → src/adapt_vision/domain/base.py

## Import Cycles
- None detected.

## Communities (43 total, 14 thin omitted)

### Community 0 - "DomainModel"
Cohesion: 0.08
Nodes (22): Global Constraints, Task 10: Sprint kapanış doğrulaması ve graphify, Task 3: Veri varlıkları ve JSON Schema sözleşmeleri (PB-03), Task 5: Append-only olay günlüğü ve SQLite metadata deposu (PB-05), Task 6: SplitGuard ve modül import sınırı (PB-06), Task 9: Tez protokol ve karar belgeleri (PB-09), 16.1. Temel varlıklar, DomainModel (+14 more)

### Community 1 - "json"
Cohesion: 0.06
Nodes (18): ADR-003 — Ağır işler Colab/Kaggle GPU'da, kod ve testler yerelde, Bağlam, Karar, Sonuçlar, export_json_schemas(), capture_environment(), _git(), _git_info() (+10 more)

### Community 2 - "manifest.py"
Cohesion: 0.09
Nodes (26): Task 4: İçerik hash'leme ve atomik manifest (PB-04), ArtifactMismatch, IdempotencyConflict, canonical_json(), content_id(), sha256_bytes(), sha256_file(), sha256_json() (+18 more)

### Community 3 - "pytest"
Cohesion: 0.11
Nodes (31): Task 2: Domain temel tipleri, enum'lar ve hata kodları (PB-02), SplitAssignment, AnnotationStatus, AssetType, DefectLabel, Disposition, Severity, Split (+23 more)

### Community 4 - "Deney Protokolü — v0 (TASLAK, dondurulmadı)"
Cohesion: 0.05
Nodes (35): 1. Kaynak envanteri, 2. MVTec AD yapısı (beklenen), 3. Hedef kusur kapsam matrisi (needs §5.1), 4. Kategori seçim kuralı (sonuç görülmeden, önceden kayıtlı), 5. Bilinen sınırlılıklar, Veri Kartı, A. Veri setleri ve modeller (needs §26'da kontrol edilmiş kaynaklar), B. Karşılaştırma ekseni — tarama kuyruğu (+27 more)

### Community 5 - "Settings"
Cohesion: 0.12
Nodes (14): ADR-004 — Veri ve artefakt kökü git ve bulut senkronizasyonu dışında, Bağlam, Karar, Sonuçlar, Task 1: Proje iskeleti ve çalışma zamanı ayarları (PB-01), ConfigError, is_cloud_synced(), _nested() (+6 more)

### Community 6 - "base.py"
Cohesion: 0.10
Nodes (10): Task 7: MVTec AD kapsam tarayıcısı ve CLI (PB-07), Task 8: Ortam yakalama, zamanlama ölçümü ve Colab pilot notebook'u (PB-08), _to_utc(), time_callable(), TimingResult, mvtec_root(), make_mvtec_tree(), write_png() (+2 more)

### Community 7 - "errors.py"
Cohesion: 0.11
Nodes (10): AdaptError, ErrorCode, SplitViolation, research(), test_evaluator_profile_reads_final_test(), test_research_profile_cannot_list_final_test(), test_research_profile_cannot_resolve_final_asset(), test_research_profile_reads_development_splits() (+2 more)

### Community 8 - "events.py"
Cohesion: 0.18
Nodes (7): Event, EventLog, make_event(), test_append_and_read_roundtrip(), test_event_type_must_be_dotted_lowercase(), test_missing_log_reads_empty(), test_torn_final_line_is_ignored_but_mid_file_corruption_fails()

### Community 9 - "ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi"
Cohesion: 0.12
Nodes (17): 13. Metrikler ve istatistiksel analiz, 14. Fonksiyonel gereksinimler, 15. Fonksiyonel olmayan gereksinimler, 17. Arayüzler ve araç sözleşmeleri, 18. Kullanıcı arayüzü, 1. Amaç ve problem tanımı, 20. Güvenlik ve kontrollü otomasyon, 21. Test ve doğrulama planı (+9 more)

### Community 10 - "test_import_boundaries.py"
Cohesion: 0.39
Nodes (5): imported_modules(), _is_forbidden(), _package_of(), test_only_evaluation_package_imports_final_evaluator(), test_scanner_detects_absolute_and_relative_forms()

### Community 11 - "Sprint 1 Planning — Temel Altyapı"
Cohesion: 0.29
Nodes (5): Product Owner aksiyonları (sprint içinde), Riskler, Sprint 1 Planning — Temel Altyapı, Sprint backlog, Sprint 1 — Temel Altyapı Implementation Plan

### Community 12 - "ADR-001 — PatchCore ve EfficientAD için Anomalib, kendi adapter arayüzümüzün arkasında"
Cohesion: 0.33
Nodes (5): ADR-001 — PatchCore ve EfficientAD için Anomalib, kendi adapter arayüzümüzün arkasında, Bağlam, Karar, Reddedilen alternatifler, Sonuçlar

### Community 13 - "ADR-002 — Ajan orkestrasyonu için açık deterministik durum makinesi"
Cohesion: 0.33
Nodes (5): ADR-002 — Ajan orkestrasyonu için açık deterministik durum makinesi, Bağlam, Karar, Reddedilen alternatifler, Sonuçlar

### Community 14 - "ADR-005 — LLM erişimi adapter üzerinden; kural tabanlı fallback zorunlu"
Cohesion: 0.40
Nodes (4): ADR-005 — LLM erişimi adapter üzerinden; kural tabanlı fallback zorunlu, Açık karar (Sprint 2), Bağlam, Karar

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

## Knowledge Gaps
- **1 isolated node(s):** `adapt-vision`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 197 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **14 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi` connect `ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi` to `Deney Protokolü — v0 (TASLAK, dondurulmadı)`, `11. D-BADE algoritması`, `12. Deney, baseline ve ablation protokolü`, `24. Kabul ölçütleri ve teslim paketi`, `4. Kullanıcılar ve uçtan uca senaryolar`, `5. Veri stratejisi ve etiketleme`, `7. CV, DL ve ML bileşenleri`, `8. Sensör füzyonu ve bakım karar desteği`, `9. Sistem mimarisi`, `10. Ajanlar ve dinamik orkestrasyon`, `16. Veri modelleri ve sözleşmeler`, `19. Teknoloji kararları ve repo yapısı`, `2. Kapsam, öncelikler ve sınırlar`?**
  _High betweenness centrality (0.219) - this node is a cross-community bridge._
- **Are the 6 inferred relationships involving `DomainModel` (e.g. with `Task 2: Domain temel tipleri, enum'lar ve hata kodları (PB-02)` and `Task 3: Veri varlıkları ve JSON Schema sözleşmeleri (PB-03)`) actually correct?**
  _`DomainModel` has 6 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adapt-vision` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `DomainModel` be split into smaller, more focused modules?**
  _Cohesion score 0.07792207792207792 - nodes in this community are weakly interconnected._
- **Why does `16.1. Temel varlıklar` connect `DomainModel` to `16. Veri modelleri ve sözleşmeler`?**
  _High betweenness centrality (0.180) - this node is a cross-community bridge._
- **Are the 7 inferred relationships involving `Settings` (e.g. with `Risk Kaydı` and `Task 1: Proje iskeleti ve çalışma zamanı ayarları (PB-01)`) actually correct?**
  _`Settings` has 7 INFERRED edges - model-reasoned connections that need verification._
- **Should `json` be split into smaller, more focused modules?**
  _Cohesion score 0.0611764705882353 - nodes in this community are weakly interconnected._