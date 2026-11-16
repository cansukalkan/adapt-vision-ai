# Sprint 5 Review

- **Tarih:** 16 Kasım 2026
- **Sonuç: Hedefe ulaşıldı.** Kabul kaydı: [releases/sprint-05/acceptance.md](../../../releases/sprint-05/acceptance.md)

## Tamamlananlar

PB-31, PB-32, PB-33, PB-34, PB-46 ve PB-47 tamamlandı. PB-35 kapsam dışı bırakıldı.

| Ne | Kanıt |
|---|---|
| Ön kayıt → dondurma → 72/72 kampanya → tek seferlik doğrulama → analiz | git geçmişi: `69921a2` → `6ce61c3` → `247faf2` → `ff16a89` |
| Ana karşılaştırma belirsiz; olumsuz bulgular yayımlandı | s5_findings.md |
| Karar gerekçesi paneli | ekran 01 |
| Kaynaklı kanıt, "kanıt yok" işareti | ekran 03 |
| 30/30 ajan gerçek işte | ekran 02 |

## Ürün sahibine gösterilen demo

[demo/sprint-05.md](../../../demo/sprint-05.md)

## Önemli bulgu

D-BADE'nin maliyet terimi, karanlık görüntülerde en güçlü ama pahalı eylemi (ışık normalizasyonu) hiç denemedi. Maliyet terimi kaldırılınca kayıp ortadan kalktı. Bu, tezin "bütçe farkındalığı" katkısının sınırını dürüstçe gösteriyor.

## Sonraki sprinte taşınanlar

- D-BADE iyileştirme hipotezleri (s5_findings.md §8): yeni ön kayıt, yeni veri; Sprint 6'da kapsam izin verirse (PB-53)
- PB-49 imaj bölme, ağır yük performans ölçümü, Docker yeniden kabulü → S6
- Worker'ın kopan bağlantıdan toparlanması (PB-51), kayıt oynatma hızı (PB-52) → S6
