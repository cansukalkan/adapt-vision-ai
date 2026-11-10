# ADAPT-Vision AI

**Veri Farkındalıklı Çok Ajanlı Yapay Zekâ ile Endüstriyel Görsel Anomali Tespitinde Adaptif Deney Planlama ve Güvenilir Veri Yönetimi**
*Data-Aware Multi-Agent Adaptive Experimentation and Reliable Data Management for Industrial Visual Anomaly Detection*

Endüstriyel yüzey görüntülerinde anomali tespiti ve lokalizasyonu yapan, bulguları kaynaklı kanıtla insan incelemesine sunan bir araştırma prototipidir. Ana araştırma ekseni **D-BADE**'dir (Data-Aware Budgeted Adaptive Diagnostic Experimentation). D-BADE, sınırlı bir kaynak bütçesi altında veri müdahaleleri ile model müdahaleleri arasında bir sonraki deneyi seçer. Bu seçimin değeri adil referanslarla ve kilitli bir final test kümesiyle sınanır.

> Bu depo bir tez çalışmasıdır. Anomali skoru arıza olasılığı değildir; sistem bakım kararı vermez, inceleme önerir (bkz. [needs.md §2.1](needs.md)).

## Hızlı başlangıç

Gereksinimler: Python 3.12, [uv](https://docs.astral.sh/uv/), git.

```powershell
# 1) Sanal ortamı OneDrive DIŞINDA tut (ADR-004)
setx UV_PROJECT_ENVIRONMENT "C:\Users\<kullanici>\.venvs\adapt-vision"   # yeni terminal açın

# 2) Bağımlılıkları kilitli sürümleriyle kur
uv sync

# 3) Veri kökünü ayarla (git ve OneDrive dışında)
# (.env.example'daki değişkenleri ortamınıza tanımlayın; .env dosyası otomatik okunmaz)
$env:ADAPT_DATA_ROOT = "C:/adapt-data"
$env:ADAPT_FINAL_ROOT = "C:/adapt-final"

# 4) Testler ve stil kontrolü
uv run pytest
uv run ruff check .

# 5) Araçlar
uv run adapt scan-mvtec C:/adapt-data/raw/mvtec_ad --out docs/data_coverage_mvtec.md
uv run adapt env --out artifacts/env.json
```

GPU işleri Google Colab'da çalışır: [notebooks/colab_pilot.ipynb](notebooks/colab_pilot.ipynb) (ADR-003).

## Depo yapısı

```text
src/adapt_vision/
├── config.py        # çalışma zamanı ayarları, veri kökü koruması
├── contracts.py     # dışa aktarılan JSON Schema kaydı
├── domain/          # değişmez Pydantic sözleşmeleri, sözlükler, hata kodları
├── storage/         # hash, atomik manifest, olay günlüğü, SQLite metadata
├── data/            # SplitGuard (final test kapısı), MVTec tarayıcısı
├── execution/       # ortam kaydı, gecikme ölçümü
└── interfaces/      # `adapt` CLI
schemas/             # üretilmiş JSON Schema dosyaları (sözleşme testleri)
tests/               # unit · contracts · leakage · integration
docs/                # protokol, ADR'ler, veri kartı, literatür, risk, Scrum
notebooks/           # Colab pilot
```

Hedef mimari ve sonraki modüller (vision, analysis, policies, agents, evidence, evaluation): [tasarım spec'i](docs/superpowers/specs/2026-11-10-adapt-vision-design.md).

## Proje yönetimi (Scrum)

6 sprint × 2 hafta. Backlog, Definition of Done ve sprint kayıtları [`docs/scrum/`](docs/scrum/) altındadır.

| Sprint | Hafta | Hedef |
|---|---|---|
| S1 | 1–2 | Temel altyapı, sözleşmeler, protokol v0 |
| S2 | 3–4 | Veri pipeline'ı + PatchCore baseline |
| S3 | 5–6 | EfficientAD, metrikler, bozulmalar, eylem kataloğu |
| S4 | 7–8 | Deney yürütücü, baseline politikalar, ajanlar, karar izi UI |
| S5 | 9–10 | D-BADE, dondurma, ana deneyler |
| S6 | 11–12 | Ablation, istatistik, final değerlendirme, teslim |

## Temel belgeler

- [Gereksinimler (needs.md)](needs.md) · [Deney protokolü v0](docs/protocol.md) · [Veri kartı](docs/data_card.md)
- [Literatür matrisi](docs/literature_matrix.md) · [Risk kaydı](docs/risk_register.md) · [Karar kayıtları](docs/decisions/)
