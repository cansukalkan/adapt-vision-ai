# Sprint 4 Review

- **Tarih:** 15 Kasım 2026 (takvim: 28 Aralık–10 Ocak; takvimin önünde)
- **Sprint hedefi:** Vaka Supervisor'a verilsin; duruma göre doğru uzmanlar gerçek araçları çağırsın; doğru avatar etkinleşsin; kanıt paneli güncellensin; tarayıcı yenilenince kaldığı yerden bağlansın; insan kararı bekletilip kaydedilsin.
- **Ek istek (sprint içinde, ürün sahibi):** Her departmanda en az 6 ajan ([DEC-006](../../decisions/DEC-006-thirty-agent-roster.md)).
- **Sonuç: Hedefe ulaşıldı.** Kabul kaydı: [releases/sprint-04/acceptance.md](../../../releases/sprint-04/acceptance.md)

## Tamamlananlar

PB-25, PB-26, PB-28, PB-29, PB-30 ve PB-50 tamamlandı.

| Ne | Kanıt |
|---|---|
| 30 ajan, 27'si gerçek olayda doğrulandı | acceptance.md |
| 3 farklı gerçek rota (standart / kalite / belirsiz → yetersiz kanıt) | acceptance.md |
| Şema ve izin kapıları, gerçek vakalarda 314 mesaj | `agent_messages` |
| İnsan Onay Masası kararı | ekran 03, API testi |
| Otomatik yeniden bağlanma ve FPS testi (8/8) | browser_reconnect_report.json |
| Docker demo kabulü | acceptance.md |

## Ürün sahibine gösterilen demo

[demo/sprint-04.md](../../../demo/sprint-04.md)

## Önemli bulgu

Kapsül çatlağında ana model gerçek kusuru referans aralığının içinde skorladı (oran 0,94). Belirsizlik bandı ve ikinci görüş bu durumu "normal" diye kapatmak yerine yetersiz kanıt olarak insan kararına taşıdı. Bu, DEC-005'teki bandın amacına uygun çalıştığını gösteriyor.

## Sonraki sprinte taşınanlar

- PB-49 (imaj bölme) → S6
- Ağır yük altında ofis performansı ölçümü → S6
- PB-46, PB-47 (maliyet tanımı, `dev_confirm` doğrulaması) → S5 (değişmedi)
