# Sprint 3 Planning: Veri Sağlığı ve Deney Masası

- **Takvim:** 14–27 Aralık 2026 (hafta 5–6). Çalışmaya 15 Kasım'da, takvimin önünde başlandı.
- **Tasarım ve plan:** [2026-11-15-sprint-03-data-health-experiment-desk.md](../../superpowers/plans/2026-11-15-sprint-03-data-health-experiment-desk.md)
- **Karar:** [DEC-004](../../decisions/DEC-004-action-catalog-and-guardrails.md). Eylem kataloğu, koşullar, kabul kapısı ve bütçe, hiçbir aday ölçülmeden önce commit edildi.

## Sprint hedefi

Kontrollü olarak bozuk, düşük kaliteli veya tekrarlı örnekler veri sağlığı taramasında yakalanır ve karantinaya alınır. Sağlıklı veride izinli veri/model adayları sabit, rastgele ve kural seçicileriyle denenir; sonuç ve maliyet karşılaştırılır. Deneyler 60 dakikalık oturum kuralına uyar. Veri tabanı yedeklenip boş bir veri tabanına geri yüklenebilir.

## Sprint backlog

| ID | Madde | SP | Durum |
|---|---|---|---|
| PB-19 | Görüntü kalite kontrolleri (açılabilirlik, boyut, bulanıklık, pozlama), karantina | 5 | ✅ |
| PB-20 | Yakın tekrar tespiti (kalibre ölçü + güvenilirlik kontrolü), split çakışma engeli | 3 | ✅ |
| PB-21 | Kontrollü bozulmalar (aydınlatma, bulanıklık) ve veri sürümü/lineage | 5 | ✅ |
| PB-22 | Eylem kataloğu; B0/B1/B6 seçicileri; adım adım (aday başına) kampanya işi | 5 | ✅ |
| PB-23 | 60 dakikalık oturum kapısı (55. dakikada yeni iş yok) | 3 | ✅ |
| PB-24 | `pg_dump` yedeği + dosya manifesti; boş veri tabanına geri yükleme testi | 3 | ✅ |
| PB-45 | Deneyler sekmesi ve API uçları (ürün sahibi isteği: her bölüm görünür olsun) | 5 | ✅ |

## Riskler (planlamada)

- Yakın tekrar ölçüsü seri üretim görüntülerinde ayırt edici olmayabilir. → **Gerçekleşti.** Ölçü kalibre edildi ve güvenilirlik kontrolü eklendi.
- Önbellek paylaşımı maliyet ölçümünü bozabilir. → **Gerçekleşti.** Pilotta raporlandı; Sprint 5 ön kaydında çözülecek.
- 60 dakikalık testin gerçek süre gerektirmesi. → Gerçek bir oturum diğer işler yapılırken açık bırakıldı.
