# ADR-007 — Bağımlılık yönetimi uv ile; kilit dosyası depoda

- **Durum:** Kabul edildi · 2026-11-10
- **İlgili gereksinimler:** NFR-01, NFR-11, AC-10

## Karar
`pyproject.toml` + `uv.lock` depoya commit'lenir. Kurulum: `uv sync`. Ağır bağımlılıklar (torch, anomalib, mlflow, optuna) ihtiyaç duyuldukları sprintte opsiyonel gruplar olarak eklenir; çekirdek testler bunlarsız çalışır. Colab için `uv export --no-hashes > requirements.lock` ile pip uyumlu kilit üretilir.

## Sonuçlar
- (+) Tek komutlu, sürümü kilitli kurulum; yeniden üretim paketi için hazır.
- (−) Colab'ın önceden kurulu torch sürümüyle kilit uyumu S2'de doğrulanmalı.
