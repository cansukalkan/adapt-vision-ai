# Sprint 1 Planning — Ofis ve Vaka Kayıt Ürün İskeleti

- **Takvim:** 16–29 Kasım 2026 (hafta 1–2)
- **Planlama tarihi:** 15 Kasım 2026

## Sprint hedefi

Tarayıcıda 3D ofis açılsın. Kullanıcı lisanslı bir örnek görüntüden vaka oluşturabilsin. Vaka PostgreSQL'e kaydedilsin ve uygulama ile veri tabanı yeniden başlatıldığında geri görünsün.

## Çıkış kapısı (needs §22, §29.2)

- Compose ile PostgreSQL, migration ve seed.
- Yerel API ve arayüz.
- CPU'da 20 görüntülük kaynak pilotu.
- Split taslağı.
- Model sonucu yoksa ekranda açıkça "henüz analiz edilmedi" yazması.

## Sprint backlog

PB-01 … PB-10 (toplam 32 SP). Ayrıntı: [product_backlog.md](../product_backlog.md). Uygulama planı: [docs/superpowers/plans/2026-11-15-sprint-01-office-and-cases.md](../../superpowers/plans/2026-11-15-sprint-01-office-and-cases.md).

## Riskler

| Risk | Önlem |
|---|---|
| Docker/WSL'nin çok bellek kullanması | Yalnız DB container'ı; bellek tavanı 1 GB; ölçülecek |
| 4,9 GB verinin OneDrive eşitlemesi | Ürün sahibi kararı. Veri git dışında, manifestle doğrulanıyor |
| Tümleşik Intel grafikte 3D performansı | DPR=1, gölge yok, yalnız değişince çizim, 30 FPS tavanı |
