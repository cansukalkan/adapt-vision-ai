# Teslim Paketi Dizini (needs §24.5)

Her madde için deponun neresinde olduğu ve nasıl yeniden üretileceği. Kısıtlı veri (MVTec AD görüntüleri, final test alanı) pakette yoktur; erişim ve yeniden oluşturma adımları verilmiştir.

| # | İstenen | Nerede | Yeniden üretim / doğrulama |
|---|---|---|---|
| 1 | Kaynak kod, kurulum, bağımlılık kilidi | `src/`, `frontend/`, `README.md`, `uv.lock`, `frontend/package-lock.json` | README → Kurulum; `docker compose --profile demo up -d --build` |
| 2 | `needs.md`, karar kayıtları, dondurulmuş protokol | `needs.md`, `docs/decisions/DEC-001…014`, `configs/protocol/protocol_v1.json`, dondurulmuş final paketleri `configs/protocol/final_v1.json` (DEC-008), `final_v3.json` (DEC-010), `final_v4.json` (DEC-013), `final_v5.json` (DEC-014) | `adapt protocol status` (bütünlük); her final paketi bir kez açıldı, ikinci çalıştırma reddedilir (`final_runs` kaydı, `releases/sprint-06/final_v4_run.log`) |
| 3 | Veri kartı, kaynak/lisans, split ve veri manifestleri | `docs/data_card.md`, `docs/data_coverage.md`, `manifests/` (split_v1 kilidi dahil) | `adapt data verify` |
| 4 | Model kartları; ağırlık veya yeniden oluşturma yönergesi | [docs/model_card.md](model_card.md), `configs/models/registry.json` (yapılandırma + banka özetleri); ağırlıklar torchvision'dan (SHA-256 Dockerfile'da doğrulanır) | `adapt model list`; banka yoksa yeniden kurulur ve özet aynı çıkmalıdır |
| 5 | Deney metadata'sı, bütçe defteri, karar izleri, artefakt özetleri | Veri tabanı: `campaigns`, `campaign_candidates` (nominal maliyet ve karar izi), `agent_results`, `agent_messages`, `events`; `docs/results/s5_matrix.json` | `adapt backup create` / `verify`; `adapt experiment analyze` |
| 6 | Baseline/ablation tabloları, kalite–maliyet grafikleri, hata analizi, GA | **12 ürünlük v3 final özeti [final_v3_all.md](results/final_v3_all.md)**; genişletilmiş metrikler (karışıklık matrisi, kesinlik/duyarlılık/F1, AUPR, F1-max, P-AUROC, AUPRO) [metrics_extended.md](results/metrics_extended.md), görsel analiz [visual_analysis.md](results/visual_analysis.md) (`scripts/make_category_grid.py`, `scripts/failure_analysis.py`) (ortalama AUROC 0,976, dengeli doğruluk %93,3); `final_v3.md`, `final_v4.md`, `model_v3_dev.md`, `final_v1.md`, `final_findings.md`, `s5_matrix.md`, `s5_findings.md`, `dev_baseline_s2.md`, `pilot_s3_capsule.md`; Deneyler ve Proje sekmeleri | `adapt experiment analyze`, `adapt final report`; `scripts/model_search_v3.py`, `scripts/dev_eval_v4.py` |
| 7 | Kanıt/rapor değerlendirmesi, örnek raporlar, insan inceleme kaydı | `configs/evidence/sources.json`, `evidence/`; Muayene ekranı "Kanıt ve öneri"; [report_rubric.md](report_rubric.md); **ürün sahibinin 18 vakalık incelemesi [human_review.md](results/human_review.md)** (model 18/18 doğru; 3 uyuşmazlığın nedeni raporda); `human_reviews` tablosu | `uv run python scripts/human_review.py report` (API açıkken) |
| 7b | Mimari bileşenler (MCP, A2A, TAG, RAG, CAG, sözleşmeler, imza, WebSocket, Hakem) | [architecture_components.md](architecture_components.md), DEC-011 | `uv run pytest` (bileşen testleri) |
| 8 | Yerel demo ve 3D ofis; gerçek kayıt oynatma, varlık lisansları, düşük güç | Ajanlar sekmesi (3D / düşük güç / 2D, kayıt oynatma 1× / 4× / anında); `frontend/ASSETS.md` | `demo/sprint-0{1…6}.md` |
| 9 | Oturum / checkpoint, duraklat-devam, donanım pilotu, yeniden üretim komutları | `storage/sessions_repo.py`; `releases/sprint-03/session_60min.log`; `docs/pilot/cpu_pilot_s1.md`; `releases/sprint-06/performance.json`, `reproduce.json` | `adapt session …`; `adapt experiment reproduce` |
| 10 | Tez metni; olumsuz sonuçlar, geçerlilik tehditleri | Bu depoda tez metni yok. Girdileri: `docs/results/*findings*.md`, `final_v1.md`, `docs/literature_matrix.md` | — |
| 11 | Altı sprint demo paketi / sürüm notu, migration geçmişi, Compose profilleri, örnek ortam, yedek yönergesi | `releases/sprint-0{1…6}/`, `migrations/versions/0001…0008`, `compose.yaml`, `.env.example`, `README.md` | git etiketleri `sprint-01-demo` … `sprint-06-demo`, `sprint-06-final`, `architecture-v1`; sunum: `scripts/demo_start.ps1`, [demo/final_demo.md](../demo/final_demo.md) |

## Kısıtlı veri ve erişim

- **MVTec AD:** `data/raw/mvtec_ad` (git dışı). Kaynak ve lisans `docs/data_card.md`'de. İndirildikten sonra `adapt data verify` manifestle doğrular.
- **Final test alanı:** proje klasörünün dışında (`ADAPT_FINAL_ROOT`). `adapt data export-final` ile kilitli split'ten üretilir; `final_manifest.json` ile doğrulanır.
- **Sırlar:** ajan imza anahtarları (Ed25519) `secrets/` altında, git dışında; `uv run adapt keys init` ile yeniden üretilir. `.env.example` yalnız yerel geliştirme parolalarını içerir.
- **Kaynak kod deposu:** https://github.com/cansukalkan/adapt-vision-ai (`main` = v3; eski v2 `v2-archive` dalında).
