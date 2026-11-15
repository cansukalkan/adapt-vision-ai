# Sprint 1 — Ofis ve Vaka Kayıt Ürün İskeleti: Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Tarayıcıda 3D ofis açılır, kullanıcı lisanslı örnek görüntüden vaka oluşturur, vaka PostgreSQL'e yazılır ve API/DB yeniden başlatıldığında geri görünür.

**Architecture:** Modüler monolit. Python paketi `adapt_vision` içinde `data/` (manifest, tarama, kapsam, split, fixture), `storage/` (SQLAlchemy modelleri, oturum, depolar) ve `interfaces/` (FastAPI, CLI) bulunur. PostgreSQL 16 Docker Compose'ta çalışır, şemayı Alembic yönetir. Frontend `frontend/` altında Vite + TypeScript + Three.js ile yazılır; build çıktısını FastAPI statik olarak sunar.

**Tech Stack:** Python 3.12, uv, FastAPI, Pydantic v2, pydantic-settings, SQLAlchemy 2, psycopg 3, Alembic, Typer, Pillow, pytest, httpx; PostgreSQL 16 (Docker); Node 24, Vite 6, TypeScript 5, Three.js 0.170, Vitest 2; CPU pilotu için torch/torchvision (CPU), scikit-learn, psutil.

**Spec:** [docs/superpowers/specs/2026-11-15-adapt-vision-v3-design.md](../specs/2026-11-15-adapt-vision-v3-design.md) · Gereksinimler: [needs.md](../../../needs.md)

## Global Constraints

- CPU-only. GPU/CUDA/Colab bağımlılığı yok (needs AC-21).
- Sanal ortam OneDrive dışında: `UV_PROJECT_ENVIRONMENT=C:/Users/cansu/.venvs/adapt-vision-v3`.
- `data/raw/` salt-okunurdur, kod üzerine yazmaz. Büyük veri git'e girmez.
- DB testleri gerçek PostgreSQL'de (`adapt_test`) koşar. SQLite yok (needs §30.2).
- DB ve API portları yalnız `127.0.0.1`'e açılır.
- Tüm zamanlar UTC ve timezone-aware tutulur (needs §16.1).
- Olaylar yalnız eklenir; iş/vaka değişikliği ve olayı aynı transaction'da yazılır (needs §17, §30.2).
- Hata zarfı: `{"error": {"code": "<KOD>", "message": "<Türkçe açıklama>"}}`.
- UI ve belge metinleri sade Türkçe. Animasyon backend durumundan bağımsız "çalışıyor" göstermez (needs §28.2).
- 3D: DPR=1, ≤30 FPS, görünmez sekmede render yok, gölge/postprocess yok (needs §28.6).

## Dosya haritası

| Dosya | Sorumluluk |
|---|---|
| `pyproject.toml`, `uv.lock` | Bağımlılıklar ve araç ayarları |
| `.env.example` | Gizli değer içermeyen ortam şablonu |
| `compose.yaml`, `docker/db/init/01-test-db.sql` | PostgreSQL + test DB |
| `alembic.ini`, `migrations/env.py`, `migrations/versions/0001_initial.py` | Şema sürümleri |
| `src/adapt_vision/config.py` | `Settings` (ortamdan okunur) |
| `src/adapt_vision/data/manifest.py` | SHA-256 manifest üret/doğrula |
| `src/adapt_vision/data/mvtec.py` | MVTec klasör tarayıcı → `MvtecRecord` |
| `src/adapt_vision/data/coverage.py` | Hedef kusur kapsam matrisi |
| `src/adapt_vision/data/split.py` | Grup bazlı split taslağı |
| `src/adapt_vision/data/fixtures.py` | Demo fixture seçimi ve kaydı |
| `src/adapt_vision/storage/db.py` | Engine/oturum fabrikası, şema sürümü kontrolü |
| `src/adapt_vision/storage/models.py` | ORM tabloları |
| `src/adapt_vision/storage/repositories.py` | Kaynak/varlık seed, vaka, olay işlemleri |
| `src/adapt_vision/domain/errors.py` | `ErrorCode`, `AppError` |
| `src/adapt_vision/domain/schemas.py` | API Pydantic modelleri |
| `src/adapt_vision/office/roles.py`, `configs/office/roles.json` | Rol/avatar tanımı ve durum türetme |
| `src/adapt_vision/interfaces/api.py` | FastAPI uygulama fabrikası ve rotalar |
| `src/adapt_vision/interfaces/cli.py` | `adapt` komutları |
| `scripts/cpu_pilot.py` | MobileNetV3-Small CPU ölçümü |
| `frontend/src/**` | 3D ofis, paneller, olay okuyucu |
| `docs/**`, `releases/sprint-01/**` | Belgeler, sürüm notu, ekran görüntüleri |

