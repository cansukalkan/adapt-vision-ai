# Sprint 4 Review — Deney Platformu, Baseline Politikaları ve Ajan Çekirdeği

**Tarih:** 2026-11-12
**Sprint hedefi:** İki aşamalı bir hedefti:
- ajanlardan bağımsız deney platformu ve baseline politikaları;
- ajan çekirdeği (ADR-011): sözleşmeler, A2A, TAG, LLM yönlendirici + fallback, MCP, Supervisor + roller, karar izi ekranı.

→ **Karşılandı.** Token bütçesi ölçümü S5 başına aktarıldı (aşağıda).

**Çıkış kapısı (needs §22 H7–8):**
- Kapsam düşürme kapısı ✓ (PB-28/49/50 S5 başına planlı aktarıldı; S4 içinde düşürme gerekmedi)
- Ajanlardan bağımsız deney platformu ✓
- Farklı senaryolarda ≥3 farklı dinamik yönlendirme izi ✓ (`test_three_scenarios_route_differently`)

## Tamamlanan backlog maddeleri

| PB | Madde | SP | Kanıt |
|---|---|---|---|
| PB-24 | Bütçe defteri, ortak önbellek, izolasyon + zaman aşımı, yeniden oynatma | 8 | `execution/budget.py`, `evaluator.py`. Önbellekten gelen sonuçta orijinal maliyet yazılıyor. Zaman aşımı alt süreçte test ediliyor. Yeniden oynatma deney koşmadan aynı kararları üretiyor. |
| PB-25 | E0, E1, E2, B0, B1, B2 (TPE), B6 | 8 | `policies/`, [DEC-004](../../decisions/DEC-004-policy-run-protocol.md). Ortak döngü, kabul kapısı ve durma koşulları uygulanıyor. `adapt policy-run`. |
| PB-45 | Ajan sözleşmeleri | 3 | `domain/agents.py`. 8 JSON şeması; `AgentDecision` (needs §16.1). |
| PB-26 | LLM adapter, ModelRouter, prompt registry, token kapısı, fallback | 8 | `agents/llm.py`, `gateway.py`, `prompts.py`, `models.py`. Zincir, şema düzeltmesi, sanal token muhasebesi ve replay var. |
| PB-46 | A2A: görev yaşam döngüsü, aktarım, sürümlü CaseState, mesaj hattı | 5 | `agents/state.py`, `bus.py`. Zero-trust denetimleri: kimlik, rol, kenar, imza kancası. |
| PB-47 | TAG: yetenek sözlüğü + görev dağıtım grafı | 3 | `agents/routing.py`, `configs/agents/tag_graph_v1.json`. Rol sınırı 6; statik ablation var. |
| PB-48 | MCP: ToolGateway + MCP sunucusu | 5 | `agents/tools.py`, `research_tools.py`, `interfaces/mcp_server.py`. MCP ile doğrudan çağrının sonuç eşitliği testli. |
| PB-27 | Supervisor + koşullu roller + karar izi | 8 | `agents/supervisor.py`, `roles.py`. Dört rol, Failure → Planner aktarımı, her rol için gerekçeli karar kaydı. |
| PB-29 | Streamlit: Ajan Karar İzi + Deney Konsolu | 5 | `interfaces/streamlit_app.py`, `trace_view.py`. `AppTest` ile başsız çizim testi. |
| | **Velocity** | **53** | S1: 37 · S2: 45 · S3: 34 |

## Üç senaryonun yönlendirme izi (çıkış kapısı)

| Senaryo | Sinyaller | Aktif roller | Plan (kural fallback) |
|---|---|---|---|
| Temiz, hatasız | `clean_case` | Supervisor, Vision Analysis | — (`no_action`) |
| Aydınlatma kayması (parlaklık) | `quality_flag` | Supervisor, Data Reliability, Planner | `d_illum_gain` → `d_illum_flatfield` → … |
| Geliştirme hatası (FN) | `dev_failure` | Supervisor, Failure Analysis, Planner (aktarımla) | `m_pc_coreset_025` → … |

