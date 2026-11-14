# DEC-006 — Yürütme platformu: yerel CPU, PatchCore-%1, llama.cpp + Qwen2.5-3B (protokol v2)

- **Durum:** Kabul edildi · 2026-11-14
- **Tetikleyen:** PO kararı (2026-11-14): Colab kullanılmayacak, her şey bu bilgisayarda çalışacak. Önceki gün Colab GPU oturumu açılamadı.
- **Değiştirdiği:** DEC-005'in platform, katalog, bütçe ve LLM kısımları. DEC-005'in politika tanımları (B3/B4/B5, D-BADE formülü, β, ε, n0, keşif kotası, negatif pay kuralı), deney matrisi ve toleranslar geçerlidir.
- **Manifest:** [`configs/freeze/protocol_freeze_v2.json`](../../configs/freeze/protocol_freeze_v2.json). `protocol_freeze_v1` hiç koşulmadı ve tarihsel kayıttır.
- **İlgili:** DEC-003, DEC-004, DEC-005, ADR-012; needs §7.1, §11.2–§11.3, §12.2

## Görülmüş sonuçlar (şeffaflık)

- S3 sonuçları ve S5.0 doğrulama tablosu (T4, PatchCore-%10) görülmüştü.
- Bu kararın hız testleri tek koşudur: capsule, seed 0, dev_search (aşağıda).

Platform kararı hız ölçümüne dayanır. Seçim sırasında hiçbir politika karşılaştırması yapılmadı.

## 1. Platform

| Bileşen | Değer |
|---|---|
| Donanım | Intel Core Ultra 7 155H (16 çekirdek), 32 GB RAM, NVIDIA GPU yok |
| Hesaplama | PyTorch CPU (2.15). Intel Arc hızlandırması denenmedi: indirme süresi yüksekti; aşağıdaki değişiklik yeterli hızı sağladı |
| Konum | `C:/adapt-data/work/{bundle, cache_v2, runs_v2}` (OneDrive dışı, ADR-004) |
| Yürütme | `scripts/run_campaign_local.py`, arka planda; kaldığı yerden sürer. PO'nun yapacağı bir iş yoktur |

Colab önbelleği (Drive) bu bilgisayardan erişilebilir değildir ve donanım farklıdır. Bütün ana deneyler bu platformda sıfırdan koşar; platformlar karıştırılmaz.

## 2. Model: PatchCore-%1 (WideResNet-50 korunur)

Hız testi (capsule, seed 0, dev_search, CPU; tek koşu):

| Yapılandırma | Süre | Temiz | Işık s1/s2 | Blur s1/s2 | Çözünürlük s1/s2 |
|---|---|---|---|---|---|
| WRN50, coreset %10 | 666 s | 0,987 | 0,92 / 0,85 | 0,90 / 0,57 | 0,86 / 0,33 |
| **WRN50, coreset %1** | **134 s** | 0,985 | 0,93 / 0,86 | 0,87 / 0,58 | 0,80 / 0,32 |
| ResNet-18, coreset %1 | 111 s | 0,977 | 0,75 / 0,84 | 0,82 / 0,56 | 0,83 / 0,44 |

- Süre büyük ölçüde coreset seçimine gidiyor: 224 bin parça üzerinde açgözlü k-center, ve bu adım backbone'dan bağımsız.
- %1 oranı PatchCore makalesindeki "PatchCore-1%" yapılandırmasıdır (Roth vd., CVPR 2022). Makalede %10'a çok yakın doğruluk raporlanır.
- ResNet-18 ek kazanç sağlamadı ve ışık koşulunda belirgin biçimde kötüleşti. Reddedildi.
- **Başlangıç (E0):** `{"coreset_ratio": 0.01}`.

## 3. Katalog v2 ve bütçe

**Eylemler:** veri eylemleri (D) aynen korunur.
- `m_pc_coreset_001` artık başlangıçla aynıdır; yerine `m_pc_coreset_005` gelir.
- `m_pc_coreset_025` CPU'da çok pahalıdır; yerine makale varsayılanı `m_pc_coreset_010` gelir.
- `m_pc_neighbors_3` korunur.
- B0 sırasında ve B6 kuralında aynı eşleme uygulanır: "büyük bank önce" → %10, "küçük bank" → %5. Eşleme sonuç görülmeden yapıldı.

