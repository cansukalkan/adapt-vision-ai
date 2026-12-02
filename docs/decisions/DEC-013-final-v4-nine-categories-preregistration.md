# DEC-013: v3 Modelinin 9 Yeni Üründe Final Ölçümü (Ön Kayıt)

- **Tarih:** 2 Aralık 2026
- **Durum:** Kabul edildi. **Hiçbir ölçüm yapılmadan önce** yazıldı ve commit edildi.
- **Karar veren:** Ürün sahibi ("9 yeni ürün, final bir kez").
- **İlgili kararlar:**
  - [DEC-003](DEC-003-category-and-split-lock.md): split kilidi;
  - [DEC-008](DEC-008-final-evaluation-protocol.md): final bir kez;
  - [DEC-010](DEC-010-inspection-model-v3-preregistration.md): v3 modeli ve eşik kuralı.

## Amaç

Dondurulmuş v3 modelinin (PatchCore 256) başarısını, final test bölmesi bugüne kadar **hiç açılmamış** 9 MVTec AD ürününde bir kez ölçmek.

## Kapsam

- **Ürünler:** bottle, cable, carpet, grid, hazelnut, leather, metal_nut, toothbrush, transistor.
- **Kapsam dışı (final testi daha önce açılmış ürünler):**
  - capsule, tile, zipper: DEC-008'de v1 ile ölçüldü; sonuçları değişmez;
  - screw, pill, wood: DEC-010'da v3 ile ölçüldü.
- **Model:** v3, yani DEC-010'da seçilen `pc256`. Değişiklik yok: aday araması, yeni yapılandırma ya da ürüne özel ayar yapılmaz.

## Kurallar (DEC-010 ile birebir aynı)

1. **Banka:** Her ürünün `train` bölmesinden kurulur; demo görüntüleri hariç tutulur.
2. **Eşik:** `dev_search`'te dengeli doğruluğu en yüksek yapan skor (Youden). İkincil eşik: ayrılmış normal eğitim görüntülerinin en yüksek skoru.
3. **Geliştirme raporu:** `dev_confirm`'deki metrikler.
4. **Paket:** Eşikler ve banka anahtarları `configs/protocol/final_v4.json`'da dondurulur ve final açılmadan commit edilir.
5. **Final:** `final_test` bölmesi ayrı final alanından, manifest özeti doğrulanarak **bir kez** ölçülür. İkinci çalıştırma tekil kayıtla reddedilir.
6. **Raporlanan metrikler:**
   - AUROC ve AUPRC (%95 katmanlı bootstrap güven aralığıyla);
   - doğruluk, **dengeli doğruluk** (%95 güven aralığıyla), kesinlik, duyarlılık, özgüllük, F1, karışıklık matrisi;
   - "hep kusurlu" taban doğruluğu;
   - kusur türüne göre yakalama oranı.

## Dürüstlük kuralları

- Sonuç ne çıkarsa çıksın raporlanır. Kötü çıkan ürün çıkarılmaz; eşik ya da model sonradan değiştirilmez.
- **Metal somun:** İşletim eşiği (DEC-010 ek notu) aynı kuralla daha önce hesaplanmıştı. Bu ön kayıtla eşik yeniden hesaplanır ve ön kayıtlı hale gelir. Final ölçümü ilk kez yapılır.
- **Izgara:** Bulanıklık kuralı v2 (DEC-012) ızgarada ayırt edici değildir. Bunun anomali modeliyle ilgisi yoktur; ızgara ölçüme dahildir.
- **Toplam tablo:** Toplu tablolar 12 ürünü (DEC-010 + DEC-013) ayrı ayrı gösterir. Kapsül, fayans ve fermuar için tek final sonuç v1'dir ve öyle etiketlenir.
