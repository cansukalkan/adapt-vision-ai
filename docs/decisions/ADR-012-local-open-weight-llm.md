# ADR-012 — Ajanlar için yerel açık ağırlıklı LLM (ADR-009 sağlayıcı seçimini değiştirir)

- **Durum:** Kabul edildi · 2026-11-13 · ADR-009 §1–3'ün (sağlayıcı ve model kimlikleri) yerini alır. ADR-009'un veri paylaşım profilleri, kayıt ve fallback kuralları geçerlidir.
- **Tetikleyen:** PO kararı: ücretli API kullanılmayacak (2026-11-13). Sonuç görülmeden alınmıştır; henüz hiçbir LLM çağrısı yapılmadı.
- **İlgili:** ADR-005, ADR-009, ADR-011 §3; needs §9.2, §20, §13 (ajan overhead); risk R12

## Karar

1. **Model:** `Qwen/Qwen2.5-7B-Instruct`. Lisansı Apache-2.0'dır; Hugging Face'te erişim kısıtı (gate) görünmüyor. Colab T4'te 4-bit nf4 (bitsandbytes) ile yüklenir (yaklaşık 5,5 GB VRAM).
   - Reddedilen: `Qwen2.5-3B-Instruct` (`qwen-research` lisansı daha kısıtlı).
   - Reddedilen: Llama 3.x (erişim için onay ve giriş gerekir).
   - Reddedilen: ücretsiz bulut katmanları. Hepsi API anahtarı ister; kullanım sınırları ve koşulları değişebilir; veri dışarı gider.
2. **Yönlendirme:** `configs/agents/models_local.json`. İki kademe de aynı modele gider; zincir tek modeldir ve ardından kural fallback'i gelir. Sunucu tarafı yedek yoktur.
3. **Çözümleme:** açgözlü (`do_sample=False`) ve deterministiktir. Kısıtlı çözümleme yoktur:
   - JSON şeması kullanıcı mesajına eklenir;
   - yanıttaki JSON metinden ayıklanır;
   - `LLMGateway` doğrular ve bir düzeltme denemesi yapar;
   - yine olmazsa kural fallback'i devreye girer.
   Planner'ın katalog sınırı (enum + kod süzgeci) aynen geçerlidir.
4. **Sürüm sabitleme:** Model revizyonu (Hub commit SHA'sı) ilk yüklemede belirlenir ve `agent-case` çıktısındaki `llm_revision` alanına yazılır. Token pilotundan sonra DEC'te sabitlenir ve protokol dondurmasına girer. Yanıtlar `ReplayClient` ile Drive'a kaydedilir (R12).
5. **Maliyet:** Token sayımı modelin kendi tokenizer'ıyla yapılır; `llm_input_tokens` ve `llm_output_tokens` bütçe kalemleri aynen kullanılır. LLM'in GPU süresi ajan overhead'idir (needs §13). `LLMCallRecord.latency_seconds` ile raporlanır.
6. **Veri paylaşımı:** Hiçbir veri üçüncü tarafa gönderilmez. Bu, ADR-009'un `confidential` profilinden bile sıkıdır. Final test kuralı (hiçbir prompta girmez) değişmez.
7. **Anthropic adapter'ı** (`AnthropicClient`, `models.json`) kodda kalır ama deneylerde kullanılmaz. Sağlayıcı değişimi tek adapter değişikliğidir (ADR-005); bu karar bunun kanıtıdır.

## Sonuçlar
- (+) Ücretsiz; veri dışarı çıkmaz; model sürümü sabitlenebilir, yani yeniden üretilebilirlik bulut API'sinden daha güçlü.
- (+) Kod değişikliği küçüktür: tek bir yeni `LLMClient` uygulaması (`agents/local_llm.py`) ve bir yapılandırma dosyası.
- (−) 7B model Claude'dan zayıftır; şema hatası ve kural fallback'i daha sık olabilir. Hepsi `LLMCallRecord.status` ile ölçülür ve tezde sınırlılık olarak raporlanır. B5 ↔ B6 karşılaştırması "küçük açık model + kural güvenlik ağı" olarak yorumlanır.
- (−) LLM, deneylerle aynı GPU'yu paylaşır. Model yükleme süresi (indirme ve 4-bit dönüşüm) bir kerelik ve ölçülür.
- **Bağımlılıklar:** `transformers`, `accelerate` ve `bitsandbytes` yalnız Colab'da kurulur (notebook). Yerel testler sahte üreticiyle koşar, bu paketleri gerektirmez.

## Not (S5B, 2026-11-13)
- **CPU kipi:** CUDA yoksa `LocalHFClient` modeli 4-bit yerine bfloat16 ile yükler ve `precision` alanına yazar (`agent-case` çıktısında `llm_precision`). Token sayımı aynı tokenizer'la yapılır. Deneylerde kullanılan kip Colab T4 + nf4'tür.
- **Sürüm pini:** `models_local.json` → `revisions` (DEC-005 §3). Yerel ağ 15 GB'lık ağırlığı indirmeye yetmediği için token pilotunun yalnız girdi tarafı yerelde ölçüldü ([S5.0 raporu](../scrum/sprint-5/validation_and_token_pilot.md)).