---

### Task 1: Proje iskeleti ve ayarlar

**Files:** Create `pyproject.toml`, `.env.example`, `src/adapt_vision/__init__.py`, `src/adapt_vision/config.py`, `tests/unit/test_config.py`

**Interfaces — Produces:** `Settings` alanları `database_url: str`, `project_root: Path`, `data_root: Path` (varsayılan `<project_root>/data`), `api_host: str = "127.0.0.1"`, `api_port: int = 8000`; `get_settings() -> Settings` (önbellekli).

- [ ] Test: Ortam değişkeni yokken varsayılanlar doğru. `ADAPT_DATABASE_URL` verilince okunur. `data_root` göreli verilirse proje köküne göre çözülür.
- [ ] Testin başarısız olduğunu gör → `config.py`'yi yaz → testi geçir → `uv run ruff check .` → commit.

### Task 2: Ham veri manifesti

**Files:** Create `src/adapt_vision/data/manifest.py`, `tests/unit/test_manifest.py`, `docs/data_card.md`, `data/LICENSE-mvtec_ad.txt`; Output `manifests/mvtec_ad_raw.json`

**Interfaces — Produces:**
- `build_manifest(root: Path, source_id: str, archive_sha256: str | None) -> dict`. Dönen değer `{"schema_version", "source_id", "archive_sha256", "file_count", "total_bytes", "files": [{"path", "size", "sha256"}]}`; `path` POSIX biçiminde, göreli ve sıralı.
- `write_manifest(manifest, out: Path)`: geçici dosya + atomik `os.replace`.
- `verify_manifest(root: Path, manifest: dict) -> VerifyReport`. `VerifyReport` alanları `missing`, `extra`, `changed` (liste) ve `ok` (bool).

- [ ] Testler:
  - İki dosyalık geçici klasörde manifest üretilir.
  - Bir dosya değişince `changed` dolar, silinince `missing`, eklenince `extra`.
  - Değişiklik yoksa `ok=True`.
- [ ] Uygula. Gerçek veride manifest üret ve doğrula (`adapt data manifest` CLI'si Task 7'de; bu aşamada modül fonksiyonu çağrılır). Veri kartını yaz → commit.

### Task 3: MVTec tarayıcı ve kapsam matrisi

**Files:** Create `src/adapt_vision/data/mvtec.py`, `src/adapt_vision/data/coverage.py`, `configs/datasets/mvtec_target_mapping.json`, `tests/unit/test_mvtec.py`, `tests/unit/test_coverage.py`; Output `docs/data_coverage.md`

**Interfaces — Produces:**
- `MvtecRecord` (frozen dataclass) alanları: `category`, `official_split` (`"train"|"test"`), `defect_type` (`"good"` veya kusur adı), `image_path` (göreli POSIX), `mask_path` (göreli veya `None`), `is_anomaly` (bool).
- `scan_mvtec(root: Path) -> list[MvtecRecord]`: sıralı çıktı. `test/<kusur>/<ad>.png` için maskeyi `ground_truth/<kusur>/<ad>_mask.png` yolunda arar.
- `coverage_matrix(records, mapping) -> list[CoverageRow]`. `CoverageRow` alanları: `target` (`crack|corrosion|deformation|other`), `category`, `defect_type`, `images`, `masks`.
- `render_coverage_markdown(rows) -> str`.

- [ ] Testler sentetik bir MVTec ağacı üzerinde koşar:
  - Maske eşleşmesi ve `good` için `mask_path=None`.
  - Eşlenmemiş kusur `other` hedefine düşer.
  - `corrosion` hedefi boşsa "veri yok" satırı yazılır.
- [ ] Uygula, gerçek veride raporu üret → commit.

### Task 4: Demo fixture ve split taslağı

**Files:** Create `src/adapt_vision/data/fixtures.py`, `src/adapt_vision/data/split.py`, `tests/unit/test_fixtures.py`, `tests/unit/test_split.py`; Output `demo/fixtures/mvtec_ad/**`, `demo/fixtures/fixtures.json`, `manifests/split_draft_v0.json`, `docs/split_draft.md`

