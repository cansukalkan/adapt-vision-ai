# Sprint 2 Review

- **Tarih:** 15 Kasım 2026 (takvim: 30 Kasım–13 Aralık; takvimin önünde tamamlandı)
- **Sprint hedefi:** Vaka açılınca gerçek ajanlar çalışsın, sonuç CPU görsel modelinden gelsin, bu iş Ajanlar sekmesindeki departmanlı 3D ofiste anlık görünsün. Ürün tek komutla Docker'dan açılabilsin.
- **Sonuç: Hedefe ulaşıldı.** Kabul kaydı: [releases/sprint-02/acceptance.md](../../../releases/sprint-02/acceptance.md)

## Tamamlananlar

Bütün Sprint 2 backlog maddeleri (PB-11…PB-18, PB-40…PB-44) tamamlandı. Öne çıkanlar:

| Ne | Kanıt |
|---|---|
| Ürün sahibinin istediği ayrı "Ajanlar" bölümü: 5 departman, 9 ajan, yürüyerek görev devri | Ekran görüntüleri, DEC-002 |
| Gerçek ajan zinciri; çökme ve `docker stop` sonrasında tekrar etmeden devam | progress.md, acceptance.md |
| Split kilidi ve final test kapısı (kod + ayrı alan + salt-okunur Docker bağlaması) | DEC-003, sızıntı testleri |
| İlk ölçümler: MobileNetV3, klasik referanstan üç kategoride de daha iyi | dev_baseline_s2.md |
| Tek komutla demo; yerel ve container sonuçları birebir aynı | acceptance.md, Docker testi #3 |

## Ürün sahibine gösterilen demo

[demo/sprint-02.md](../../../demo/sprint-02.md)

## Sonraki sprinte taşınanlar

- İnsan Onay Masası'nda onay/ret kaydı (PB-30, S4)
- Duruma göre farklı uzman çağırma (PB-25, S4)
- Tarayıcı yeniden bağlanma testi ve FPS ölçümü (PB-28/29, S4)
