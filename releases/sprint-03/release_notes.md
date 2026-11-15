# Sürüm Notu: Sprint 3 (`sprint-03-demo`)

**Veri sağlığı, deney masası, 60 dakikalık oturum kuralı ve yedekten geri yükleme** · 15 Kasım 2026

![Deneyler sekmesi](screenshots/01-deneyler.png)

## Bu sürümde neler var?

- **Üçüncü bölüm: Deneyler** (http://127.0.0.1:8000/deneyler/). Bu sekmede:
  - çalışma oturumu açılır;
  - deney kampanyası başlatılır;
  - veri sağlığı raporu, denenen adaylar ve kalite–maliyet eğrisi görülür.
- **Veri sağlığı:** Veri Uzmanı her görüntüyü tarar: açılabilirlik, boyut, bulanıklık, pozlama, yakın tekrar ve bölümler arası çakışma. Engelleyici sorun varsa o kategoride deney açılamaz. Karantina yalnız kayıttır; ham dosyaya dokunulmaz.
- **Deney kampanyası:** Üç seçici (B0 sabit sıra, B1 rastgele, B6 kural) önceden yazılmış 6 eylemlik katalogdan en fazla 4 aday dener. Her aday kabul kapısından geçer: en az +0,005 kazanım ve temiz görüntülerde en fazla 0,01 düşüş.
- **Araştırma & Deney departmanı gerçek işte:** Hata Analisti, Deney Planlayıcı ve Deney Sunucusu artık Ajanlar sekmesinde gerçek kampanyalarda çalışıyor.
- **60 dakikalık oturum:** 55. dakikadan sonra yeni deney başlamaz. 60. dakikada oturum kapanır. Yarım kalan kampanya bir sonraki oturumda kaldığı yerden sürer.
- **Yedek:** `adapt backup create` / `adapt backup verify`. Doğrulama, yedeği geçici boş bir veri tabanına yükler ve karşılaştırır.

## Ekran görüntüleri

| Görüntü | Ne gösteriyor? |
|---|---|
| [01-deneyler](screenshots/01-deneyler.png) | Deneyler sekmesi: oturum çubuğu (55. dakika çizgisi), 9 kampanyalık pilot, B0 · aydınlatma kayması kampanyasının eğrisi ve adayları, veri sağlığı kartları |
| [02-ajanlar-kampanya-08s](screenshots/02-ajanlar-kampanya-08s.png), [20s](screenshots/02-ajanlar-kampanya-20s.png), [40s](screenshots/02-ajanlar-kampanya-40s.png) | CANLI: arayüzden başlatılan kampanyada Araştırma & Deney departmanı çalışıyor |
| [03](screenshots/03-oturum-55dk-kampanya-duraklar.png) · [04](screenshots/04-oturum-55dk-yeni-is-yok.png) · [05](screenshots/05-oturum-60dk-kapandi.png) · [06](screenshots/06-yeni-oturumda-kaldigi-yerden.png) | Gerçek 60 dakika testi: 55. dakikada duraklama, yeni işin reddi, 60. dakikada kapanış, yeni oturumda kaldığı yerden devam ([kabul kaydı](acceptance.md)) |

## Yenilikler (Sprint 2'ye göre)

| Alan | Yenilik |
|---|---|
| Veri | `data/health.py`, `data/phash.py` (kalibre yakın tekrar), `data/fault_injection.py`; `adapt data health`, `adapt data fault-injection` |
| Deney | `experiments/` (koşullar, aday değerlendirici, seçiciler, kampanya, rapor); `adapt experiment start/report` |
| Oturum | `storage/sessions_repo.py`; `adapt session start/status/pause/resume/close` |
| Yedek | `storage/backup.py`; `adapt backup create/verify` |
| Ajanlar | `agents/campaign_pipeline.py`; worker iş türüne göre sahiplenir (oturum yoksa kampanya almaz) |
| Veri tabanı | Migration 0004: `health_runs`, `quality_issues`, `dataset_versions`, `campaigns`, `campaign_candidates`; oturumda duraklatma alanları |
| API | `/api/data-health`, `/api/sessions`, `/api/campaigns`, `/api/experiments/catalog` |
| Arayüz | Deneyler sekmesi; ofiste Sprint 3 rolleri artık gerçek işte (`current_sprint`) |
| Düzeltme | Uzun deney adımında "Ajan süreci kapalı" uyarısı yanlışlıkla çıkıyordu. Artık iş kirası geçerliyse süreç çevrim içi sayılıyor. |
| Düzeltme | Oturum kapısının reddettiği kampanya aynı oturumda tekrar tekrar alınıyordu (duraklat-al döngüsü). Artık o oturuma ertelenir ve yeni oturumda kaldığı yerden sürer. |
| Düzeltme | Geç okunan oturum, okunma anında değil tam 60. dakikada kapanmış sayılır. |

## Sürüm kimlikleri

| | |
|---|---|
| Git etiketi | `sprint-03-demo` |
| Şema | Alembic `0004` |
| Split | `split_v1`, içerik özeti `d3aec4edee3c6bc5…` |
| Katalog | `catalog_v1` ([DEC-004](../../docs/decisions/DEC-004-action-catalog-and-guardrails.md)) |
| Koşullar | `conditions-v1` |
| Veri sağlığı | `health-v2+quality_rules_v1+near_dup_v2-gray64-mad-selfcal2x` |

## Bilinen sınırlar

- Ajanlar kural tabanlıdır, LLM kullanılmaz.
- Pilot tek seed ve tek kategoridir; seçiciler arasında üstünlük iddia edilmez ([s3_findings.md](../../docs/results/s3_findings.md)).
- Pilotta deney süreleri paylaşılan önbellekten etkilenir; maliyet karşılaştırması Sprint 5'te düzeltilecek (PB-46).
- Bulanıklık kuralı karanlık görüntüleri de bulanık sayar (precision 0,50; PB-48).