**Interfaces — Produces:**
- `select_fixtures(records, categories: list[str], seed: int) -> list[MvtecRecord]`: her kategori için 1 normal (`train/good`) ve 1 kusurlu (`test`, maskeli) kayıt.
- `copy_fixtures(records, raw_root, out_root) -> list[dict]`. Her eleman `{"fixture_id", "category", "defect_type", "is_anomaly", "path", "mask_path", "sha256", "width", "height", "source_path"}`. Kopyanın SHA-256'sı raw dosyayla aynı olmalıdır.
- `draft_split(records, sha_by_path: dict[str,str], seed: int, forced_dev: set[str], ratios=(0.4, 0.2, 0.4)) -> dict`:
  - Grup = aynı SHA-256'ya sahip dosyalar.
  - `train/good` kayıtları → `train`.
  - Test kayıtları kategori × kusur türü katmanında `dev_search` / `dev_confirm` / `final_test` bölümlerine ayrılır.
  - `forced_dev` yolları her zaman `dev_search`'e gider.
  - Çıktı `status: "draft"` taşır.
- `check_no_group_overlap(split) -> list[str]`: iki farklı bölüme düşen grup kimliklerini döndürür.

- [ ] Testler:
  - Aynı hash'li iki dosya aynı bölmeye düşer.
  - Fixture dosyaları `final_test`'e asla düşmez.
  - Aynı seed aynı çıktıyı verir.
  - Her katmanda en az bir `final_test` örneği bulunur (katmanda ≥3 örnek varsa).
- [ ] Uygula: kategoriler `tile`, `capsule`, `metal_nut`; seed 20261116. Fixture'ı kopyala, split taslağını üret → commit.

### Task 5: PostgreSQL, Compose ve ilk migration

**Files:** Create `compose.yaml`, `docker/db/init/01-test-db.sql`, `alembic.ini`, `migrations/env.py`, `migrations/script.py.mako`, `migrations/versions/0001_initial.py`, `src/adapt_vision/storage/db.py`, `src/adapt_vision/storage/models.py`, `tests/conftest.py`, `tests/integration/test_migration.py`

**Şema (0001):**
- `sources(id PK, name, uri, license_id, access_scope, source_version, acquired_at)`
- `assets(id PK, source_id FK, raw_uri, sha256 CHAR(64), mime, width, height, group_id, asset_type CHECK IN ('image','mask'), category, official_split, defect_type, is_anomaly, mask_uri, created_at)`; UNIQUE `(source_id, sha256, raw_uri)`
- `cases(id PK, asset_id FK, title, note, status CHECK IN ('created','queued','analyzing','analyzed','failed','cancelled'), idempotency_key UNIQUE NULL, request_hash, created_at, updated_at)`
- `sessions(id PK, status CHECK IN ('active','paused','closed'), time_limit_seconds DEFAULT 3600 CHECK >0, started_at, ended_at)`
- `jobs(id PK, kind, status CHECK IN ('queued','running','paused','completed','failed','cancelled','interrupted'), case_id FK NULL, session_id FK NULL, payload JSONB, lease_owner, lease_expires_at, created_at, updated_at)`
- `events(seq BIGSERIAL PK, event_id UNIQUE, schema_version, trace_id, session_id, run_id, task_id, role_id, event_type, status, occurred_at, summary, progress JSONB, artifact_refs JSONB, cost_delta JSONB, error_code, mode CHECK IN ('live','replay','synthetic'))`; indeks `(trace_id, seq)`

**Interfaces — Produces:**
- `make_engine(url) -> Engine`, `session_scope(engine) -> ContextManager[Session]`
- `current_revision(engine) -> str | None`
- `EXPECTED_REVISION = "0001"`

- [ ] `compose.yaml`:
  - `db` servisi: `postgres:16.6-alpine`, `127.0.0.1:5433:5432`, `pg_isready` healthcheck.
  - `adapt_pgdata` named volume.
  - init betiği `adapt_test` veri tabanını oluşturur.
- [ ] `tests/conftest.py`: oturum başında `adapt_test` şeması sıfırlanır ve `alembic upgrade head` çalışır. DB'ye ulaşılamazsa açık Türkçe hata verilir. Her testten sonra tablolar `TRUNCATE`.
- [ ] Testler:
  - Migration sonrası revizyon `0001`.
  - `cases.status` geçersiz değeri reddeder.
  - `events.event_id` tekrarını reddeder.
  - `assets` FK'si eksik kaynakla eklemeyi reddeder.
