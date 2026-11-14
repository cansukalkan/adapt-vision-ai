# Sprint 5 Planning — Dondurma Öncesi Ajanlar, D-BADE ve Ana Deneyler

**Tarih aralığı:** 5 Ocak 2027 – 18 Ocak 2027 (Hafta 9–10) · erken başlangıç: 12 Kasım 2026
**Sprint hedefi:** Protokol dondurmasına hazır bir sistem kurmak ve ana tekrarlı deneyleri başlatmak. Kapsam:
- Judge, kanıt erişimi (RAG) ve iddia–kanıt doğrulayıcı;
- imza ve yetki tokenı; CAG;
- D-BADE ve B3/B4/B5;
- E0–E4 / B ekseni ön kaydı ve dondurma;
- Colab'da ana deneyler (≥3 seed).

**Çıkış kapısı (needs §22 H9–10):**
- Dondurma kaydı (politika, prompt, protokol, katalog ve kod hash'leri).
- E0–E4 ve B ekseni sonuçları (dev_search; final değil).

## Aşamalar

| Aşama | İş | Bağımlılık |
|---|---|---|
| **5.0 (Colab, PO)** | Capsule politika doğrulaması (E0, E1, E2, B0, B1, B2, B6 × 4 hedef, seed 0) ve ajan token pilotu (`notebooks/colab_sprint5_validation.ipynb`) | Hazır kod (S4) |
| **5A (yerel)** | PB-49 imza + yetki tokenı · PB-50 Judge · PB-28 RAG + claim–evidence · PB-51 CAG | — |
| **5B (yerel)** | PB-30 D-BADE · PB-31 B3/B4/B5 · PB-32 ön kayıt + dondurma (DEC: β, ε, keşif kotası, token bütçesi) | 5.0 sonuçları, 5A |
| **5C (yerel CPU, DEC-006)** | PB-33 ana deneyler: `scripts/run_campaign_local.py`, arka planda; capsule × 3 seed, tile ve metal_nut × seed 0 (DEC-005 §4) · PB-53 Judge kalibrasyonu (PO ≥50 öğe etiketler) | 5B dondurması (protokol v2) |

## Sprint backlog

| PB | Madde | SP | Aşama |
|---|---|---|---|
| PB-49 | Ed25519 ajan kimliği, imzalı mesaj, kısa ömürlü yetki tokenı, imzalı onay | 5 | 5A |
| PB-50 | Judge: deterministik denetim + rubrikli LLM-as-a-Judge | 5 | 5A |
| PB-28 | Kanıt koleksiyonu, hibrit RAG, claim–evidence doğrulayıcı, çekimserlik | 8 | 5A |
| PB-51 | CAG: sabit önek prompt önbelleği, yanıt/gömme önbelleği, sanal maliyet | 3 | 5A |
| PB-30 | D-BADE skorlayıcı, kabul/durma, ampirik fayda/maliyet güncellemesi | 8 | 5B |
| PB-31 | B3 tek ajan, B4 statik çok ajan, B5 dinamik çok ajan + D-BADE | 5 | 5B |
| PB-32 | E0–E4 deney matrisi, ön kayıt (dondurma) dosyası | 5 | 5B |
| PB-33 | Ana tekrarlı deneyler (Colab, ≥3 seed) | 8 | 5C |
| PB-53 | Judge kalibrasyonu: insan etiketli set (≥50), Cohen κ | 3 | 5C |
| | **Toplam** | **50** | |

**Kapsam düşürme sırası:**
1. PB-52 (ağ transportu: HTTP + mTLS, WebSocket; SHOULD) S6'ya ertelenir.
2. PB-34 (insan incelemesi kaydı ve model terfi/rollback) S6'ya ertelenir.

Asgari deney matrisi (needs §12.2) korunur.

## Girdiler (Sprint 4'ten)
- Deney platformu ve baseline politikaları (DEC-004); ajan çekirdeği (ADR-011; S4B1/B2 notları).
- **Retro aksiyonları:**
  1. Token pilotu Colab'da, yerel açık modelle ([ADR-012](../../decisions/ADR-012-local-open-weight-llm.md); ücretli API yok); yanıtlar replay olarak kaydedilir.
  2. Dondurma öncesi 5A tamamlanır.
  3. D-BADE `run_policy` döngüsüne `b5` olarak eklenir; aday kaynağı `run_case` planıdır.
  4. Her Colab işinden önce süre tahmini yapılır.
  5. Plan şablonuna türev/yayın ayrımı ve enum testleri eklenir.

## Riskler
- **Yerel 7B model ilk kez koşacak.** Şemaya uymayan yanıt bir düzeltme denemesinden sonra kural fallback'ine düşer; oranı `llm_calls.csv`'deki `status` ile ölçülür ve raporlanır (ADR-012).
- **Doğrulama koşusu süresi.** Benzersiz yapılandırma sayısına bağlı: tahmini 25–45 deney, her biri ~200–450 s, toplam ~2–4 GPU-saat. Kopmada Run all yeterli; önbellek ortaktır.
- **Judge kalibrasyonu PO emeği gerektirir:** ≥50 öğe etiketlenecek. 5C'de planlanır.

## Platform değişikliği (2026-11-14, DEC-006)

- **Ne değişti:** Colab'dan vazgeçildi; ana deneyler bu bilgisayarda (CPU) koşar. PO'nun yapacağı bir iş yoktur.
- **Hız:** PatchCore-%1 ile deney başına ~4 dk; tahmini toplam 9–11 saat.
- **LLM:** llama.cpp + Qwen2.5-3B-Instruct (GGUF Q4_K_M); şema dilbilgisiyle kısıtlıdır.
- **Protokol:** dondurma v2 ([DEC-006](../../decisions/DEC-006-local-cpu-platform.md)).
- **S5.0 doğrulama tablosu** (T4, %10 coreset) platform karşılaştırması için tarihsel kayıttır; ana sonuçlara karışmaz.
