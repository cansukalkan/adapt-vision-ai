# Sprint 4 Planning — Deney Platformu, Baseline Politikaları ve Ajan Çekirdeği

**Tarih aralığı:** 22 Aralık 2026 – 4 Ocak 2027 (Hafta 7–8) · erken başlangıç: 12 Kasım 2026
**Sprint hedefi:** İki aşamalı bir hedef:
1. **Ajanlardan bağımsız deney platformu.** Bütçe defteri, ortak deney önbelleği, zaman aşımı, kopmada yeniden oynatma ve baseline politikaları (E0, E1, E2, B0, B1, B2, B6) aynı dondurulmuş katalog ve aynı kurallarla çalışır.
2. **Ajan çekirdeği** (ADR-011): sözleşmeler, A2A veri yolu, TAG yönlendirmesi, LLM yönlendirici ve fallback, MCP araç geçidi, Supervisor ve koşullu roller, Streamlit karar izi ekranı.

**Çıkış kapısı (needs §22 H7–8):**
- Kapsam düşürme kapısı (H7).
- Ajanlardan bağımsız çalışan deney platformu.
- Farklı senaryolarda en az 3 farklı dinamik yönlendirme izi.

**Uygulama planları:**
- Aşama A: [`2026-11-12-sprint-4a-platform-policies.md`](../../superpowers/plans/2026-11-12-sprint-4a-platform-policies.md)
- Aşama B1 (ajan temeli: PB-45, PB-26, PB-46, PB-47): [`2026-11-12-sprint-4b1-agent-foundation.md`](../../superpowers/plans/2026-11-12-sprint-4b1-agent-foundation.md)
- Aşama B2 (MCP, Supervisor + roller, Streamlit: PB-48, PB-27, PB-29): [`2026-11-12-sprint-4b2-supervisor-mcp-ui.md`](../../superpowers/plans/2026-11-12-sprint-4b2-supervisor-mcp-ui.md)

## Girdiler (Sprint 3'ten)
- **Dondurulmuş katalog:** `actions_v1`, `b5df7964…`, PatchCore arama ailesi. Toleranslar ve bütçe DEC-003'tedir.
- **Retro aksiyonları:**
  1. Kalite sinyali → göreli drift. [DEC-004](../../decisions/DEC-004-policy-run-protocol.md) §1'de sonuç görülmeden karara bağlandı.
  2. Colab işi öncesi süre tahmini `pilot_costs.csv` ile yapılır.
  3. Protokol birimleri testte sabitlenir: bütçe birimi, önbellek anahtarı, aktivasyon sınırları.
  4. ADR-011 kapsamı yüzünden kapsam düşürme sırası baştan yazılır (aşağıda).
  5. Token bütçesi S4 ajan pilotunda ölçülür.

## Sprint backlog

| PB | Madde | SP | Aşama |
|---|---|---|---|
| PB-24 | Bütçe defteri, ortak deney önbelleği, süreç izolasyonu + zaman aşımı, yeniden oynatmayla devam | 8 | A |
| PB-25 | Politika arayüzü + E0, E1, E2, B0, B1, B2 (TPE), B6 (kural) | 8 | A |
| PB-45 | Ajan sözleşmeleri (AgentCard, A2AEnvelope, AgentTask, ToolCall/Result, LLMCallRecord, CapabilityToken) | 3 | B |
| PB-26 | LLM adapter, ModelRouter (zincir), prompt registry, token bütçe kapısı, kural tabanlı fallback | 8 | B |
| PB-46 | A2A veri yolu: görev yaşam döngüsü, aktarım, sürümlü CaseState | 5 | B |
| PB-47 | TAG: yetenek sözlüğü + görev dağıtım grafı | 3 | B |
| PB-48 | MCP: ToolSpec kaydı, ToolGateway, MCP sunucusu (in-memory + stdio) | 5 | B |
| PB-27 | Supervisor durum makinesi + koşullu roller + karar izi kaydı | 8 | B |
| PB-29 | Streamlit: Ajan Karar İzi + Deney Konsolu | 5 | B |
| | **Toplam** | **53** | |

**S5'e aktarılanlar** (ADR-011 yerleşiminden sapma; gerekçe: S4 hızı yaklaşık 34–45 SP):
- PB-28: RAG ve claim–evidence doğrulayıcı;
- PB-49: imza ve yetki tokenı;
- PB-50: Judge.

Üçü de protokol dondurmasından önce, S5'in ilk haftasında yapılacak. B5 ve D-BADE bunlara ihtiyaç duyar.

**Kapsam düşürme sırası (S4 içinde):** Önce PB-29'un Deney Konsolu ekranı, sonra PB-48'in stdio sunucusu ertelenir. Karar izi ekranı ve in-memory MCP geçidi çıkış kapısı için korunur.

## Riskler
- **Optuna yeni bağımlılık.** TPE seed'li ve tek iş parçacıklı koşulursa deterministiktir; yeniden oynatma testi bunu sınar.
- **Süreç izolasyonunun Colab'daki ek yükü.** Torch ve Anomalib içe aktarımı yaklaşık 10–15 s sürer ve deney ölçümünün dışında kalır. Ana deneylerden önce S5'in capsule doğrulamasında ölçülecek.
- **Token bütçesi bilinmiyor.** S4 ajan pilotunda ölçülecek (DEC-003 §6).
