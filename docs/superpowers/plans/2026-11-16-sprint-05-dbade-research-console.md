# Sprint 5: D-BADE Araştırma Konsolu — Tasarım ve Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal (needs §22 S5, §29.2):** Veri ve model adaylarını bütçeyle seç → kısa adayları çalıştır → incumbent, karar gerekçesi ve maliyet grafiğini göster → duraklat / sürdür. Protokol dondurulur; E0–E4 ve zorunlu seçiciler (B0, B1, B6, B5) çalışır. Final test açılmaz; sonuç uydurulmaz.

**Karar:** [DEC-007](../../decisions/DEC-007-dbade-protocol-preregistration.md). Ön kayıt, hiçbir Sprint 5 kampanyası çalışmadan önce yazıldı.

## Tasarım özeti

### A. Nominal maliyet (PB-46)
- `experiments/cost.py`: bir yapılandırmanın gerektirdiği özellik anahtarları kümesi; E0 kümesinden fark; kalibre sabitlerle nominal saniye.
- `adapt experiment calibrate-cost`: soğuk önbellekte kısa ölçüm → `configs/protocol/cost_calibration.json`.
- Kampanya bütçesi ve D-BADE nominal maliyeti kullanır; gerçek süre ayrıca kaydedilir.

### B. Seed ve seçici arayüzü
- Seed → banka / referans örneklemesi, kalite sinyali örneklemesi, rastgele sıra.
- Seçici arayüzü adım adım çalışır: `sonraki(durum, kalanlar) → (eylem | dur, gerekçe, skor tablosu)`. Sabit sıralı seçiciler aynı arayüze sarılır.
- Yeni seçiciler: `fixed_data` (E1), `fixed_model` (E2).

### C. D-BADE (PB-31)
- `experiments/dbade.py`: prior tablosu, kova, skor, kampanya içi güncelleme, Stop.
- `adapt experiment priors`: tile ve zipper'da tek eylemli ölçümler → `configs/protocol/priors_v1.json`.
- Ablation'lar: `dbade_noq`, `dbade_nocost`.
- Karar izi: her adımda bütün adayların `mu`, `sigma`, maliyet, skor ve seçilmeme gerekçesi kaydedilir.
- Ofis: Deney Planlayıcı adayları önerir, **D-BADE Karar Uzmanı** skorlar ve seçer (gerçek işe bağlanır).

### D. Protokol dondurma ve matris (PB-32)
- `configs/protocol/protocol_v1.json` + `adapt protocol freeze / status`. Dondurulmuş protokolün özeti her kampanyaya yazılır.
- `adapt experiment matrix`: 72 kampanyayı sıraya alır. 60 dakikalık oturum kuralı geçerlidir; matris birkaç oturuma yayılabilir.
- Aynı (seçici, koşul, seed) ikinci kez sıraya alınmaz.

### E. `dev_confirm` (PB-47)
- `adapt experiment confirm`: her kampanyanın son incumbent'ı ve E0, bir kez. İkinci çalıştırma reddedilir. Migration 0006: `confirmations`.

### F. Analiz ve konsol (PB-33)
- `experiments/analysis.py`: `AUC_norm`, eşleştirilmiş farklar, hücre düzeyinde bootstrap güven aralığı, Holm.
- `adapt experiment analyze` → `docs/results/s5_matrix.md` ve JSON.
- Deneyler sekmesi:
  - matris ilerlemesi;
  - seçici karşılaştırma grafiği (kalite–nominal maliyet);
  - **karar gerekçesi paneli:** D-BADE'nin her adımdaki skor tablosu ve "neden bu, neden diğerleri değil".

### G. Kanıt (PB-34)
- `configs/evidence/sources.json`: açık yayınlar, lisans ve kısa pasajlar.
- `evidence/`: BM25 arama, Kanıt Araştırmacısı, iddia–kaynak doğrulayıcı, Bakım Danışmanı (kural tabanlı öneri).
- Vaka zincirine bağlanır; ofiste üç rol gerçek işe geçer (30/30).

## Görevler
1. DEC-007, plan ve protokol taslağı (sonuç görülmeden commit).
2. Nominal maliyet modeli ve kalibrasyon (+ testler).
3. Seed'li değerlendirici, adım adım seçici arayüzü, E1 / E2 (+ testler).
4. D-BADE, prior ölçümü, ablation'lar, karar izi, ofiste D-BADE rolü (+ testler).
5. Protokol dondurma, matris sıralayıcı; matrisin çalıştırılması (oturumlar).
6. `dev_confirm` tek seferlik doğrulama (migration 0006).
7. Analiz raporu ve Deneyler konsolu; ekran görüntüleri.
8. Kanıt koleksiyonu, Kanıt Araştırmacısı, Bakım Danışmanı, iddia doğrulayıcı (+ testler).
9. Kabul, belgeler, `sprint-05-demo`.