- [ ] `docker compose up -d db` → testleri geçir → commit.

### Task 6: Depolar — seed, vaka ve olay

**Files:** Create `src/adapt_vision/storage/repositories.py`, `src/adapt_vision/domain/errors.py`, `tests/integration/test_repositories.py`

**Interfaces — Produces:**
- `ErrorCode` (StrEnum): `INVALID_SCHEMA`, `NOT_FOUND`, `IDEMPOTENCY_CONFLICT`, `DB_UNAVAILABLE`, `SCHEMA_MISMATCH`, `FILE_NOT_ALLOWED`.
- `AppError(code: ErrorCode, message: str, http_status: int)`.
- `seed_fixtures(session, fixtures: list[dict], source: dict) -> SeedReport`. `SeedReport` alanları `inserted`, `skipped`. `ON CONFLICT DO NOTHING` kullanır; asset id = `"ast_" + sha256[:16]`.
- `list_assets(session) -> list[Asset]`, `get_asset(session, asset_id) -> Asset` (yoksa `NOT_FOUND`).
- `create_case(session, asset_id, title, note, idempotency_key) -> tuple[Case, bool]`. Bool değer "yeni oluşturuldu" anlamına gelir.
  - Vaka ve `case_created` olayı aynı transaction'da yazılır.
  - Aynı anahtar aynı içerikle gelirse var olan vaka döner. Farklı içerikle gelirse `IDEMPOTENCY_CONFLICT` hatası verilir.
- `list_cases(session, limit=50) -> list[Case]`, `get_case(session, case_id) -> Case`.
- `append_event(session, *, event_type, trace_id, summary, role_id=None, status=None, mode="live", **refs) -> Event`.
- `list_events_after(session, after_seq: int, limit: int) -> list[Event]`.

- [ ] Testler:
  - Seed iki kez çalışınca ikincisi `inserted=0`.
  - Vaka + olay birlikte yazılır; olay yazımı hata verirse vaka da kalmaz.
  - Idempotency için üç durum: aynı içerik, farklı içerik ve anahtarsız kullanım.
  - `list_events_after` sırayı ve limiti korur.
- [ ] Uygula → commit.

### Task 7: FastAPI ve CLI

**Files:** Create `src/adapt_vision/domain/schemas.py`, `src/adapt_vision/office/roles.py`, `configs/office/roles.json`, `src/adapt_vision/interfaces/api.py`, `src/adapt_vision/interfaces/cli.py`, `tests/integration/test_api.py`, `tests/unit/test_roles.py`

**Rotalar:**
- `GET /api/health`: `{"status","database","schema_revision","expected_revision"}`. DB yoksa veya şema uyumsuzsa 503 döner.
- `GET /api/assets`
- `GET /api/assets/{id}/image`: dosya yalnız izinli köklerden (`demo/`, `data/raw/`) sunulur; yol kaçışı engellenir.
- `POST /api/cases`: yeni vakada 201, idempotent tekrarda 200.
- `GET /api/cases`, `GET /api/cases/{id}`
- `GET /api/office/state`: `{"mode":"live","server_time","last_seq","roles":[RoleState]}`
- `GET /api/office/events?after_seq=0&limit=100` (en fazla 500)
- `frontend/dist` varsa `/` adresinde sunulur.

**Interfaces — Produces:**
- `create_app(settings: Settings | None = None) -> FastAPI`
- `load_roles(path) -> list[RoleDef]`. `RoleDef` alanları: `role_id`, `display_name`, `backend_roles`, `desk`, `color`, `description`.
- `derive_role_states(roles, events) -> list[RoleState]`. Bir rolün durumu, `role_id` taşıyan son olayın durumudur; böyle bir olay yoksa `idle`.
- CLI komutları:
  - `adapt data manifest|verify|coverage|fixtures|split-draft`
  - `adapt db upgrade|seed`
  - `adapt serve`

- [ ] Testler (TestClient, gerçek test DB):
  - Sağlık kontrolü ok döner.
  - Vaka oluştur → listele → getir.
  - Aynı anahtarla tekrar 200, farklı içerikle 409.
  - Olmayan asset 404 + `NOT_FOUND`.
  - `../` yol kaçışı 403.
  - `after_seq` cursor'ı doğru çalışır.
  - Rol durumu olay yokken `idle`.
  - DB URL'si yanlışken `/api/health` 503 döner.
