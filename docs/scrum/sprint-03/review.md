# Sprint 3 Review

- **Tarih:** 15 Kasım 2026 (takvim: 14–27 Aralık; takvimin önünde tamamlandı)
- **Sprint hedefi:** Bozuk ve düşük kaliteli örnekler yakalanıp karantinaya alınsın. Sağlıklı veride sabit / rastgele / kural seçicileri izinli adayları denesin; sonuç ve maliyet karşılaştırılsın. Deneyler 60 dakikalık oturum kuralına uysun. Veri tabanı yedekten geri yüklenebilsin.
- **Sonuç: Hedefe ulaşıldı.** Kabul kaydı: [releases/sprint-03/acceptance.md](../../../releases/sprint-03/acceptance.md)

## Tamamlananlar

PB-19…PB-24 ve PB-45 tamamlandı. Öne çıkanlar:

| Ne | Kanıt |
|---|---|
| Veri sağlığı taraması ve hata enjeksiyonu ölçümü | s3_findings.md §1 |
| Kendi güvenilirliğini raporlayan yakın tekrar ölçüsü | capsule kartındaki uyarı (ekran 01) |
| 9 kampanyalık B0/B1/B6 pilotu; bütün kararlar önceden yazılmış kapıyla | pilot_s3_capsule.md |
| Araştırma & Deney departmanı gerçek işte | ekran 02 |
| Gerçek süreli 60 dakika testi | session_60min.log, ekran 03–06 |
| Yedek → boş veri tabanına geri yükleme | acceptance.md |

## Ürün sahibine gösterilen demo

[demo/sprint-03.md](../../../demo/sprint-03.md)

## Önemli bulgular

- Eylemlerin etkisi sıraya bağlı. "Hangi eylem iyi" sorusu incumbent'tan bağımsız cevaplanamıyor; bu, D-BADE'nin gerekçesini destekliyor.
- Pilot süreleri önbellek paylaşımı yüzünden seçici karşılaştırmasında kullanılamaz (PB-46).
- Gerçek süreli test iki ciddi hata buldu (duraklat-al döngüsü, geç kapanış zamanı); ikisi de düzeltildi ve testle korundu.

## Sonraki sprinte taşınanlar

- PB-46 (maliyet tanımı) ve PB-47 (`dev_confirm` doğrulaması) → S5
- PB-49 (imaj boyutu) → S4
- Docker demo profilinin Sprint 3 koduyla yeniden kabul testi → S4 başında
