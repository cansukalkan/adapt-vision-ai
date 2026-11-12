# ADAPT-Vision AI — Uygulama Tasarımı (Spec)

**Tarih:** 10 Kasım 2026 · **Sürüm:** 1.0 · **Kaynak gereksinim:** [`needs.md`](../../../needs.md) v1.0
**Durum:** Onaylandı (kullanıcı kararları devretti; seçimler aşağıdaki ADR'lerde gerekçelidir)

Bu belge `needs.md`'yi tekrar etmez; onu **nasıl** uygulayacağımızı, hangi teknik kararları verdiğimizi ve işi Scrum sprintlerine nasıl böldüğümüzü tanımlar. Gereksinim ID'leri (FR-xx, NFR-xx, AC-xx) `needs.md` ile aynıdır.

## 1. Mimari kararlar (ADR özeti)

Her kararın tam kaydı `docs/decisions/ADR-XXX-*.md` altındadır.

| ADR | Karar | Gerekçe | Reddedilen alternatif |
|---|---|---|---|
| 001 | PatchCore ve EfficientAD için **Anomalib**, `vision/` içindeki kendi `AnomalyModel` adapter arayüzümüzün arkasında | Yayınlanmış, test edilmiş implementasyon → implementasyon hatası riski düşük; jüri karşısında savunulabilir. Adapter, domain'i kütüphaneye bağlamaz (NFR-08) | Sıfırdan implementasyon (hata riski, süre) |
| 002 | Ajan orkestrasyonu **açık deterministik durum makinesi** (saf Python) | LLM yalnız öneri yapar; izin/bütçe/split kodda. Ablation'lar (tek ajan, statik, dinamik) için rol aç/kapa basit konfigürasyon. Maliyet ölçümü tam kontrol altında | LangGraph (ek bağımlılık, ablation izolasyonu zor) |
| 003 | Ağır işler **Colab/Kaggle GPU**'da; kod ve CPU testleri yerelde | Yerel makinede NVIDIA GPU yok. Aynı `scripts/` giriş noktaları her iki ortamda çalışır; ortam bilgisi (GPU adı, CUDA, paket kilidi) her run'a kaydedilir | Yalnız CPU (kapsam çok daralır) |
| 004 | Veri/artefakt kökü **`ADAPT_DATA_ROOT`** ortam değişkeniyle, git ve OneDrive dışında | OneDrive senkronizasyonu dosyaları kilitleyebilir/değiştirebilir → hash ve lineage bütünlüğü riski. Final test için ayrı `ADAPT_FINAL_ROOT` (§19.2 erişim ayrımı) | Proje klasöründe `data/` |
| 005 | LLM erişimi `agents/llm.py` adapter'ı ile; varsayılan Anthropic Claude, **çevrimdışı kural tabanlı fallback zorunlu** | Sağlayıcı domain'e yayılmaz; testler ve ablation B6 LLM'siz çalışır. Kesin sağlayıcı/model ve veri paylaşım profili Sprint 2 sonunda karar kaydına yazılır (needs §25, Hafta 3) | Doğrudan SDK çağrıları |
| 006 | Metadata **SQLite**, analitik tablolar **Parquet**, deney kaydı **MLflow (dosya tabanlı)**, olay günlüğü append-only JSONL | needs §6.1/§19.1 asgari set; tek makine, broker yok | PostgreSQL/Kafka (ölçeğe gereksiz) |
| 007 | Bağımlılıklar **uv** ile `pyproject.toml` + `uv.lock`; Colab için `requirements.lock` export | Tek komutlu kurulum ve kilitli sürümler (NFR-11). Torch/Anomalib `vision` extra'sında; çekirdek testler bunlarsız çalışır | Conda ortamı (yeniden üretimi zor) |
| 008 | Her sprint sonunda **graphify** ile proje bilgi grafiği güncellenir (`graphify update .`), `graphify-out/` raporu sprint review'a eklenir | Mimari bağımlılıkları görünür kılar; tez "sistem mimarisi" bölümü için kanıt | — |
| 011 | Ajan altyapısı: MCP araç sunucusu, A2A bus + AgentCard, ModelRouter + fallback, hibrit RAG, CAG (prompt + yanıt önbelleği, sanal maliyet), sözleşmeler, Ed25519 imza + yetki tokenı (ağ profilinde mTLS), TAG grafı, in-process/SQLite kuyruk/MCP-HTTP/WebSocket transport, iki aşamalı Judge | PO gereksinimi (2026-11-12); tek makinede ek sunucusuz, kapılar deterministik kalır | gRPC + Protobuf, harici broker (ölçeğe gereksiz) |

## 2. Modül sınırları

`needs.md` §19.2 repo ağacı aynen benimsenir. Bağımlılık yönü tek yönlüdür:

```
interfaces → agents/policies/evaluation → execution → vision/data/analysis/evidence → storage → domain
```

- **`domain/`**: Pydantic modelleri (§16.1 varlıkları), enum'lar, hata kodları (§17). Hiçbir iç pakete bağımlı değildir. `extra="forbid"` ve `frozen=True` varsayılandır.
- **`storage/`**: SQLite metadata deposu, manifest yazıcı (atomik), artefakt kaydı, olay günlüğü. Domain nesnelerini alır/verir.
- **`data/`**: ingest, validate, quarantine, dedup, split, transform, lineage. Raw alana yalnız ingest yazar.
- **`vision/`**: `AnomalyModel` protokolü (`fit`, `predict` → `Prediction` + ısı haritası), Anomalib adapter'ları, koordinat geri eşleme, eşik/kalibrasyon.
- **`analysis/`**: kalite profili, hata profili, drift.
- **`evaluation/`**: metrikler, grup bootstrap, final evaluator (ayrı giriş noktası, ayrı veri kökü). Metrik, piksel ve bootstrap modülleri saf fonksiyonlardır ve `execution/` tarafından da kullanılabilir (Sprint 2 `baseline.py`, Sprint 3 `experiment.py`). Yalnız `evaluation/final.py` en üst katmandadır ve import yasağı ona uygulanır.
- **`execution/`**: job kaydı, worker, kaynak ölçer, bütçe defteri (rezerv/uzlaştırma), timeout, checkpoint.
- **`policies/`**: `SelectionPolicy` protokolü; fixed, random, optuna, rule, dbade.
- **`agents/`**: supervisor durum makinesi, roller, prompt registry, LLM adapter, mesaj sözleşmesi (§10.2), karar izi kaydı.
- **`evidence/`**: belge koleksiyonu, pasaj erişimi, claim–evidence doğrulama.
- **`interfaces/`**: CLI (`adapt` komutu) ve Streamlit uygulaması (5 ekran, §18) — **Ajan Karar İzi** ekranı dahil.

**Sızıntı mimari kuralı:** `final_test` verisine yalnız `evaluation/final.py` erişebilir; diğer modüller `SplitGuard` üzerinden geçer ve `final_test` referansında `SPLIT_VIOLATION` fırlatır. Bu kural `tests/leakage/` içinde negatif testlerle ve import-düzeyi bir testle (agents/policies `evaluation.final`'ı import edemez) korunur.

## 3. Veri akışı

`needs.md` §6.1 pipeline'ı ve §6.2 lineage zinciri aynen uygulanır. Her aşama bir `TransformRun`/olay üretir; `dataset_version` yayını atomiktir (geçici dosya → fsync → rename). Kimlikler içerik hash'inden türetilir (idempotency, §6.2).

## 4. Hata yönetimi

- Tüm araçlar `ToolResult[T] | ToolError(code, message, details)` döner; kodlar §17 listesidir (`INVALID_SCHEMA`, `QUALITY_BLOCKED`, `SPLIT_VIOLATION`, `BUDGET_EXCEEDED`, `INSUFFICIENT_EVIDENCE`, `TOOL_TIMEOUT`, `ARTIFACT_MISMATCH`, `IDEMPOTENCY_CONFLICT`).
- Bütünlük ihlalleri (split, hash) istisnadır ve işi durdurur; kalite uyarıları bayraktır ve silme nedeni değildir.
- LLM şema hatası: bir düzeltme denemesi → kural tabanlı fallback veya çekimserlik (§10.1).

## 5. Test stratejisi

TDD (önce kırmızı test). Katmanlar `needs.md` §21 tablosuna birebir karşılık gelir: `tests/unit`, `tests/contracts` (JSON Schema/Pydantic), `tests/leakage`, `tests/integration`. Fixture'lar küçük sentetik görüntülerdir (lisans sorunu yok), `tests/fixtures/` altında üretici script'le oluşturulur. Metrikler elle hesaplanan örneklerle ve `sklearn` referansıyla doğrulanır. GPU gerektiren testler `@pytest.mark.gpu` ile işaretlenir ve Colab smoke notebook'unda koşar.

## 6. Scrum çerçevesi

- **Rol:** Product Owner + geliştirici = tez öğrencisi; Scrum Master/uygulayıcı = Claude; danışman = paydaş (sprint review).
- **Sprint:** 2 hafta, 6 sprint. Her sprint: `docs/scrum/sprint-N/planning.md` (hedef, seçilen backlog maddeleri, görevler), `review.md` (demo, kabul edilen/edilmeyen maddeler, graphify raporu), `retro.md`.
- **Product backlog:** `docs/scrum/product_backlog.md` — her madde bir FR/NFR/AC'ye bağlı, MoSCoW önceliği ve story point'iyle.
- **Definition of Done:** `docs/scrum/definition_of_done.md`.
- Her sprintin ayrıntılı uygulama planı sprint başında `docs/superpowers/plans/` altına yazılır; sonraki sprint önceki review'dan sonra planlanır.

| Sprint | Hafta | Sprint hedefi | Çıkış kapısı (needs §22) |
|---|---|---|---|
| S1 | 1–2 | Temel: proje iskeleti, domain sözleşmeleri, storage çekirdeği, hash/manifest, protokol v0, literatür matrisi, veri kartı & kapsam matrisi, kategori seçim aracı, Colab ortam/pilot notebook'u | Testli domain + manifest; protokol v0; veri kapsam kararı |
| S2 | 3–4 | Veri pipeline'ı (ingest→karantina→dedup→split kilidi→lineage) + PatchCore adapter + baseline + hata profili; LLM sağlayıcı kararı | İdempotent pipeline, sızıntı negatif testleri, ilk baseline |
| S3 | 5–6 | EfficientAD, metrik altyapısı, kaynak ölçer, bozulma düzeneği, eylem kataloğu, pilot maliyet | Matris fizibilitesi; katalog/bütçe/tolerans kararı |
| S4 | 7–8 | Execution (job, bütçe defteri), baseline politikaları (B0, B1, B2, B6), ajan altyapısı (ADR-011: sözleşme, A2A, TAG, LLM router, MCP, güvenlik, Judge, RAG), Supervisor + roller, Streamlit karar izi ekranı | Kapsam düşürme kapısı; ≥3 farklı yönlendirme izi |
| S5 | 9–10 | CAG, transport, Judge kalibrasyonu (dondurmadan önce); D-BADE, kabul/durma kapıları, B3/B4/B5, protokol dondurma, ana tekrarlı deneyler | Dondurma kaydı; E0–E4/B ekseni sonuçları |
| S6 | 11–12 | Ablation, istatistik, final değerlendirme, UI tamamlanması, yeniden üretim, teslim paketi | AC-01…AC-17 |

## 7. Kapsam dışı (YAGNI)

needs §2 "Gelecek" satırları; REST API (CLI + Streamlit yeterli); sensör/risk modülü yalnız S2 sonunda veri kapısı açılırsa planlanır.