Çağrılmayan her rol için neden kaydedilir (ör. "gerekli yetenek yok"). Supervisor kararı, çağrılmayan alternatifleri listeler (needs §10.1).

## Model seçimi ve LLM ayarları

| Kademe | Zincir | Effort |
|---|---|---|
| Akıl yürütme (Failure Analysis, Planner; S5'te Judge) | `claude-opus-5-5` → `claude-sonnet-5-5` | `medium` |
| Hafif (S5: kanıt özetleme, rapor) | `claude-sonnet-5-5` → `claude-haiku-5-5` | `low` |

- **Sunucu tarafı red yedeği açık** (`fallbacks="default"`). Yanıtı veren model kaydedilir; birincil modelden farklıysa protokol sapması olarak işaretlenir. Kapatma: `configs/agents/models.json` → `"server_side_fallback": false`.
- **Testler API anahtarı olmadan koşar:** replay ve senaryolu istemciler kullanılır; LLM kapalıyken roller kural fallback'i kullanır.

## Kabul edilmeyen / aktarılan

- **Token bütçesi ölçümü (DEC-003 §6):** S5 başında, capsule politika doğrulamasıyla aynı Colab oturumunda ölçülecek. Bu bir API anahtarı gerektirir. Anahtar Colab'da `getpass` ile girilecek ve depoya ya da sohbete girmeyecek. Son tarih (S5 dondurmasından önce) değişmedi.
- **ADR-011 sapması:** Ajanlar araçlara MCP istemcisi yerine aynı `ToolGateway` üzerinden erişiyor. Gerekçe ve kanıt ADR-011'in S4B2 uygulama notunda.

## Kalite ölçümleri

- **Testler:** 344 geçti, 0 başarısız (S3 sonu: 224). Kapsama %97 (4605 ifade, 159 kapsanmayan).
- **Statik analiz:** `ruff check .` temiz.
- **Temiz klon doğrulaması:** `e4b9ca4` kısa yolda (`C:/adapt-tmp`) sıfırdan klonlandı. Python 3.12.7 ile `uv sync --all-extras` kuruldu (vision, agents, ui) ve 344 test geçti.
- **Plan ile kod aynı:** Her planın dosya blokları betikle diske aktarıldı. Uygulamada ortaya çıkan düzeltmeler (`replace_bytes_atomic`, hata kodu testi, CLI test dizini, satır uzunlukları) plana da işlendi.

## Demo

```powershell
uv run adapt policy-run --bundle-dir <paket> --category capsule --target lighting --policy b6 `
  --cache-dir <önbellek> --out runs/b6_capsule_lighting_s0
uv run adapt agent-case --bundle-dir <paket> --category capsule --target lighting `
  --cache-dir <önbellek> --out runs/cases/capsule_lighting_s0            # LLM kapalı (kural)
uv run --extra ui streamlit run src/adapt_vision/interfaces/streamlit_app.py   # ADAPT_RUNS_ROOT=runs
uv run adapt mcp-serve --bundle-dir <paket> --cache-dir <önbellek>       # MCP (stdio)
```

## Bilgi grafiği (graphify)

Sprint 3: 1367 düğüm, 3689 kenar, 115 topluluk. Sprint 4: **2077 düğüm · 6279 kenar · 141 topluluk.**

| # | Düğüm | Kenar | Yorum |
|---|---|---|---|
| 1 | `DomainModel` | 88 | Sözleşme tabanı (S3: 60). Politika ve ajan sözleşmeleri eklendi. |
| 2 | Dosya haritası (S3 planı) | 62 | |
| 3 | `run_policy()` | 51 | Deney platformunun merkezi: bütçe, aday, kabul, iz |
| 4 | `MetadataStore` | 51 | |
| 5 | `EventLog` | 41 | Politika, ajan, araç ve LLM izleri aynı günlükte |
| 6 | `run_case()` | 40 | Ajan döngüsünün merkezi: TAG, A2A, roller, karar kaydı |
| 7 | `AdaptError` | 39 | Yapılandırılmış hata kodları; geçitler arasında ortak |
