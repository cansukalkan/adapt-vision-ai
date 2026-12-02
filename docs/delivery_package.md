# Teslim Paketi Dizini (needs §24.5)

Her madde için deponun neresinde olduğu ve nasıl yeniden üretileceği. Kısıtlı veri (MVTec AD görüntüleri, final test alanı) pakette yoktur; erişim ve yeniden oluşturma adımları verilmiştir.

| # | İstenen | Nerede | Yeniden üretim / doğrulama |
|---|---|---|---|
| 1 | Kaynak kod, kurulum, bağımlılık kilidi | `src/`, `frontend/`, `README.md`, `uv.lock`, `frontend/package-lock.json` | README → Kurulum; `docker compose --profile demo up -d --build` |
| 2 | `needs.md`, karar kayıtları, dondurulmuş protokol | `needs.md`, `docs/decisions/DEC-001…008`, `configs/protocol/protocol_v1.json`, `configs/protocol/final_v1.json` | `adapt protocol status` (bütünlük); final paketi özeti `final_runs` kaydında |
| 3 | Veri kartı, kaynak/lisans, split ve veri manifestleri | `docs/data_card.md`, `docs/data_coverage.md`, `manifests/` (split_v1 kilidi dahil) | `adapt data verify` |
| 4 | Model kartları; ağırlık veya yeniden oluşturma yönergesi | [docs/model_card.md](model_card.md), `configs/models/registry.json` (yapılandırma + banka özetleri); ağırlıklar torchvision'dan (SHA-256 Dockerfile'da doğrulanır) | `adapt model list`; banka yoksa yeniden kurulur ve özet aynı çıkmalıdır |
| 5 | Deney metadata'sı, bütçe defteri, karar izleri, artefakt özetleri | Veri tabanı: `campaigns`, `campaign_candidates` (nominal maliyet ve karar izi), `agent_results`, `agent_messages`, `events`; `docs/results/s5_matrix.json` | `adapt backup create` / `verify`; `adapt experiment analyze` |
| 6 | Baseline/ablation tabloları, kalite–maliyet grafikleri, hata analizi, GA | `docs/results/s5_matrix.md`, `s5_findings.md`, `final_v1.md`, `dev_baseline_s2.md`, `pilot_s3_capsule.md`; Deneyler sekmesi | `adapt experiment analyze`, `adapt final report` |
| 7 | Kanıt/rapor değerlendirmesi, örnek raporlar, insan inceleme kaydı | `configs/evidence/sources.json`, `evidence/`; Muayene ekranı "Kanıt ve öneri"; `human_reviews` tablosu | Gerçek vakalarda insan kararı ürün sahibine aittir; akış testlerle doğrulandı |
| 8 | Yerel demo ve 3D ofis; gerçek kayıt oynatma, varlık lisansları, düşük güç | Ajanlar sekmesi (3D / düşük güç / 2D, kayıt oynatma 1× / 4× / anında); `frontend/ASSETS.md` | `demo/sprint-0{1…6}.md` |
| 9 | Oturum / checkpoint, duraklat-devam, donanım pilotu, yeniden üretim komutları | `storage/sessions_repo.py`; `releases/sprint-03/session_60min.log`; `docs/pilot/cpu_pilot_s1.md`; `releases/sprint-06/performance.json`, `reproduce.json` | `adapt session …`; `adapt experiment reproduce` |
| 10 | Tez metni; olumsuz sonuçlar, geçerlilik tehditleri | Bu depoda tez metni yok. Girdileri: `docs/results/*findings*.md`, `final_v1.md`, `docs/literature_matrix.md` | — |
| 11 | Altı sprint demo paketi / sürüm notu, migration geçmişi, Compose profilleri, örnek ortam, yedek yönergesi | `releases/sprint-0{1…6}/`, `migrations/versions/0001…0007`, `compose.yaml`, `.env.example`, `README.md` | git etiketleri `sprint-01-demo` … `sprint-06-demo` |

## Kısıtlı veri ve erişim

- **MVTec AD:** `data/raw/mvtec_ad` (git dışı). Kaynak ve lisans `docs/data_card.md`'de. İndirildikten sonra `adapt data verify` manifestle doğrular.
- **Final test alanı:** proje klasörünün dışında (`ADAPT_FINAL_ROOT`). `adapt data export-final` ile kilitli split'ten üretilir; `final_manifest.json` ile doğrulanır.
- **Sırlar:** yok. `.env.example` yalnız yerel geliştirme parolalarını içerir.
