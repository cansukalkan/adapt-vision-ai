# ADR-003 — Ağır işler Colab/Kaggle GPU'da, kod ve testler yerelde

- **Durum:** Kabul edildi · 2026-11-10
- **İlgili gereksinimler:** NFR-01, NFR-06, NFR-07, NFR-12; needs §9.2, §25

## Bağlam
Geliştirme makinesinde NVIDIA GPU bulunmuyor (`nvidia-smi` yok). PatchCore memory bank ve EfficientAD eğitimi GPU gerektirir.

## Karar
Kod ve CPU'da koşan birim, sözleşme ve sızıntı testleri yerelde geliştirilir. GPU işleri aynı depodan klonlanan `scripts/` giriş noktalarıyla Colab'da çalışır; artefaktlar Google Drive'a yazılır. Her run `capture_environment()` çıktısını (GPU adı, CUDA, paket sürümleri, git commit) taşır. GPU testleri `@pytest.mark.gpu` ile işaretlenir ve varsayılan test koşusunda atlanır.

## Sonuçlar
- (+) Ücretsiz/ucuz GPU erişimi; yerel ortam hafif kalır.
- (−) Colab GPU tipi oturuma göre değişebilir: politika karşılaştırmaları aynı GPU tipinde yapılmalı veya maliyet ekseni normalize edilmeli (Sprint 3 kararı).
- (−) Oturum zaman aşımları: job checkpoint'i zorunludur (needs §9.2, PB-24).
