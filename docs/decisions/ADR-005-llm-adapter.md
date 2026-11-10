# ADR-005 — LLM erişimi adapter üzerinden; kural tabanlı fallback zorunlu

- **Durum:** Kabul edildi (sağlayıcı/model seçimi Sprint 2 sonunda kesinleşir, PB-17) · 2026-11-10
- **İlgili gereksinimler:** NFR-08, NFR-09; needs §9.2, §20, §25

## Bağlam
LLM yalnız hipotez önerisi ve kaynaklı rapor desteği verir; yer-gerçeği üretmez. Sağlayıcı bağımlılığı domain'e yayılmamalı; B6 (kural tabanlı) referansı ve testler LLM'siz çalışmalıdır. Prompt/yanıt kaydı yeniden üretim için gereklidir.

## Karar
`agents/llm.py` içinde `LLMClient` protokolü: `complete(messages, schema, budget) → (parsed, usage)`. Uygulamalar: (1) Anthropic Claude (varsayılan), (2) deterministik kural tabanlı fallback, (3) testler için kayıtlı yanıt oynatıcı (replay). Her çağrının model kimliği, prompt sürümü, token kullanımı ve yanıtı kaydedilir. Fabrika görüntüleri ve belgeler dış sağlayıcıya ancak veri profili izin veriyorsa gönderilir (needs §20).

## Açık karar (Sprint 2) → kapatıldı
Rol katmanları ve veri paylaşım profili [ADR-009](ADR-009-llm-provider-profile.md) ile belirlendi. Kesin model kimlikleri S4'te, token bütçesi S3 pilotunda sabitlenecek.
