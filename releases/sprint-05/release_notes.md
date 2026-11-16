# Sürüm Notu: Sprint 5 (`sprint-05-demo`)

**D-BADE araştırma konsolu, ön kayıtlı deney matrisi ve kaynaklı kanıt** · 16 Kasım 2026

![Deneyler: ön kayıtlı matris ve D-BADE karar gerekçesi](screenshots/01-deneyler-matris.png)

## Bu sürümde neler var?

- **D-BADE seçicisi:** Bütçe ve beklenen faydaya göre sıradaki deneyi seçer; umut veren aday yoksa "dur" der. Deney Planlayıcı adayları önerir, D-BADE Karar Uzmanı skorlar.
- **Ön kayıt:** Kurallar, seçiciler, seed'ler, bütçe ve analiz yöntemi hiçbir sonuç görülmeden yazıldı ve donduruldu. Dondurulmuş protokol değişirse matris çalışmaz.
- **Adil maliyet:** Deneyler artık "nominal maliyetle" karşılaştırılıyor. Bu maliyet önbellekten ve çalışma sırasından bağımsız.
- **72 kampanyalık matris:** Bütün kampanyalar çalıştı. Ana sonuç **belirsiz**: D-BADE daha ucuz, ama sabit sıradan iyi olduğu gösterilemedi. Son kazancı da daha küçük. Bunu olduğu gibi raporladık.
- **Tek seferlik doğrulama:** İkinci geliştirme bölümü (`dev_confirm`) bir kez kullanıldı. Kazançların büyük kısmı (29/35) doğrulamada da sürdü.
- **Deneyler sekmesi:**
  - matris özeti;
  - güven aralığı grafiği;
  - her kampanya için "neden bu aday, neden diğerleri değil" karar tablosu.
- **Kanıt:**
  - Kanıt Araştırmacısı rapordaki iddialar için lisanslı açık yayın özetlerinde pasaj arar.
  - Denetçi her iddianın dayanağını denetler.
  - Bakım Danışmanı inceleme önceliği önerir.
  - Bulunamayan kanıt "kanıt yok" diye görünür.
- **30/30 ajan gerçek işte.**

## Ekran görüntüleri

| Görüntü | Ne gösteriyor? |
|---|---|
| [01-deneyler-matris](screenshots/01-deneyler-matris.png) | Matris özeti, güven aralığı grafiği, belirsiz sonuç uyarısı; D-BADE kampanyasının nominal maliyet eğrisi ve karar tablosu |
| [02-ajanlar-2d-06s](screenshots/02-ajanlar-2d-06s.png) | 2D pano: 30 ajanın gerçek son işi (D-BADE "dur", Kanıt Araştırmacısı, Bakım Danışmanı) |
| [03-muayene-kanit](screenshots/03-muayene-kanit.png) | Muayene: iddialar, kaynaklı pasajlar, "kanıt yok" işareti, bakım önerisi |

## Yenilikler (Sprint 4'e göre)

| Alan | Yenilik |
|---|---|
| Deney | `experiments/cost.py` (nominal maliyet), `dbade.py`, `selector.py` (adım adım seçim), `protocol.py`, `analysis.py`, `confirm.py` |
| Komutlar | `adapt experiment calibrate-cost / priors / matrix / confirm / analyze`, `adapt protocol status / freeze` |
| Protokol | `configs/protocol/protocol_v1.json` (donduruldu), `cost_calibration.json`, `priors_v1.json` |
| Kanıt | `evidence/` (BM25 arama, iddia denetimi, bakım önerisi), `configs/evidence/sources.json`, `scripts/build_evidence_sources.py` |
| Veri tabanı | Migration 0006: `campaigns.protocol_id`, `confirmations` |
| API | `/api/experiments/matrix`; vaka ayrıntısında `evidence`, `advice`; kampanyada karar izi |
| Arayüz | Deneyler: matris konsolu ve karar gerekçesi; Muayene: kanıt ve öneri bölümü; ofiste `current_sprint` 5 |

## Sürüm kimlikleri

| | |
|---|---|
| Git etiketi | `sprint-05-demo` |
| Şema | Alembic `0006` |
| Protokol | `protocol_v1`, özet `6f148b6143226a38…` |
| D-BADE | `dbade-v1` (β 0,5, ε 0,05, w 0,5) |
| Maliyet modeli | `nominal-cost-v1`; nominal bütçe 22,1 sn |
| Kanıt | `evidence_v1` (5 kaynak, 31 pasaj), `bm25-v1` |

## Bilinen sınırlar

- Tek kategori, 3 seed: güçlü genelleme yok.
- LLM tabanlı seçiciler (B3/B4) ve TPE (B2) çalıştırılmadı.
- Docker paketi bu sprintte yeniden kabul testinden geçirilmedi.
