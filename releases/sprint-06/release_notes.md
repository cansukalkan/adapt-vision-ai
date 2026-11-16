# Sürüm Notu: Sprint 6 (`sprint-06-demo`)

**Tez ve sunuma hazır bütünleşik ürün: final değerlendirme, geri dönüş, yeniden üretim, temiz kurulum** · 16 Kasım 2026

## Bu sürümde neler var?

- **Final değerlendirme (bir kez):**
  - Değerlendirilecek 87 madde final test açılmadan dondurulup commit edildi.
  - Final test, kendi ayrı alanından ve manifest doğrulamasıyla bir kez ölçüldü; ikinci çalıştırma reddediliyor.
  - Sonuç: D-BADE final testte de sabit sıradan iyi değil (−0,039, anlamlı değil). Bunu olduğu gibi raporladık.
- **Muayene modelinin final başarısı:**

  | Kategori | MobileNetV3 + patch-NN | Klasik referans |
  |---|---|---|
  | capsule | 0,842 | 0,770 |
  | tile | 0,909 | 0,952 (bu kez klasik daha iyi) |
  | zipper | 0,784 | 0,676 |

- **Sürüm geri dönüşü:** `adapt model promote / rollback`. Her geçişte normal bankanın dosya özeti doğrulanıyor; uyuşmazsa geçiş reddediliyor.
- **Yeniden üretim:** `adapt experiment reproduce`. 3 kampanya boş önbellekle sıfırdan hesaplandı ve sonuçlar birebir aynı çıktı.
- **Dayanıklılık:** Worker, veri tabanı bağlantısı koparsa artık kapanmıyor, yeniden bağlanıyor.
- **Kayıt oynatma hızı:** 1× / 4× / anında.
- **Temiz kurulum:** Boş bir veri tabanıyla tek komutluk Docker kurulumu, durdur/başlat ve `down`/`up` testleri geçti.
- **Performans:** Ağır hesaplama sürerken ofisin FPS'i değişmiyor; düşük güç ve 2D modları çalışıyor.

## Ekran görüntüleri ve kayıtlar

| Dosya | Ne gösteriyor? |
|---|---|
| [screenshots/01-kayit-aninda-08s.png](screenshots/01-kayit-aninda-08s.png) | Kayıt "anında" hızla oynatıldı; Kanıt Araştırmacısı'nın gerçek sonucu |
| [final_run.log](final_run.log) | Final değerlendirmenin tek çalışması (87 madde, 98 sn) |
| [rollback.log](rollback.log) | v1 → v2 → v1 geri dönüş kanıtı |
| [reproduce.json](reproduce.json) | Boş önbellekle yeniden üretim (3/3) |
| [performance.json](performance.json) | FPS / CPU / bellek: boşta ve ağır yük altında |
| [docker_clean_install.log](docker_clean_install.log) | Temiz kurulum kabulü (7/7) |

## Yenilikler (Sprint 5'e göre)

| Alan | Yenilik |
|---|---|
| Final | `evaluation/final.py`, `final_report.py`; `adapt final freeze / run --once / report`; migration 0007 (`final_runs`); `configs/protocol/final_v1.json` |
| Model | `vision/registry.py`; `adapt model list / register / promote / rollback`; `configs/models/registry.json` |
| Deney | `experiments/reproduce.py`; `adapt experiment reproduce` |
| Worker | Veri tabanı bağlantısı koparsa yeniden bağlanma (1–30 sn artan bekleme) |
| Ofis | Kayıt oynatma hızı |
| Paket | `docker/compose.clean-test.yaml` (temiz kurulum testi için ayrı hacim) |
| Betikler | `scripts/rollback_demo.sh`, `scripts/performance_report.ps1` |
| Belgeler | `docs/results/final_findings.md`, `docs/literature_matrix.md`, `docs/delivery_package.md` |

## Sürüm kimlikleri

| | |
|---|---|
| Git etiketi | `sprint-06-demo` |
| Şema | Alembic `0007` |
| Protokol | `protocol_v1` (`6f148b61…`) |
| Final paketi | `final_v1` (`f880d9cb…`), çalışma `final_9483e5e964` |
| Etkin muayene modeli | `v1` (Sprint 2 dondurulmuş modeli) |

## Bilinen sınırlar

- Docker imajı 3,47 GB (PB-49 yapılmadı).
- 3D ofis headless ölçümde yaklaşık 23 FPS; 30 FPS hedefi tutmadı. Düşük güç ve 2D modları çalışıyor.
- Tek kategori, tek veri seti; LLM yok.
