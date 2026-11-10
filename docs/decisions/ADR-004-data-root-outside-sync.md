# ADR-004 — Veri ve artefakt kökü git ve bulut senkronizasyonu dışında

- **Durum:** Kabul edildi · 2026-11-10
- **İlgili gereksinimler:** FR-04, FR-14, NFR-01; needs §6.1, §19.2

## Bağlam
Proje klasörü OneDrive altında. OneDrive dosyaları kilitleyebilir, "yalnız çevrimiçi" yer tutuculara çevirebilir veya çakışma kopyaları üretebilir; bu durum hash ve lineage bütünlüğünü (needs §6.2) bozar. Ayrıca final test verisi araştırma çalışma köküne bağlanmamalıdır (needs §19.2).

## Karar
- Veri kökü `ADAPT_DATA_ROOT` ortam değişkeniyle verilir; bulut senkronize bir yolda ise `Settings.from_env` reddeder (`ADAPT_ALLOW_SYNCED=1` yalnız bilinçli istisna).
- Final test kökü `ADAPT_FINAL_ROOT` ayrıdır ve veri köküyle iç içe olamaz.
- Python sanal ortamı da OneDrive dışındadır (`UV_PROJECT_ENVIRONMENT`).

## Sonuçlar
- (+) Hash bütünlüğü ve erişim ayrımı yapısal olarak korunur.
- (−) Kurulumda ortam değişkeni ayarlamak gerekir (README'de belgelenmiştir).
