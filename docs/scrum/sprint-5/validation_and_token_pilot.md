# S5.0 — Politika doğrulaması ve token pilotu (dev_search; final değil)

## 1. Politika doğrulaması (Colab T4; capsule, seed 0)

Notebook: `notebooks/colab_sprint5_validation.ipynb`. Değer: incumbent Q (DEC-004; temizde clean AUROC, bozulmada s1/s2 ortalaması).

| Hedef | e0 | e1 | e2 | b0 | b1 | b2 | b6 |
|---|---|---|---|---|---|---|---|
| clean | 0.9773 (policy_stop) | 0.9949 (policy_stop) | 0.9949 (patience) | 0.9848 (patience) | 0.9975 (max_fits) | 0.9949 (patience) | 0.9949 (patience) |
| lighting | 0.8902 (policy_stop) | 0.9975 (policy_stop) | 0.8902 (patience) | 0.9874 (patience) | 0.9975 (budget_exhausted) | 0.8902 (patience) | 0.9975 (patience) |
| blur | 0.7323 (policy_stop) | 0.8460 (policy_stop) | 0.7323 (patience) | 0.8081 (patience) | 0.8295 (max_fits) | 0.7715 (patience) | 0.8460 (budget_exhausted) |
| resolution | 0.6174 (policy_stop) | 0.7980 (policy_stop) | 0.6174 (patience) | 0.7828 (budget_exhausted) | — | — | — |

- **25/28 satır tamamlandı.** Çözünürlükte b1, b2 ve b6 süre nedeniyle durduruldu (PO kararı, 2026-11-13). Bu satırlar PB-33 ana koşularında seed 0 ile aynı ortak önbellekten koşulacak.
- Önbellekte 38 benzersiz deney var (`Drive/adapt-vision/cache/capsule/seed0`).
- **Doğrulanan davranışlar:**
  - 5 durma nedeninden 4'ü gözlendi (policy_stop, patience, max_fits, budget_exhausted). `no_feasible_action` gözlenmedi.
  - Bütçe defteri 2 GPU-saatlik sınırda durdu.
  - Model-yalnız arama (e2) veri kayması karşısında beklendiği gibi kazanç üretmedi.
- **Süre:** çözünürlük satırları uzun sürdü, çünkü her deney ağır ön işleme içeriyor (flatfield ve yeniden boyutlandırma; her biri 15–20 dk). 5C notebook başlığındaki süre tahmini bu gözleme göre yapılır.
- Seed 0 tek tekrardır; politika karşılaştırması iddiası değildir.

## 2. Token pilotu (girdi tarafı; yerel, model ağırlığı indirilmeden)

**Yöntem değişikliği (PO, 2026-11-13).** Colab oturumu tekrar tekrar koptu. Yerel ağ yaklaşık 0,2 MB/s olduğundan 15 GB'lık ağırlık indirilemedi. Bu yüzden pilotun girdi tarafı yerelde ölçüldü:

- Her rolün gerçek prompt'u, sabitlenmiş revizyondaki Qwen tokenizer'ı ve sohbet şablonuyla sayıldı (`LocalHFClient` ile aynı biçim).
- Üretim yapılmadı; geçit kural fallback'ine düştü.
- Ajanların okuduğu E0 deneyi CPU'da yeniden üretildi (`C:/adapt-data/work/cache`). Bu önbellek Colab önbelleğiyle karıştırılmaz.

**Model revizyonu:** `Qwen/Qwen2.5-7B-Instruct@a09a35458c702b33eeacc393d103063234e8bc28`

| Hedef | LLM çağrısı | Girdi token (toplam) | Çıktı üst sınırı |
|---|---|---|---|
| clean | 3 | 2 496 | 3 × 1 024 |
| lighting | 3 | 2 828 | 3 × 1 024 |
| blur | 3 | 2 786 | 3 × 1 024 |
| resolution | 3 | 2 786 | 3 × 1 024 |

- Vaka başına 3 LLM çağrısı yapılır: failure_analysis, planner ve judge rubriği. Tek çağrıda en çok 1 060 girdi tokenı ölçüldü.
- **Vaka başına en kötü durum** (her çağrıda bir şema düzeltme denemesi): 2 × (2 828 + 3 072) ≈ **11 800 token**. Token bütçesi bu üst sınırla 5B dondurma DEC'inde sabitlenir. Bütçe gerçek kullanımı kısıtlamaz.
- **Ölçülmeyenler:** gerçek çıktı uzunluğu, şemaya uyma oranı ve gecikme. Bunlar PB-33'ün ilk Colab koşusunda `llm_calls.csv` ile ölçülür ve raporlanır (ADR-012 sınırlılığı). Yanıtlar `Drive/llm_replay`'e kaydedilir.