**Pilot:** [`pilot_local.csv`](../scrum/sprint-5/pilot_local.csv): capsule, seed 0, başlangıç + 7 eylem, CPU. Üst maliyet = ölçülen en kötü değer × 1,5 (DEC-003 kuralı). Katalog `configs/action_catalog_v2.json` olarak donduruldu (SHA `9b3ec5ce…31c1`). Pilot deneyleri ana önbelleğe kopyalandı; ana koşularda yeniden hesaplanmaz.

**Bütçe birimi:** GPU yoktur; bütçe `wall_seconds` ile ölçülür. Değer, DEC-003'ün 2 GPU-saatlik bütçesinin aynı sıkılıktaki karşılığıdır:

```text
B_wall = 7200 × Σ(v2 fit eylemi duvar-saati üst tahmini) / Σ(v1 fit eylemi GPU üst tahmini)
       = 7200 × 3133,2 / 3654,5 = 6173,1 s
```

Kural `scripts/freeze_protocol.py` içinde kodludur. Token bütçesi (60 bin / 60 bin), `max_fits` (8) ve toleranslar DEC-005 ile aynıdır.

**Ölçüm notu:** Duvar saati, aynı anda başka iş yapılırsa uzar. Kampanya sırasında bilgisayarda başka ağır iş çalıştırılmaz; deneyler sıralı koşar, paralel koşu yoktur. Bütçe aşımı `spent` içinde görünür (DEC-004).

## 4. D-BADE öncülleri (v2)

Öncüller aynı pilottan, aile düzeyinde türetilir (`scripts/derive_dbade_priors.py` → `configs/policies/dbade_v2.json`):

- **D:** mu +0,0709 · sigma 0,0246 · n 4
- **M:** mu +0,0083 · sigma 0,0114 · n 3

β, ε, n0 ve keşif kotası DEC-005 ile aynıdır.

**Sınırlılık:** Öncüller capsule seed 0'dan gelir ve bu blok ana matriste de vardır. Bu örtüşme DEC-005'teki gibi raporda belirtilir.

## 5. LLM: llama.cpp + Qwen2.5-3B-Instruct (GGUF Q4_K_M)

| Seçenek | Karar |
|---|---|
| Qwen2.5-7B (HF, 15 GB) | Reddedildi: yerel ağ ~0,2–0,6 MB/s, indirme ~20 saat; CPU'da üretim çok yavaş |
| Qwen2.5-7B GGUF (4,7 GB) | Reddedildi: indirme 3–6 saat; CPU'da çağrı başına ~50 s |
| **Qwen2.5-3B GGUF Q4_K_M (2,1 GB)** | **Seçildi:** 6 paralel bağlantıyla ~2 saatte iner; çağrı başına ~15–25 s |

- **Lisans:** Qwen Research License; ticari olmayan araştırma kullanımına izin verir. Bitirme projesi bu kapsamdadır.
- **Sürüm pini:** `Qwen/Qwen2.5-3B-Instruct-GGUF@7dabda4d…`, dosya SHA-256 `626b4a66…c62d` (`configs/agents/models_cpu.json`). Yüklemede doğrulanır; eşleşmeyen dosya kullanılmaz.
- **Çözümleme:** `temperature 0`, seed 0. **JSON şeması dilbilgisiyle kısıtlanır** (llama.cpp `response_format`). ADR-012'deki "kısıtlı çözümleme yok" maddesi bu platformda geçerli değildir; şema dışı çıktı üretilemez. Doğrulama, düzeltme denemesi ve kural fallback'i yine `LLMGateway`'dedir.
- **Planner sınırı** (katalog enum'u + kod süzgeci) aynen geçerlidir.
- **Overhead:** LLM süresi deney bütçesine yazılmaz; ajan overhead'i olarak `latency_seconds` ve token sayılarıyla ayrı raporlanır (needs §13).

## 6. Yürütme sırası ve süre

**Tur 1** — LLM gerektirmeyen politikalar (e0, e1, e2, b0, b1, b2, b6). Sıra: capsule seed 0, 1, 2 → tile seed 0 → metal_nut seed 0.

**Tur 2** — b3, b4 ve b5 (model indikten sonra), aynı sırayla.

Politikalar birbirinden bağımsızdır (DEC-004). Sıra sonuçları değiştirmez; yalnız önbellek kullanımını belirler.

**Süre tahmini:** yaklaşık 130–150 benzersiz deney × ~4 dk ≈ **9–11 saat**. Tur 2'nin LLM overhead'i yaklaşık 1–2 saattir.
