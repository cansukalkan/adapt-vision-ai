# Sprint 1 Review

- **Tarih:** 15 Kasım 2026
- **Sprint hedefi:** 3D ofis açılsın, vaka oluşturulsun, PostgreSQL'e kaydedilsin, yeniden başlatmadan sonra dursun.
- **Sonuç: Hedefe ulaşıldı.** Kabul kaydı: [releases/sprint-01/acceptance.md](../../../releases/sprint-01/acceptance.md)

## Tamamlananlar

PB-01 … PB-10 (32/32 SP). Öne çıkanlar:

| Ne | Kanıt |
|---|---|
| Kalıcılık: DB container'ı silinip yeniden oluşturulduktan sonra da vaka ve olay duruyor | Kabul kaydı, saat 10:10–10:11 |
| Veri seti proje içinde ve doğrulanabilir | `adapt data verify` → 6.644/6.644 |
| CPU pilotu hedefin çok altında (p95 80 ms; hedef ≤ 10 s) | [cpu_pilot_s1.md](../../pilot/cpu_pilot_s1.md) |
| Korozyon için veri yok; ekranda ve belgede açıkça yazıyor | [data_coverage.md](../../data_coverage.md) |

## Gösterilen demo

[demo/sprint-01.md](../../../demo/sprint-01.md) (yaklaşık 7 dakika). Ekran görüntüleri: `releases/sprint-01/screenshots/`.

## Sonraki sprinte taşınanlar

- Canlıdan kopma geçişinin otomatik/görsel testi → PB-28 (S4)
- 3D FPS ölçümü → PB-29 (S4)
- Ana kategori kararı ve split kilidi → PB-11 (S2, needs §25 "hafta 2")
