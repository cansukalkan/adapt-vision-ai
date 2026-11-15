# Graph Report - ADAPT-Vision AI  (2026-11-15)

## Corpus Check
- 76 files · ~169,107 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 7 file(s) not represented in the graph (top: (none) 2, .example 1, .ini 1)

## Summary
- 693 nodes · 1341 edges · 56 communities (49 shown, 7 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 82 edges (avg confidence: 0.94)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `cfe33a29`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- commands.py
- main.ts
- db
- api.py
- repositories.py
- cli.py
- package.json
- AppError
- roles.py
- ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi
- test_api.py
- cpu_pilot.py
- models.py
- Product Backlog
- session_scope
- Dosya haritası
- compilerOptions
- db.py
- conftest.py
- sqlalchemy
- README.md
- ADAPT-Vision AI
- test_migration.py
- ADAPT-Vision AI v3 — Tasarım (sıfırdan yeniden yazım)
- 28. 3D ajan ofisi gereksinimleri
- Veri Kartı — MVTec AD
- review.md
- 30. PostgreSQL, Supabase ve Docker gereksinimleri
- Veri Kapsam Matrisi — MVTec AD
- DEC-001 — Projeyi needs.md v3.0'a göre sıfırdan yazma
- CPU Kaynak Pilotu — Sprint 1
- Sprint 1 Retrospektif
- 24. Kabul ölçütleri ve teslim paketi
- 27. Yerel çalışma ve 60 dakikalık oturum sözleşmesi
- Sprint 1 Kabul Kaydı
- Sürüm Notu — Sprint 1 (`sprint-01-demo`)
- Split Taslağı (v0) — Görüntüler hangi işe ayrıldı?
- 11. D-BADE algoritması
- 12. Deney, baseline ve ablation protokolü
- 29. Sprint sonunda demo ürün sözleşmesi
- Event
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

## God Nodes (most connected - your core abstractions)
1. `ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi` - 32 edges
2. `build_router()` - 27 edges
3. `Settings` - 25 edges
4. `session_scope()` - 19 edges
5. `AppError` - 17 edges
6. `OfficeScene` - 16 edges
7. `create_app()` - 16 edges
8. `get_settings()` - 15 edges
9. `Dosya haritası` - 15 edges
10. `MvtecRecord` - 14 edges

## Surprising Connections (you probably didn't know these)
- `Doğrulanamayanlar ve eksikler (dürüstlük notu)` --references--> `markContact()`  [INFERRED]
  releases/sprint-01/acceptance.md → frontend/src/main.ts
- `Task 1: Proje iskeleti ve ayarlar` --references--> `Settings`  [INFERRED]
  docs/superpowers/plans/2026-11-15-sprint-01-office-and-cases.md → src/adapt_vision/config.py
- `Task 7: FastAPI ve CLI` --references--> `RoleDef`  [INFERRED]
  docs/superpowers/plans/2026-11-15-sprint-01-office-and-cases.md → src/adapt_vision/office/roles.py
- `16.1. Temel varlıklar` --references--> `Source`  [INFERRED]
  needs.md → src/adapt_vision/storage/models.py
- `27.3. Kalıcı iş ve checkpoint` --references--> `last_event_seq()`  [INFERRED]
  needs.md → src/adapt_vision/storage/repositories.py

## Import Cycles
- None detected.

## Communities (56 total, 7 thin omitted)

### Community 0 - "commands.py"
Cohesion: 0.05
Nodes (55): Settings, _load_json(), make_coverage(), make_fixtures(), make_manifest(), make_split_draft(), Paths, verify() (+47 more)

### Community 1 - "main.ts"
Cohesion: 0.07
Nodes (47): api, ApiError, request(), applyEvents(), emptyEventState(), EventState, MAX_KEPT_EVENTS, applyLocationHash() (+39 more)

### Community 2 - "db"
Cohesion: 0.08
Nodes (25): name, deploy, environment, healthcheck, image, ports, restart, volumes (+17 more)

### Community 3 - "api.py"
Cohesion: 0.17
Nodes (14): AssetOut, CaseCreate, CaseOut, EventOut, EventPage, Health, OfficeState, StrictModel (+6 more)

### Community 4 - "repositories.py"
Cohesion: 0.18
Nodes (17): not_found(), create_case(), get_case(), list_cases(), _case_out(), Asset, Case, append_event() (+9 more)

### Community 5 - "cli.py"
Cohesion: 0.18
Nodes (9): get_settings(), data_coverage(), data_fixtures(), data_manifest(), data_split_draft(), data_verify(), db_seed(), db_upgrade() (+1 more)

### Community 6 - "package.json"
Cohesion: 0.11
Nodes (21): dependencies, three@0.170.0, description, devDependencies, @types/three@0.170.0, typescript@5.6.3, vite@6.0.7, vitest@2.1.8 (+13 more)

### Community 7 - "AppError"
Cohesion: 0.13
Nodes (11): Task 6: Depolar — seed, vaka ve olay, AppError, ErrorCode, asset_image(), asset_mask(), create_app(), _app_error(), _db_error() (+3 more)

### Community 8 - "roles.py"
Cohesion: 0.18
Nodes (10): derive_role_states(), Desk, _EventLike, load_roles(), RoleDef, RoleState, _event(), test_latest_event_of_a_role_sets_its_state_regardless_of_input_order() (+2 more)

### Community 9 - "ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi"
Cohesion: 0.11
Nodes (19): 13. Metrikler ve istatistiksel analiz, 14. Fonksiyonel gereksinimler, 15. Fonksiyonel olmayan gereksinimler, 17. Arayüzler ve araç sözleşmeleri, 18. Kullanıcı arayüzü, 1. Amaç ve problem tanımı, 20. Güvenlik ve kontrollü otomasyon, 21. Test ve doğrulama planı (+11 more)

### Community 10 - "test_api.py"
Cohesion: 0.14
Nodes (8): client(), _first_asset(), test_create_list_and_get_case(), test_event_cursor_returns_only_newer_events(), test_idempotent_retry_returns_200_and_conflict_returns_409(), test_image_path_outside_allowed_roots_is_refused(), test_title_defaults_when_missing(), test_unreachable_database_gives_503()

### Community 11 - "cpu_pilot.py"
Cohesion: 0.13
Nodes (3): main(), _percentile(), _summary()

### Community 12 - "models.py"
Cohesion: 0.17
Nodes (5): Base, _created(), Job, Source, WorkSession

### Community 13 - "Product Backlog"
Cohesion: 0.13
Nodes (13): Product Backlog, Sonraya kalanlar (COULD), Sprint 1 — Ofis ve vaka kayıt ürün iskeleti ✅, Sprint 2 — Yerel görsel muayene MVP, Sprint 3 — Veri sağlığı ve deney masası, Sprint 4 — Gerçek ajanlarla çalışan 3D ofis, Sprint 5 — D-BADE araştırma konsolu, Sprint 6 — Bütünleşik ürün (+5 more)

### Community 14 - "session_scope"
Cohesion: 0.21
Nodes (11): get_session(), session_scope(), seeded(), test_cases_without_key_are_independent(), test_create_case_writes_case_and_event_together(), test_events_after_cursor_respects_order_and_limit(), test_failed_event_write_rolls_back_case(), test_same_idempotency_key_and_payload_returns_existing_case() (+3 more)

### Community 15 - "Dosya haritası"
Cohesion: 0.15
Nodes (13): Dosya haritası, Global Constraints, Sprint 1 — Ofis ve Vaka Kayıt Ürün İskeleti: Uygulama Planı, Task 10: Sprint 1 kabulü ve teslim, Task 1: Proje iskeleti ve ayarlar, Task 2: Ham veri manifesti, Task 3: MVTec tarayıcı ve kapsam matrisi, Task 4: Demo fixture ve split taslağı (+5 more)

### Community 16 - "compilerOptions"
Cohesion: 0.14
Nodes (13): compilerOptions, isolatedModules, lib, module, moduleResolution, noFallthroughCasesInSwitch, noUnusedLocals, noUnusedParameters (+5 more)

### Community 18 - "conftest.py"
Cohesion: 0.22
Nodes (6): make_engine(), make_session_factory(), database_url(), engine(), session_factory(), _test_url()

### Community 19 - "sqlalchemy"
Cohesion: 0.25
Nodes (4): run_migrations_offline(), run_migrations_online(), _url(), upgrade()

### Community 20 - "README.md"
Cohesion: 0.24
Nodes (5): Adımlar, Bilinen sınırlar, Demo sonrası temizlik, Sprint 1 Demo Senaryosu (yaklaşık 7 dakika), Ön koşul (demodan önce, bir kez)

### Community 21 - "ADAPT-Vision AI"
Cohesion: 0.20
Nodes (10): ADAPT-Vision AI, Bu proje ne yapıyor? (kısaca), Her gün kullanım, Kurulum (ilk sefer), Proje yapısı, Sprint takvimi, Sözlük, Testler (+2 more)

### Community 22 - "test_migration.py"
Cohesion: 0.36
Nodes (6): _insert_source(), test_asset_requires_existing_source(), test_duplicate_event_id_is_rejected(), test_invalid_case_status_is_rejected(), test_migration_reaches_expected_revision(), test_session_time_limit_cannot_exceed_sixty_minutes()

### Community 23 - "ADAPT-Vision AI v3 — Tasarım (sıfırdan yeniden yazım)"
Cohesion: 0.22
Nodes (9): 1. Kısaca ne yapıyoruz?, 2. Temel kararlar, 3. Veri seti, 4. Mimari (S1'de kurulan parçalar koyu), 5. Sprint takvimi, 6. Sprint 1 kapsamı, 7. Hata davranışı, 8. Anlaşılırlık ilkesi (+1 more)

### Community 24 - "28. 3D ajan ofisi gereksinimleri"
Cohesion: 0.25
Nodes (8): 28.1. Amaç, sahne ve kapsam, 28.2. Durum ve animasyon eşlemesi, 28.3. Olay akışı ve state modeli, 28. 3D ajan ofisi gereksinimleri, 28.4. Canlı, kayıt ve demo ayrımı, 28.5. Etkileşim ve erişilebilirlik, 28.6. Intel grafik için düşük yük profili, 28.7. Varlıklar, testler ve teslim

### Community 25 - "Veri Kartı — MVTec AD"
Cohesion: 0.29
Nodes (7): Kaynak ve lisans, Koruma kuralları, Kısaca, Projede nerede?, Sınırlılıklar, Veri Kartı — MVTec AD, Veriyi doğrulama

### Community 26 - "review.md"
Cohesion: 0.33
Nodes (4): Gösterilen demo, Sonraki sprinte taşınanlar, Sprint 1 Review, Tamamlananlar

### Community 27 - "30. PostgreSQL, Supabase ve Docker gereksinimleri"
Cohesion: 0.29
Nodes (7): 30.1. Teknoloji yerleşimi ve seçim, 30.2. PostgreSQL kayıt ve transaction kuralları, 30.3. Docker Compose teslimi ve kalıcı veriler, 30.4. Supabase açılırsa güvenlik ve sınırlar, 30.5. Migration, yedek ve geri dönüş, 30.6. Altyapı kabulünün sınırı, 30. PostgreSQL, Supabase ve Docker gereksinimleri

### Community 28 - "Veri Kapsam Matrisi — MVTec AD"
Cohesion: 0.33
Nodes (4): Ayrıntı, Ne anlama geliyor?, Veri Kapsam Matrisi — MVTec AD, Özet

### Community 29 - "DEC-001 — Projeyi needs.md v3.0'a göre sıfırdan yazma"
Cohesion: 0.33
Nodes (5): Bağlam, DEC-001 — Projeyi needs.md v3.0'a göre sıfırdan yazma, Gerekçe, Karar, Sonuçlar

### Community 30 - "CPU Kaynak Pilotu — Sprint 1"
Cohesion: 0.33
Nodes (6): CPU Kaynak Pilotu — Sprint 1, Ortam, Sistemin toplam bellek kullanımı (ölçüm anında), Sonuçlar (20 görüntü), Yorum ve kararlar, Yöntem

### Community 31 - "Sprint 1 Retrospektif"
Cohesion: 0.33
Nodes (5): Aksiyonlar (Sprint 2), İyi gidenler, Sprint 1 Retrospektif, Zorlananlar, test_orm_models_match_migrated_schema()

### Community 32 - "24. Kabul ölçütleri ve teslim paketi"
Cohesion: 0.33
Nodes (6): 24.1. Mühendislik kabulü, 24.2. Bilimsel kabul, 24.3. Koşullu kabul, 24.4. Yerel çalışma ve 3D ofis kabulü, 24.5. Teslim paketi, 24. Kabul ölçütleri ve teslim paketi

### Community 33 - "27. Yerel çalışma ve 60 dakikalık oturum sözleşmesi"
Cohesion: 0.33
Nodes (6): 27.1. Donanıma göre çalışma profili, 27.2. İlk ölçüm ve küçültme kuralları, 27.3. Kalıcı iş ve checkpoint, 27.4. Örnek bir saatlik oturum, 27.5. Bilimsel kapsamın korunması, 27. Yerel çalışma ve 60 dakikalık oturum sözleşmesi

### Community 34 - "Sprint 1 Kabul Kaydı"
Cohesion: 0.33
Nodes (6): Doğrulanamayanlar ve eksikler (dürüstlük notu), Kabul ölçütleri, Kaynak kullanımı (ölçülen), Sprint 1 Kabul Kaydı, Testler, Uçtan uca kabul senaryosu (needs §29.2 S1)

### Community 35 - "Sürüm Notu — Sprint 1 (`sprint-01-demo`)"
Cohesion: 0.33
Nodes (6): Bilinen eksikler, Bu sürümde neler var?, Nasıl çalıştırılır?, Sürüm kimlikleri, Sürüm Notu — Sprint 1 (`sprint-01-demo`), Yenilikler

### Community 36 - "Split Taslağı (v0) — Görüntüler hangi işe ayrıldı?"
Cohesion: 0.40
Nodes (4): Bilinen sınırlar, Kurallar, Sayılar (15 kategori, toplam 5.354 görüntü), Split Taslağı (v0) — Görüntüler hangi işe ayrıldı?

### Community 37 - "11. D-BADE algoritması"
Cohesion: 0.40
Nodes (5): 11.1. Durum ve eylem uzayı, 11.2. Amaç ve bütçe, 11.3. Çalıştırılabilir ilk seçim politikası, 11.4. Kabul ve durma, 11. D-BADE algoritması

### Community 38 - "12. Deney, baseline ve ablation protokolü"
Cohesion: 0.40
Nodes (5): 12.1. İki ekseni ayrı sınama, 12.2. Yerel asgari deney matrisi, 12.3. Ablation, 12.4. Dondurma ve final değerlendirme, 12. Deney, baseline ve ablation protokolü

### Community 39 - "29. Sprint sonunda demo ürün sözleşmesi"
Cohesion: 0.40
Nodes (5): 29.1. Sprintin tamamlanma tanımı, 29.2. Sprint bazında somut gösterim ve kabul, 29.3. Sprint içi ritim ve kapsam koruması, 29.4. Demo ile bilimsel sonuçların ayrılması, 29. Sprint sonunda demo ürün sözleşmesi

### Community 40 - "Event"
Cohesion: 0.50
Nodes (4): office_events(), Event, last_event_seq(), list_events_after()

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

## Knowledge Gaps
- **1 isolated node(s):** `adapt-vision`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 298 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **7 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Sprint 1 Kabul Kaydı` connect `Sprint 1 Kabul Kaydı` to `review.md`?**
  _High betweenness centrality (0.227) - this node is a cross-community bridge._
- **Are the 7 inferred relationships involving `build_router()` (e.g. with `ErrorCode` and `AssetOut`) actually correct?**
  _`build_router()` has 7 INFERRED edges - model-reasoned connections that need verification._
- **What connects `adapt-vision` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `commands.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05007935108446482 - nodes in this community are weakly interconnected._
- **Why does `Doğrulanamayanlar ve eksikler (dürüstlük notu)` connect `Sprint 1 Kabul Kaydı` to `main.ts`?**
  _High betweenness centrality (0.217) - this node is a cross-community bridge._
- **Are the 16 inferred relationships involving `Settings` (e.g. with `Dosya haritası` and `Task 1: Proje iskeleti ve ayarlar`) actually correct?**
  _`Settings` has 16 INFERRED edges - model-reasoned connections that need verification._
- **Should `main.ts` be split into smaller, more focused modules?**
  _Cohesion score 0.07367641614216956 - nodes in this community are weakly interconnected._