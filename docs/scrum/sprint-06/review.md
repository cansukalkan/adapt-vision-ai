# Sprint 6 Review

- **Tarih:** 16 Kasım 2026
- **Sonuç: Hedefe ulaşıldı.** Kabul kaydı: [releases/sprint-06/acceptance.md](../../../releases/sprint-06/acceptance.md)

## Tamamlananlar

PB-49, PB-51, PB-52, PB-54 … PB-61 tamamlandı. PB-48 ve PB-53 gerekçeyle ertelendi (DEC-009 §4).

**Kapanış rötuşu (17 Kasım):** ürün sahibinin isteğiyle vaka galerisi 6 → 35 görüntüye çıktı; Proje sekmesi eklendi; API imajı torch'suz ayrıldı (1,14 GB).

| Ne | Kanıt |
|---|---|
| Final test bir kez açıldı; önce paket donduruldu | git: `f143a99` (modül, sentetik testli) → `d00911e` (paket donduruldu) → `415f22f` (tek çalışma) |
| Ana sonuç (final): D-BADE − sabit sıra −0,039 [−0,097, +0,004] | final_v1.md |
| Kaybın kaynağı: maliyet terimi (ablation) | final_findings.md §3 |
| Geliştirmeden finale işaret tutarlılığı 33/35 | final_findings.md §4 |
| Geri dönüş, yeniden üretim, temiz kurulum, performans | releases/sprint-06 |
| AC-01…AC-34 tablosu | acceptance.md |

## Ürün sahibine gösterilen demo

[demo/sprint-06.md](../../../demo/sprint-06.md)

## Önemli bulgu

Geliştirmede bulunan hata modu (pahalı ama güçlü eylemin maliyet terimiyle engellenmesi), finalde aynı hücrelerde aynı biçimde görüldü. Bu, ön kaydın değerini gösteriyor: sonuç geliştirme verisine özgü bir rastlantı değil.
