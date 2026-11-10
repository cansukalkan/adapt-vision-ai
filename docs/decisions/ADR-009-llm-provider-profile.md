# ADR-009 — LLM sağlayıcısı, rol katmanları ve veri paylaşım profili

- **Durum:** Kabul edildi · 2026-11-10 · ADR-005'in açık kararını kapatır (PB-17)
- **İlgili gereksinimler:** NFR-08, NFR-09, FR-09, FR-15; needs §9.2, §10, §20, §25

## Karar

1. **Sağlayıcı:** Anthropic Claude, ADR-005'teki `LLMClient` adapter'ı arkasında. Domain, politika ve değerlendirme kodu sağlayıcıyı doğrudan import etmez.
2. **Rol katmanları (model kademesi):**
   | Kademe | Roller | Gerekçe |
   |---|---|---|
   | Akıl yürütme | Supervisor, Failure Analysis, Hypothesis/Experiment Planner, Validation/Critic | Hipotez üretimi ve iddia denetimi kalite gerektirir |
   | Hafif | Evidence Research (pasaj özetleme), Maintenance Support (rapor biçimleme) | Yüksek hacim, düşük karmaşıklık |
   | LLM yok | D-BADE Decision, Experiment Runner, Data Reliability ölçümleri, bütçe/izin/split kapıları | Deterministik kod (needs §10) |
3. **Kesin model kimlikleri** Sprint 4'te (PB-26) güncel model listesi doğrulanarak `configs/agents/models.yaml` içine sabitlenir. Deney boyunca model kimliği değişmez; değişirse yeni protokol sürümü gerekir.
4. **Veri paylaşım profilleri:**
   | Profil | Gönderilebilir | Gönderilemez |
   |---|---|---|
   | `public_benchmark` (MVTec AD; varsayılan) | Yapılandırılmış sayısal özetler, hata profili tabloları, kategori/kusur tipi adları; gerekirse küçük görüntü kırpıntıları (CC BY-NC-SA, ticari olmayan araştırma) | Final test verisi, final metrikleri, `dev_confirm` sonuçları (dondurma öncesi) |
   | `confidential` (gelecek alan verisi) | Yalnız sayısal özetler | Ham görüntü, ekipman kimliği, belge pasajı |
   Final test verisi ve metrikleri **hiçbir profilde** LLM'e gönderilmez (needs §5.3).
5. **Kayıt:** Her çağrıda model kimliği, prompt sürümü, giriş/çıkış token sayısı, yanıt gövdesi ve süre `AgentDecision` kaydına yazılır. API anahtarı yalnız ortam değişkeninden okunur ve hiçbir loga girmez (NFR-09).
6. **Fallback:** LLM'siz kural tabanlı uygulama zorunludur (B6 referansı, testler, API kesintisi). Şema hatasında bir düzeltme denemesi yapılır; ardından fallback devreye girer veya sistem çekimser kalır (needs §10.1).
7. **Bütçe:** Token limitleri Sprint 3 pilotunda ölçülür ve protokolün §4 tablosuna işlenir; bütçe vektöründe `llm_input_tokens` ve `llm_output_tokens` ayrı kaynaklardır.

## Sonuçlar
- (+) Sağlayıcı değişimi tek adapter değişikliğidir; ablation "çok ajan yok" ve B6 LLM'siz de koşabilir.
- (−) Model kimliğinin deney boyunca sabit kalması gerekir; sağlayıcının model güncellemeleri yeniden üretimi etkileyebilir. Azaltma: yanıt kaydı ve replay istemcisi (R12).