- [ ] Uygula → commit.

### Task 8: 3D ofis arayüzü

**Files:** Create `frontend/package.json`, `frontend/tsconfig.json`, `frontend/vite.config.ts`, `frontend/index.html`, `frontend/src/main.ts`, `frontend/src/api.ts`, `frontend/src/events/store.ts`, `frontend/src/events/store.test.ts`, `frontend/src/office/scene.ts`, `frontend/src/office/avatars.ts`, `frontend/src/panels/*.ts`, `frontend/src/style.css`, `frontend/ASSETS.md`

**Interfaces — Consumes:** Task 7 rotaları. **Produces:**
- `applyEvents(state, events)`: saf reducer. `seq` ≤ `lastSeq` olan olaylar atlanır, aralık (gap) varsa `needsSnapshot=true` olur.

- [ ] Vitest testleri:
  - Tekrar gelen olay elenir.
  - Sırasız gelen eski olay durumu ezmez.
  - Aralık snapshot ister.
- [ ] Sahne:
  - Tek oda, 4 masa+ekran, 4 basit geometrik avatar (gövde+baş, rol rengi), ortak pano.
  - CSS2D etiketleri: ad + durum metni.
  - Sınırlı OrbitControls ve "kamerayı sıfırla" düğmesi.
  - Talep üzerine render, ≤30 FPS, `document.hidden` iken çizim yok.
- [ ] Paneller:
  - Mod rozeti (`CANLI` / `BAĞLANTI YOK`).
  - Yeni vaka: küçük görsellerden seçim + başlık.
  - Vaka listesi ve vaka ayrıntısı ("Henüz analiz edilmedi").
  - Rol paneli.
  - 2D görev listesi.
  - Klavyeyle avatar seçimi (Tab/Enter).
  - Azaltılmış hareket desteği.
- [ ] Olaylar 2 saniyede bir `after_seq` ile çekilir. Bağlantı koparsa rozet "BAĞLANTI YOK" olur, avatarlar soluklaşır.
- [ ] `npm run build` → `adapt serve` ile aç → ekran görüntüsü al → commit.

### Task 9: CPU pilotu

**Files:** Create `scripts/cpu_pilot.py`; Output `docs/pilot/cpu_pilot_s1.md`, `docs/pilot/cpu_pilot_s1.json`

- [ ] MobileNetV3-Small (torchvision, ImageNet ağırlığı) ile ölçüm:
  - Ağırlık dosyasının SHA-256'sı kaydedilir.
  - 224×224, batch=1, `torch.set_num_threads(4)`.
  - `capsule/train/good` içinden seed'li 25 görüntü: 5'i ısınma, 20'si ölçüm.
- [ ] Ayrı zamanlanan adımlar: okuma+ön işleme, encoder (ara katman `features[:9]`), patch bankası (≤5000 patch) + `NearestNeighbors(k=1)` sorgusu.
- [ ] Ölçülenler: tepe RAM (psutil RSS), p50/p95 değerleri, donanım bilgisi.
- [ ] Rapora "doğruluk ölçümü değildir" notunu düş → commit.

### Task 10: Sprint 1 kabulü ve teslim

**Files:** Create `README.md`, `docs/scrum/product_backlog.md`, `docs/scrum/definition_of_done.md`, `docs/scrum/sprint-01/{planning,review,retro}.md`, `docs/decisions/DEC-001-v3-restart.md`, `demo/sprint-01.md`, `releases/sprint-01/{release_notes.md,acceptance.md,screenshots/*.png}`

- [ ] Uçtan uca kabul senaryosunu koş:
  1. `docker compose up -d db`, `adapt db upgrade`, `adapt db seed` (iki kez).
  2. `adapt serve`, ofisi aç, vaka oluştur.
  3. API'yi durdur, `docker compose restart db`, API'yi yeniden başlat.
  4. Vaka hâlâ görünüyor.
- [ ] Sonuçları `acceptance.md`'ye işle.
- [ ] Ekran görüntülerini al: ofis genel görünümü, vaka oluşturma, vaka ayrıntısı, rol paneli, yeniden başlatma sonrası.
- [ ] Ölç: RAM (Docker dahil) ve tarayıcı FPS notu.
- [ ] `pytest`, `ruff`, `vitest` tam koşusu. `graphify update .`
- [ ] Commit, `sprint-01-demo` etiketi.
