# Split Taslağı (v0) — Görüntüler hangi işe ayrıldı?

> **15 Kasım 2026: Bu taslak değiştirilmeden `manifests/split_v1.json` olarak KİLİTLENDİ** ([DEC-003](decisions/DEC-003-category-and-split-lock.md)). Ana kategori `capsule`; ikinciller `tile`, `zipper`. İçerik özeti `d3aec4edee3c6bc5…`. Final test görüntüleri (688) ve maskeleri proje dışındaki değerlendirme alanına kopyalandı (1.190 dosya). Araştırma kodu final teste erişemez (`SPLIT_VIOLATION`).

**Split**, görüntülerin farklı işler için gruplara ayrılmasıdır. Amaç, modeli değerlendirdiğimiz görüntüleri ayarlama sırasında hiç göstermemektir. Aksi hâlde sonuç olduğundan iyi görünür ("kopya çekme").

| Bölme | Ne için? | Kim görebilir? |
|---|---|---|
| `train` | Modelin "normal" görüntüleri tanıması | Eğitim araçları |
| `dev_search` | Deneyleri karşılaştırma, D-BADE'nin seçim yapması | Ajanlar (yalnız yetkili özetler) |
| `dev_confirm` | Seçilen son adayın **bir kez** teyidi | Dondurma kapısı |
| `final_test` | Tezin son, kilitli karşılaştırması | Yalnız ayrı değerlendirme süreci |

## Sayılar (15 kategori, toplam 5.354 görüntü)

| Bölme | Görüntü |
|---:|---:|
| train | 3.629 |
| dev_search | 695 |
| dev_confirm | 342 |
| final_test | 688 |

Kategori bazında sayılar [`manifests/split_draft_v0.json`](../manifests/split_draft_v0.json) içindeki `counts` alanındadır.

## Kurallar

1. **Önce grupla, sonra böl.** İçeriği birebir aynı olan dosyalar tek grup sayılır ve hep aynı bölmeye düşer. MVTec AD'de birebir aynı dosya bulunmadı: 5.354 görüntü, 5.354 grup.
2. Resmi eğitim kümesindeki normal görüntülerin tamamı `train`'e gider.
3. Resmi test kümesi her kategori × kusur türü katmanında %40 `dev_search`, %20 `dev_confirm` ve %40 `final_test` olarak bölünür. Katmanda en az 3 görüntü varsa her bölmeye en az bir grup düşer.
4. Demo görüntüleri (`demo/fixtures/`) her zaman `dev_search`'e gider, final teste girmez.
5. Seed: `20261116`. Aynı seed her zaman aynı split'i verir.

## Bilinen sınırlar

- **Resmi protokolden sapma:** MVTec AD'nin resmi test kümesinden geliştirme örnekleri ayrıldı. Bu yüzden sonuçlar resmi leaderboard sayılarıyla doğrudan karşılaştırılamaz (needs §5.3).
- **Yakın tekrarlar** (neredeyse aynı fotoğraflar) henüz aranmadı. Bu kontrol S3'teki veri sağlığı işine dahildir.
- Bu bir **taslaktır** (`status: "draft"`). Ana kategori seçilip split S2'de kilitlenince final test görüntüleri ajanların erişemeyeceği ayrı bir alana taşınır.
- Taslak sonuçlara bakılarak değiştirilmedi; henüz hiçbir model çalıştırılmadı.
