# Sprint 1 Retrospektif

## İyi giden
- TDD her task'ta kırmızı → yeşil döngüsüyle uygulandı; plandaki testler implementasyondan önce yazıldı ve ilk denemede beklenen nedenle başarısız oldu.
- Sızıntı koruması (needs'teki en yüksek etkili risk R03) ilk sprintte yapısal olarak kuruldu, sonraki modüller bu kapıdan geçmek zorunda.
- Gereksinim ID'leri kodda, testlerde ve belgelerde izlenebilir.

## İyileştirilecek
- Plan kodunda birkaç satır ruff satır uzunluğu sınırını aştı → plan yazımında da `ruff` kuralları göz önünde tutulmalı.
- Windows + OneDrive ortamı beklenmedik sürtünme yarattı (venv konumu, satır sonları). `.gitattributes` ve ADR-004 ile giderildi.
- Gerçek veri çıktısı (kapsam raporu) PO aksiyonuna bağlı kaldı; S2 planlaması bu çıktıyı ilk gün almalı.

## Sprint 2 için aksiyonlar
1. S2 Planning'in ilk girdisi: `docs/data_coverage_mvtec.md` + Colab `pilot_timing.json`.
2. Anomalib/torch sürüm uyumunu S2'nin **ilk** görevi olarak Colab'da doğrula (R18).
3. LLM sağlayıcı kararını (PB-17) S2 sonuna kadar ADR-005'e işle.
4. Her task sonunda `ruff check` çalıştır (yalnız sprint sonunda değil).
